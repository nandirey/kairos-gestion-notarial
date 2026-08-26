import uuid
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional
from uuid import UUID

from app.models.operation import Workflow, Estado, Tarea, Evento
from app.models.core import Expediente, Usuario
from app.models.documentation import Documento
from app.models.finance import Factura

from app.services.cache_service import get_cache_service

class DashboardService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def obtener_metricas(
        self,
        usuario: Usuario,
        periodo: str = "30d"
    ) -> Dict[str, Any]:
        """Obtiene todas las métricas del dashboard"""
        
        cache = get_cache_service()
        cache_key = f"dashboard:summary:{usuario.id_usuario}:{periodo}"
        
        cached_data = await cache.get(cache_key)
        if cached_data:
            return cached_data
            
        # Calcular fechas
        fecha_inicio = self._calcular_fecha_inicio(periodo)
        
        # Obtener métricas base
        metricas = {
            "periodo": periodo,
            "fecha_inicio": fecha_inicio.isoformat(),
            "fecha_actual": datetime.now(timezone.utc).isoformat(),
        }
        
        # Expedientes
        metricas["expedientes"] = await self._obtener_metricas_expedientes(
            fecha_inicio,
            usuario
        )
        
        # Tareas
        metricas["tareas"] = await self._obtener_metricas_tareas(
            fecha_inicio,
            usuario
        )
        
        # Documentos
        metricas["documentos"] = await self._obtener_metricas_documentos(
            fecha_inicio,
            usuario
        )
        
        # Actividad reciente
        metricas["actividad_reciente"] = await self._obtener_actividad_reciente(
            usuario,
            limit=10
        )
        
        # Estadísticas adicionales para administradores
        if usuario.rol in ["administrador", "gerente"]:
            # Mock stats for MVP
            metricas["usuarios"] = {}
            metricas["tiempos_promedio"] = {}
            metricas["productividad"] = {}
            
            # Finanzas
            metricas["financiero"] = await self._obtener_metricas_financieras(
                usuario,
                fecha_inicio
            )
            
        await cache.set(cache_key, metricas, ttl=300)
        return metricas
    
    async def _obtener_metricas_expedientes(
        self,
        fecha_inicio: datetime,
        usuario: Usuario
    ) -> Dict[str, Any]:
        """Obtiene métricas de expedientes"""
        
        # Query base con JOIN para Workflow y Estado
        query = (
            select(Expediente, Workflow.nombre, Estado.nombre, Estado.tipo)
            .join(Workflow, Expediente.id_workflow == Workflow.id_workflow)
            .join(Estado, Expediente.id_estado_actual == Estado.id_estado)
            .where(Expediente.fecha_apertura >= fecha_inicio)
        )
        
        # Filtrar por usuario si no es admin
        if usuario.rol not in ["administrador", "gerente"]:
            query = query.where(
                or_(
                    Expediente.id_creador == usuario.id_usuario,
                    Expediente.id_responsable == usuario.id_usuario
                )
            )
        
        # Ejecutar query
        result = await self.db.execute(query)
        rows = result.all()
        
        total = len(rows)
        activos = 0
        completados = 0
        por_tipo = {}
        por_estado = {}
        
        for exp, workflow_nombre, estado_nombre, estado_tipo in rows:
            # Tipos de estado: inicio, proceso, fin (o cerrado/finalizado)
            if estado_tipo == "fin" or estado_nombre.lower() in ["cerrado", "finalizado", "finalizado "]:
                completados += 1
            else:
                activos += 1
            
            por_tipo[workflow_nombre] = por_tipo.get(workflow_nombre, 0) + 1
            por_estado[estado_nombre] = por_estado.get(estado_nombre, 0) + 1
            
        # Serie temporal
        tendencia = await self._obtener_tendencia_expedientes(fecha_inicio, usuario)
        
        return {
            "total": total,
            "activos": activos,
            "completados": completados,
            "por_tipo": por_tipo,
            "por_estado": por_estado,
            "tendencia": tendencia,
            "tasa_completado": round((completados / total * 100) if total > 0 else 0, 1)
        }
    
    async def _obtener_metricas_tareas(
        self,
        fecha_inicio: datetime,
        usuario: Usuario
    ) -> Dict[str, Any]:
        """Obtiene métricas de tareas"""
        
        query = select(Tarea).where(Tarea.fecha_creacion >= fecha_inicio)
        
        if usuario.rol not in ["administrador", "gerente"]:
            query = query.where(
                or_(
                    Tarea.id_creador == usuario.id_usuario,
                    Tarea.id_responsable == usuario.id_usuario
                )
            )
        
        result = await self.db.execute(query)
        tareas = result.scalars().all()
        
        pendientes = len([t for t in tareas if t.estado_tarea in ["Pendiente", "En_Progreso"]])
        completadas = len([t for t in tareas if t.estado_tarea == "Completada"])
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        vencidas = len([t for t in tareas if t.fecha_limite and t.fecha_limite < now and t.estado_tarea != "Completada"])
        
        # Por prioridad
        por_prioridad = {}
        for t in tareas:
            prioridad = t.prioridad or "Media"
            por_prioridad[prioridad] = por_prioridad.get(prioridad, 0) + 1
        
        return {
            "total": len(tareas),
            "pendientes": pendientes,
            "completadas": completadas,
            "vencidas": vencidas,
            "por_prioridad": por_prioridad,
            "tasa_completado": round((completadas / len(tareas) * 100) if len(tareas) > 0 else 0, 1)
        }

    async def _obtener_metricas_documentos(
        self,
        fecha_inicio: datetime,
        usuario: Usuario
    ) -> Dict[str, Any]:
        """Obtiene métricas de documentos"""
        
        query = select(Documento).where(Documento.fecha_creacion >= fecha_inicio)
        
        if usuario.rol not in ["administrador", "gerente"]:
            query = query.where(Documento.id_creador == usuario.id_usuario)
            
        result = await self.db.execute(query)
        documentos = result.scalars().all()
        
        pendientes = len([d for d in documentos if d.estado_validacion not in ["Aprobado", "Rechazado"]])
        
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        start_of_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        subidos_hoy = len([d for d in documentos if d.fecha_creacion >= start_of_today])
        
        return {
            "total": len(documentos),
            "pendientes": pendientes,
            "subidos_hoy": subidos_hoy
        }
    
    async def _obtener_actividad_reciente(
        self,
        usuario: Usuario,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene actividad reciente del event log"""
        
        query = (
            select(Evento, Usuario.nombre, Expediente.codigo_exp)
            .outerjoin(Usuario, Evento.id_actor == Usuario.id_usuario)
            .outerjoin(Expediente, Evento.id_expediente == Expediente.id_expediente)
            .order_by(Evento.fecha_hora.desc())
            .limit(limit)
        )
        
        if usuario.rol not in ["administrador", "gerente"]:
            query = query.where(Evento.id_actor == usuario.id_usuario)
        
        result = await self.db.execute(query)
        rows = result.all()
        
        return [{
            "id": str(e.id_evento),
            "tipo": e.tipo_evento,
            "descripcion": e.payload.get("descripcion", e.tipo_evento) if e.payload else e.tipo_evento,
            "fecha": e.fecha_hora.isoformat(),
            "usuario": nombre,
            "expediente": codigo_exp,
        } for e, nombre, codigo_exp in rows]
    
    async def _obtener_tendencia_expedientes(
        self,
        fecha_inicio: datetime,
        usuario: Usuario
    ) -> List[Dict[str, Any]]:
        """Obtiene tendencia diaria de expedientes"""
        
        # Using memory approach for universal compatibility for small dataset
        # In a real system, use appropriate func for the DB engine.
        query_all = select(Expediente.fecha_apertura).where(Expediente.fecha_apertura >= fecha_inicio)
        if usuario.rol not in ["administrador", "gerente"]:
            query_all = query_all.where(
                or_(
                    Expediente.id_creador == usuario.id_usuario,
                    Expediente.id_responsable == usuario.id_usuario
                )
            )
            
        result = await self.db.execute(query_all)
        fechas = result.scalars().all()
        
        # Agrupar
        tendencia = {}
        for f in fechas:
            d = f.date().isoformat()
            tendencia[d] = tendencia.get(d, 0) + 1
            
        # Generar rango de fechas para rellenar
        tendencia_lista = []
        actual = fecha_inicio.date()
        hoy = datetime.now(timezone.utc).date()
        while actual <= hoy:
            d = actual.isoformat()
            tendencia_lista.append({
                "fecha": d,
                "cantidad": tendencia.get(d, 0)
            })
            actual += timedelta(days=1)
            
        return tendencia_lista
    
    async def _obtener_metricas_financieras(
        self,
        usuario: Usuario,
        fecha_inicio: datetime
    ) -> Dict[str, Any]:
        """
        Obtiene métricas financieras para el dashboard.
        """
        if str(usuario.rol).upper() not in ["ADMINISTRADOR", "GERENTE", "NOTARIO"]:
            return {}
        
        query = select(
            func.sum(Factura.total_pesos).label("total_ingresos"),
            func.count(Factura.id_factura).label("total_facturas"),
            func.sum(Factura.total_pesos).filter(Factura.estado == "pagada").label("ingresos_cobrados"),
            func.sum(Factura.total_pesos).filter(Factura.estado == "emitida").label("ingresos_pendientes"),
        ).where(
            and_(
                Factura.fecha_emision >= fecha_inicio,
                Factura.estado != "anulada"
            )
        )
        
        result = await self.db.execute(query)
        row = result.one()
        
        # Tendencia mensual
        tendencia = await self._obtener_tendencia_ingresos(fecha_inicio)
        
        return {
            "total_ingresos": float(row.total_ingresos or 0),
            "total_facturas": int(row.total_facturas or 0),
            "ingresos_cobrados": float(row.ingresos_cobrados or 0),
            "ingresos_pendientes": float(row.ingresos_pendientes or 0),
            "tendencia": tendencia
        }

    async def _obtener_tendencia_ingresos(self, fecha_inicio: datetime) -> List[Dict]:
        """
        Obtiene la tendencia mensual de ingresos.
        """
        # Note: func.date_trunc is specific to Postgres. 
        # For universal SQLite/Postgres support we will group in python if needed, 
        # or use standard SQL. Since backend uses Postgres in prod, we'll use date_trunc.
        try:
            query = select(
                func.date_trunc('month', Factura.fecha_emision).label("mes"),
                func.sum(Factura.total_pesos).label("total")
            ).where(
                and_(
                    Factura.fecha_emision >= fecha_inicio,
                    Factura.estado != "anulada"
                )
            ).group_by(
                func.date_trunc('month', Factura.fecha_emision)
            ).order_by("mes")
            
            result = await self.db.execute(query)
            return [
                {
                    "mes": row.mes.strftime("%b %Y"),
                    "ingresos": float(row.total or 0)
                }
                for row in result.all()
            ]
        except Exception:
            # Fallback for sqlite/in-memory or if date_trunc fails
            query = select(Factura.fecha_emision, Factura.total_pesos).where(
                and_(
                    Factura.fecha_emision >= fecha_inicio,
                    Factura.estado != "anulada"
                )
            )
            result = await self.db.execute(query)
            rows = result.all()
            tendencia = {}
            for fecha, total in rows:
                mes_str = fecha.strftime("%b %Y")
                tendencia[mes_str] = tendencia.get(mes_str, 0) + float(total)
                
            return [{"mes": k, "ingresos": v} for k, v in tendencia.items()]
            
    def _calcular_fecha_inicio(self, periodo: str) -> datetime:
        """Calcula la fecha de inicio según el periodo"""
        ahora = datetime.now(timezone.utc).replace(tzinfo=None)
        
        if periodo == "today":
            return ahora.replace(hour=0, minute=0, second=0, microsecond=0)
        elif periodo == "7d":
            return ahora - timedelta(days=7)
        elif periodo == "30d":
            return ahora - timedelta(days=30)
        elif periodo == "this_month":
            return ahora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        elif periodo == "90d":
            return ahora - timedelta(days=90)
        elif periodo == "this_year":
            return ahora.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            return ahora - timedelta(days=30)
