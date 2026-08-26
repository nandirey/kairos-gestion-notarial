from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc
from datetime import datetime, timedelta, date
from typing import Dict, Any, List, Optional
from uuid import UUID
import io
import pandas as pd

from app.models.core import Expediente, Usuario
from app.models.operation import Tarea
from app.models.finance import Factura
from app.schemas.reportes import (
    ReporteFilter,
    ProductividadResponse,
    TiemposWorkflowResponse,
    ReporteFinancieroResponse,
    ResumenFinanciero,
    FinancieroPorTipo,
    FinancieroPorPeriodo
)

class ReportesService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ============================================
    # Reporte de Productividad
    # ============================================
    
    async def get_productividad(
        self,
        filtros: ReporteFilter
    ) -> ProductividadResponse:
        """
        Reporte de productividad por usuario y estado
        """
        # 1. Expedientes por estado
        query = select(
            Expediente.estado_actual,
            func.count().label("cantidad")
        ).where(
            and_(
                func.date(Expediente.fecha_apertura) >= filtros.fecha_inicio,
                func.date(Expediente.fecha_apertura) <= filtros.fecha_fin
            )
        )
        
        if filtros.tipo_tramite:
            query = query.where(Expediente.tipo_tramite == filtros.tipo_tramite)
        
        # Convertir a diccionarios manejando el posible estado nulo
        query = query.group_by(Expediente.estado_actual)
        result = await self.db.execute(query)
        por_estado = {
            (row.estado_actual or "Sin Estado"): row.cantidad 
            for row in result.all()
        }
        
        # 2. Productividad por usuario
        query = select(
            Usuario.id_usuario,
            Usuario.nombre,
            Usuario.apellido,
            Usuario.rol,
            func.count(Expediente.id_expediente).label("creados"),
            func.count(
                func.nullif(
                    Expediente.estado_actual,
                    "INICIO"
                )
            ).label("completados")
        ).join(
            Expediente,
            Usuario.id_usuario == Expediente.id_creador,
            isouter=True
        ).where(
            or_(
                and_(
                    func.date(Expediente.fecha_apertura) >= filtros.fecha_inicio,
                    func.date(Expediente.fecha_apertura) <= filtros.fecha_fin
                ),
                Expediente.id_expediente == None
            )
        ).group_by(
            Usuario.id_usuario,
            Usuario.nombre,
            Usuario.apellido,
            Usuario.rol
        )
        
        result = await self.db.execute(query)
        usuarios = result.all()
        
        # 3. Tareas completadas por usuario
        por_usuario = []
        for u in usuarios:
            tareas_completadas = await self._contar_tareas_completadas(
                u.id_usuario,
                filtros.fecha_inicio,
                filtros.fecha_fin
            )
            
            por_usuario.append({
                "usuario_id": str(u.id_usuario),
                "nombre": f"{u.nombre} {u.apellido}",
                "rol": u.rol,
                "expedientes_creados": u.creados or 0,
                "expedientes_completados": u.completados or 0,
                "tareas_completadas": tareas_completadas,
                "tiempo_promedio_dias": None
            })
        
        return ProductividadResponse(
            periodo=f"{filtros.fecha_inicio} - {filtros.fecha_fin}",
            total_expedientes=sum(por_estado.values()),
            total_tareas=await self._contar_tareas_totales(filtros),
            por_usuario=por_usuario,
            por_estado=por_estado
        )
    
    # ============================================
    # Reporte de Tiempos de Workflow
    # ============================================
    
    async def get_tiempos_workflow(
        self,
        filtros: ReporteFilter
    ) -> TiemposWorkflowResponse:
        """
        Reporte de tiempos promedio por workflow
        """
        # 1. Tiempo promedio total
        query = select(
            func.avg(
                func.extract('epoch', Expediente.fecha_cierre - Expediente.fecha_apertura) / 86400
            )
        ).where(
            and_(
                func.date(Expediente.fecha_apertura) >= filtros.fecha_inicio,
                func.date(Expediente.fecha_apertura) <= filtros.fecha_fin,
                Expediente.estado_actual == "COMPLETADO"
            )
        )
        result = await self.db.execute(query)
        promedio_total = result.scalar() or 0
        
        # 2. Por tipo de trámite
        query = select(
            Expediente.tipo_tramite,
            func.avg(
                func.extract('epoch', Expediente.fecha_cierre - Expediente.fecha_apertura) / 86400
            )
        ).where(
            and_(
                func.date(Expediente.fecha_apertura) >= filtros.fecha_inicio,
                func.date(Expediente.fecha_apertura) <= filtros.fecha_fin,
                Expediente.estado_actual == "COMPLETADO"
            )
        ).group_by(Expediente.tipo_tramite)
        
        result = await self.db.execute(query)
        por_tipo = {
            (row[0] or "General"): float(row[1] or 0)
            for row in result.all()
        }
        
        # 3. Por paso
        por_paso = await self._get_tiempos_por_paso(filtros)
        
        return TiemposWorkflowResponse(
            periodo=f"{filtros.fecha_inicio} - {filtros.fecha_fin}",
            promedio_total_dias=float(promedio_total) or 0,
            por_tipo_tramite=por_tipo,
            por_paso=por_paso
        )
    
    # ============================================
    # Reporte Financiero
    # ============================================
    
    async def get_reporte_financiero(
        self,
        filtros: ReporteFilter
    ) -> ReporteFinancieroResponse:
        """
        Reporte financiero basado en facturas y cobros
        """
        # 1. Resumen financiero
        query = select(
            func.sum(Factura.total_pesos).label("total_facturado"),
            func.sum(Factura.total_pesos).filter(Factura.estado == "pagada").label("total_cobrado"),
            func.sum(Factura.total_pesos).filter(Factura.estado == "emitida").label("total_pendiente"),
            func.sum(Factura.total_pesos).filter(Factura.estado == "anulada").label("total_anulado"),
            func.count(Factura.id_factura).label("cantidad"),
            func.count(Factura.id_factura).filter(Factura.estado == "pagada").label("pagadas"),
            func.count(Factura.id_factura).filter(
                and_(
                    Factura.estado == "emitida",
                    Factura.fecha_vencimiento < datetime.utcnow().date()
                )
            ).label("vencidas")
        ).where(
            and_(
                func.date(Factura.fecha_emision) >= filtros.fecha_inicio,
                func.date(Factura.fecha_emision) <= filtros.fecha_fin
            )
        )
        
        result = await self.db.execute(query)
        row = result.one()
        
        resumen = ResumenFinanciero(
            total_facturado=row.total_facturado or 0,
            total_cobrado=row.total_cobrado or 0,
            total_pendiente=row.total_pendiente or 0,
            total_anulado=row.total_anulado or 0,
            cantidad_facturas=row.cantidad or 0,
            cantidad_pagadas=row.pagadas or 0,
            cantidad_vencidas=row.vencidas or 0
        )
        
        # 2. Por tipo de trámite
        query = select(
            Factura.tipo_tramite,
            func.count(Factura.id_factura).label("cantidad"),
            func.sum(Factura.total_pesos).label("total")
        ).where(
            and_(
                func.date(Factura.fecha_emision) >= filtros.fecha_inicio,
                func.date(Factura.fecha_emision) <= filtros.fecha_fin,
                Factura.estado != "anulada"
            )
        ).group_by(Factura.tipo_tramite)
        
        result = await self.db.execute(query)
        por_tipo = [
            FinancieroPorTipo(
                tipo_tramite=row[0] if row[0] else 'General',
                cantidad=row[1],
                total_facturado=row[2] or 0,
                promedio_por_expediente=(row[2] / row[1]) if row[1] > 0 else 0
            )
            for row in result.all()
        ]
        
        # 3. Tendencia mensual
        tendencia = await self._get_tendencia_financiera(filtros)
        
        return ReporteFinancieroResponse(
            resumen=resumen,
            por_tipo_tramite=por_tipo,
            tendencia_mensual=tendencia
        )
    
    # ============================================
    # Exportación
    # ============================================
    
    async def exportar(
        self,
        tipo_reporte: str,
        formato: str,
        filtros: ReporteFilter
    ) -> bytes:
        """
        Exporta un reporte en formato Excel o CSV
        """
        if tipo_reporte == "productividad":
            data = await self.get_productividad(filtros)
            df = pd.DataFrame([{
                "Usuario": u.nombre,
                "Rol": u.rol,
                "Expedientes Creados": u.expedientes_creados,
                "Expedientes Completados": u.expedientes_completados,
                "Tareas Completadas": u.tareas_completadas
            } for u in data.por_usuario])
        elif tipo_reporte == "financiero":
            data = await self.get_reporte_financiero(filtros)
            df = pd.DataFrame([{
                "Tipo": t.tipo_tramite,
                "Cantidad": t.cantidad,
                "Total Facturado": t.total_facturado,
                "Promedio": t.promedio_por_expediente
            } for t in data.por_tipo_tramite])
        elif tipo_reporte == "tiempos":
             data = await self.get_tiempos_workflow(filtros)
             df = pd.DataFrame([{"Tipo Trámite": k, "Promedio Días": v} for k,v in data.por_tipo_tramite.items()])
        else:
            raise ValueError(f"Tipo de reporte no soportado: {tipo_reporte}")
        
        if formato == "excel":
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Reporte', index=False)
            return output.getvalue()
        else:
            return df.to_csv(index=False).encode()
    
    # ============================================
    # Métodos Helper
    # ============================================
    
    async def _contar_tareas_completadas(
        self,
        usuario_id: UUID,
        fecha_inicio: date,
        fecha_fin: date
    ) -> int:
        query = select(func.count()).where(
            and_(
                Tarea.id_responsable == usuario_id,
                Tarea.estado_tarea == "Completada",
                func.date(Tarea.fecha_completada) >= fecha_inicio,
                func.date(Tarea.fecha_completada) <= fecha_fin
            )
        )
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    async def _contar_tareas_totales(self, filtros: ReporteFilter) -> int:
        query = select(func.count()).where(
            and_(
                func.date(Tarea.fecha_creacion) >= filtros.fecha_inicio,
                func.date(Tarea.fecha_creacion) <= filtros.fecha_fin
            )
        )
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    async def _get_tiempos_por_paso(self, filtros: ReporteFilter) -> List:
        return []
    
    async def _get_tendencia_financiera(self, filtros: ReporteFilter) -> List:
        # Agrupar por mes (SQLite compatible date string truncation, or Postgres)
        # Using simple formatting since we might be on SQLite or Postgres
        # We will use Postgres date_trunc since we use Postgres
        query = select(
            func.date_trunc('month', Factura.fecha_emision).label("mes"),
            func.sum(Factura.total_pesos).label("total"),
            func.count(Factura.id_factura).label("cantidad")
        ).where(
            and_(
                func.date(Factura.fecha_emision) >= filtros.fecha_inicio,
                func.date(Factura.fecha_emision) <= filtros.fecha_fin,
                Factura.estado != "anulada"
            )
        ).group_by(
            func.date_trunc('month', Factura.fecha_emision)
        ).order_by("mes")
        
        result = await self.db.execute(query)
        return [
            FinancieroPorPeriodo(
                periodo=row.mes.strftime("%Y-%m") if row.mes else 'N/A',
                total_facturado=row.total or 0,
                cantidad_expedientes=row.cantidad or 0
            )
            for row in result.all()
        ]
