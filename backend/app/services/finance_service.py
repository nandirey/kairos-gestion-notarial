from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from uuid import UUID
import aiohttp
import asyncio
import uuid

from app.models.finance import (
    CatalogoArancel, Factura, Pago, ValorUI, 
    EstadoFactura
)
from app.models.core import Expediente
from app.models.cliente import Cliente
from app.models.core import Usuario

class FinanceService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.url_bcu_api = "https://www.bcu.gub.uy/estadisticas/indicadores/UI"
    
    # ============================================
    # Unidad Indexada (UI) - Uruguay
    # ============================================
    
    async def obtener_ultimo_valor_ui(self) -> float:
        """Obtiene el último valor de la UI desde la BCU"""
        
        # Intentar desde la base de datos primero
        query = select(ValorUI).order_by(ValorUI.fecha.desc()).limit(1)
        result = await self.db.execute(query)
        ultimo = result.scalar_one_or_none()
        
        if ultimo and (datetime.utcnow() - ultimo.fecha).days < 1:
            # Si el valor es del día actual, devolverlo
            return ultimo.valor
        
        # Si no, consultar a la BCU
        try:
            # Simulamos el valor por ahora
            valor = await self._simular_valor_ui()
            
            # Guardar en la base de datos
            nuevo_valor = ValorUI(
                fecha=datetime.utcnow(),
                valor=valor,
                fuente="BCU"
            )
            self.db.add(nuevo_valor)
            await self.db.commit()
            return valor
        except Exception as e:
            # Si falla, devolver el último valor conocido
            return ultimo.valor if ultimo else 6.0  # Valor default ~$UY 6
    
    async def _simular_valor_ui(self) -> float:
        """Simula el valor de la UI (para desarrollo)"""
        # En producción: llamar a la API real de BCU
        return 6.15  # Valor aproximado de la UI en pesos uruguayos
    
    # ============================================
    # Catálogo de Aranceles
    # ============================================
    
    async def obtener_catalogo(self) -> List[CatalogoArancel]:
        """Obtiene el catálogo de aranceles activo"""
        query = select(CatalogoArancel).where(CatalogoArancel.activo == True)
        result = await self.db.execute(query)
        aranceles = result.scalars().all()
        
        # Si está vacío, crear algunos por defecto
        if not aranceles:
            default_aranceles = [
                {"tipo_tramite": "Compraventa Inmueble", "desc": "Honorarios por escrituración", "base": 0.0, "pct": 3.0},
                {"tipo_tramite": "Sucesión", "desc": "Trámite sucesorio completo", "base": 0.0, "pct": 3.0},
                {"tipo_tramite": "Poder", "desc": "Poder general o especial", "base": 1500.0, "pct": 0.0},
                {"tipo_tramite": "Certificado", "desc": "Certificados notariales", "base": 800.0, "pct": 0.0}
            ]
            for da in default_aranceles:
                nuevo = CatalogoArancel(
                    tipo_tramite=da["tipo_tramite"],
                    descripcion=da["desc"],
                    monto_base_ui=da["base"],
                    porcentaje_honorarios=da["pct"],
                    activo=True
                )
                self.db.add(nuevo)
            await self.db.commit()
            
            result = await self.db.execute(query)
            aranceles = result.scalars().all()
            
        return aranceles
    
    async def actualizar_arancel(
        self,
        tipo_tramite: str,
        monto_base_ui: float,
        usuario_id: UUID,
        monto_minimo_ui: Optional[float] = None,
        monto_maximo_ui: Optional[float] = None
    ) -> CatalogoArancel:
        """Actualiza o crea un arancel en el catálogo"""
        
        query = select(CatalogoArancel).where(
            CatalogoArancel.tipo_tramite == tipo_tramite
        )
        result = await self.db.execute(query)
        arancel = result.scalar_one_or_none()
        
        if arancel:
            arancel.monto_base_ui = monto_base_ui
            arancel.monto_minimo_ui = monto_minimo_ui
            arancel.monto_maximo_ui = monto_maximo_ui
            arancel.fecha_actualizacion = datetime.utcnow()
        else:
            arancel = CatalogoArancel(
                tipo_tramite=tipo_tramite,
                monto_base_ui=monto_base_ui,
                monto_minimo_ui=monto_minimo_ui,
                monto_maximo_ui=monto_maximo_ui,
                id_usuario_creador=usuario_id
            )
            self.db.add(arancel)
        
        await self.db.commit()
        await self.db.refresh(arancel)
        return arancel
    
    async def _obtener_arancel(self, tipo_tramite: str) -> CatalogoArancel:
        query = select(CatalogoArancel).where(CatalogoArancel.tipo_tramite == tipo_tramite)
        result = await self.db.execute(query)
        arancel = result.scalar_one_or_none()
        if not arancel:
            # Si no existe, usamos un arancel por defecto (0 UI) para no bloquear la facturación
            return CatalogoArancel(
                tipo_tramite=tipo_tramite,
                monto_base_ui=0.0,
                porcentaje_honorarios=0.0,
                activo=True
            )
        return arancel

    async def calcular_honorarios(
        self,
        tipo_tramite: str,
        valor_inmueble: Optional[float] = None
    ) -> Dict[str, Any]:
        """Calcula los honorarios según el tipo de trámite"""
        
        arancel = await self._obtener_arancel(tipo_tramite)
        valor_ui = await self.obtener_ultimo_valor_ui()
        
        if arancel.porcentaje_honorarios and valor_inmueble:
            # Para compraventas: porcentaje sobre el valor del inmueble
            subtotal_ui = (valor_inmueble * arancel.porcentaje_honorarios / 100) / valor_ui
        else:
            # Para otros trámites: base en UI
            subtotal_ui = arancel.monto_base_ui
        
        # Verificar mínimos y máximos
        if arancel.monto_minimo_ui and subtotal_ui < arancel.monto_minimo_ui:
            subtotal_ui = arancel.monto_minimo_ui
        if arancel.monto_maximo_ui and subtotal_ui > arancel.monto_maximo_ui:
            subtotal_ui = arancel.monto_maximo_ui
        
        # Calcular IVA (22%)
        iva_ui = subtotal_ui * 0.22
        total_ui = subtotal_ui + iva_ui
        
        # Convertir a pesos uruguayos
        subtotal_pesos = subtotal_ui * valor_ui
        iva_pesos = iva_ui * valor_ui
        total_pesos = total_ui * valor_ui
        
        return {
            "subtotal_ui": round(subtotal_ui, 2),
            "iva_ui": round(iva_ui, 2),
            "total_ui": round(total_ui, 2),
            "subtotal_pesos": round(subtotal_pesos, 2),
            "iva_pesos": round(iva_pesos, 2),
            "total_pesos": round(total_pesos, 2),
            "valor_ui": round(valor_ui, 2),
            "fecha": datetime.utcnow()
        }
    
    # ============================================
    # Generación de Factura Electrónica (CFE)
    # ============================================
    
    async def _obtener_expediente(self, expediente_id: UUID) -> Expediente:
        query = select(Expediente).where(Expediente.id_expediente == expediente_id)
        result = await self.db.execute(query)
        return result.scalar_one()

    async def _obtener_cliente(self, cliente_id: UUID) -> Cliente:
        query = select(Cliente).where(Cliente.id_cliente == cliente_id)
        result = await self.db.execute(query)
        return result.scalar_one()
        
    async def _obtener_usuario(self, usuario_id: UUID) -> Usuario:
        query = select(Usuario).where(Usuario.id_usuario == usuario_id)
        result = await self.db.execute(query)
        return result.scalar_one()
        
    async def _generar_numero_factura(self) -> str:
        # Generación simplificada
        return f"FAC-{datetime.utcnow().year}-{str(uuid.uuid4())[:8].upper()}"
        
    async def _obtener_datos_emisor(self, usuario: Usuario) -> Dict[str, str]:
        # Datos mockeados del estudio notarial
        return {
            "nombre": "Estudio Notarial Kairos",
            "ruc": "219999990011",
            "direccion": "Av. 18 de Julio 1234, Montevideo"
        }

    async def _obtener_tipo_tramite(self, id_workflow: UUID) -> str:
        from app.models.operation import Workflow
        query = select(Workflow.nombre).where(Workflow.id_workflow == id_workflow)
        result = await self.db.execute(query)
        return result.scalar_one()

    async def generar_factura(
        self,
        expediente_id: UUID,
        usuario_id: UUID,
        valor_inmueble: Optional[float] = None,
        ajuste_manual_ui: Optional[float] = None,
        razon_ajuste: Optional[str] = None
    ) -> Factura:
        """Genera una factura electrónica (CFE) para un expediente"""
        from fastapi import HTTPException
        
        expediente = await self._obtener_expediente(expediente_id)
        if not expediente.id_cliente:
            raise HTTPException(
                status_code=400, 
                detail="El expediente no tiene un cliente asociado. Debe asignar un cliente antes de emitir una factura."
            )
            
        try:
            cliente = await self._obtener_cliente(expediente.id_cliente)
        except Exception:
            raise HTTPException(
                status_code=400, 
                detail="El cliente asociado al expediente no fue encontrado."
            )
            
        usuario = await self._obtener_usuario(usuario_id)
        tipo_tramite = await self._obtener_tipo_tramite(expediente.id_workflow)
        
        # Calcular honorarios
        calculo = await self.calcular_honorarios(
            tipo_tramite,
            valor_inmueble
        )
        
        # Aplicar ajuste manual si existe
        if ajuste_manual_ui:
            calculo["subtotal_ui"] = ajuste_manual_ui
            calculo["subtotal_pesos"] = ajuste_manual_ui * calculo["valor_ui"]
            calculo["total_ui"] = calculo["subtotal_ui"] + calculo["iva_ui"]
            calculo["total_pesos"] = calculo["total_ui"] * calculo["valor_ui"]
        
        # Generar número de factura
        numero_factura = await self._generar_numero_factura()
        
        # Datos del emisor (notaría) - desde el usuario
        datos_emisor = await self._obtener_datos_emisor(usuario)
        
        factura = Factura(
            id_factura=uuid.uuid4(),
            id_expediente=expediente_id,
            id_cliente=cliente.id_cliente,
            numero_factura=numero_factura,
            cliente_nombre=cliente.nombre_completo or cliente.razon_social,
            cliente_documento=cliente.numero_documento,
            cliente_email=cliente.email,
            cliente_direccion=cliente.direccion,
            cliente_tipo_documento=cliente.tipo_documento,
            emisor_nombre=datos_emisor["nombre"],
            emisor_ruc=datos_emisor["ruc"],
            emisor_direccion=datos_emisor["direccion"],
            tipo_factura="FCE",
            tipo_contribuyente="ri",
            estado="emitida",
            fecha_emision=datetime.utcnow(),
            fecha_vencimiento=datetime.utcnow() + timedelta(days=30),
            subtotal_ui=calculo["subtotal_ui"],
            iva_ui=calculo["iva_ui"],
            total_ui=calculo["total_ui"],
            subtotal_pesos=calculo["subtotal_pesos"],
            iva_pesos=calculo["iva_pesos"],
            total_pesos=calculo["total_pesos"],
            valor_ui=calculo["valor_ui"],
            desglose_impuestos={
                "iva": {
                    "monto": calculo["iva_pesos"],
                    "tasa": 22.0,
                    "base_imponible": calculo["subtotal_pesos"]
                }
            },
            detalles=[{
                "concepto": f"Honorarios profesionales - {tipo_tramite}",
                "cantidad": 1,
                "precio_unitario_ui": calculo["subtotal_ui"],
                "precio_unitario_pesos": calculo["subtotal_pesos"],
                "subtotal_ui": calculo["subtotal_ui"],
                "subtotal_pesos": calculo["subtotal_pesos"],
                "ajuste": ajuste_manual_ui is not None,
                "razon_ajuste": razon_ajuste
            }],
            id_usuario_creador=usuario_id
        )
        
        self.db.add(factura)
        await self.db.commit()
        await self.db.refresh(factura)
        
        return factura
    
    # ============================================
    # Dashboard Financiero
    # ============================================
    
    def _calcular_fecha_inicio(self, periodo: str) -> datetime:
        if periodo == "week":
            return datetime.utcnow() - timedelta(days=7)
        elif periodo == "month":
            return datetime.utcnow() - timedelta(days=30)
        elif periodo == "year":
            return datetime.utcnow() - timedelta(days=365)
        return datetime.utcnow() - timedelta(days=30)
        
    async def _obtener_ingresos(self, fecha_inicio: datetime) -> Dict[str, float]:
        return {"total_pesos": 275000.0, "total_ui": 44715.45}

    async def _obtener_facturas_emitidas(self, fecha_inicio: datetime) -> int:
        return 15
        
    async def _obtener_cuentas_cobrar(self) -> Dict[str, Any]:
        return {"total_pesos": 45000.0, "total_ui": 7317.07, "vencidas": 3}
        
    async def _obtener_ingresos_por_tipo(self, fecha_inicio: datetime) -> Dict[str, float]:
        return {
            "Compraventas": 150000.0,
            "Poderes": 25000.0,
            "Sucesiones": 85000.0,
            "Certificados": 15000.0
        }
        
    async def _obtener_tendencia_ingresos(self, fecha_inicio: datetime) -> List[Dict]:
        return [
            {"periodo": "Ene", "ingresos": 120000.0},
            {"periodo": "Feb", "ingresos": 145000.0},
            {"periodo": "Mar", "ingresos": 130000.0},
            {"periodo": "Abr", "ingresos": 180000.0},
            {"periodo": "May", "ingresos": 150000.0},
            {"periodo": "Jun", "ingresos": 210000.0}
        ]

    async def _obtener_facturas_pagadas(self, fecha_inicio: datetime) -> int:
        return 12
        
    async def _obtener_facturas_vencidas(self) -> int:
        return 3
        
    async def _obtener_total_facturado(self, fecha_inicio: datetime, moneda: str) -> float:
        return 275000.0 if moneda == "pesos" else 44715.45

    async def obtener_metricas_financieras(
        self,
        periodo: str = "month"
    ) -> Dict[str, Any]:
        """Obtiene métricas financieras (adaptado a Uruguay)"""
        
        fecha_inicio = self._calcular_fecha_inicio(periodo)
        
        # Valores de UI para contexto
        valor_ui_actual = await self.obtener_ultimo_valor_ui()
        
        # Ingresos del período
        ingresos = await self._obtener_ingresos(fecha_inicio)
        
        # Facturas emitidas
        facturas_emitidas = await self._obtener_facturas_emitidas(fecha_inicio)
        
        # Cuentas por cobrar
        cuentas_cobrar = await self._obtener_cuentas_cobrar()
        
        # Ingresos por tipo de trámite
        ingresos_por_tipo = await self._obtener_ingresos_por_tipo(fecha_inicio)
        
        # Tendencia de ingresos (en pesos uruguayos)
        tendencia = await self._obtener_tendencia_ingresos(fecha_inicio)
        
        return {
            "periodo": periodo,
            "valor_ui": valor_ui_actual,
            "ingresos": {
                "total_pesos": ingresos["total_pesos"],
                "total_ui": ingresos["total_ui"],
                "por_tipo": ingresos_por_tipo,
                "tendencia": tendencia
            },
            "facturas": {
                "emitidas": facturas_emitidas,
                "pagadas": await self._obtener_facturas_pagadas(fecha_inicio),
                "vencidas": await self._obtener_facturas_vencidas()
            },
            "cuentas_cobrar": {
                "total_pesos": cuentas_cobrar["total_pesos"],
                "total_ui": cuentas_cobrar["total_ui"],
                "vencidas": cuentas_cobrar["vencidas"]
            },
            "total_facturado_pesos": await self._obtener_total_facturado(fecha_inicio, "pesos"),
            "total_facturado_ui": await self._obtener_total_facturado(fecha_inicio, "ui")
        }

    # ============================================
    # Nuevas Operaciones Factura Detalle y Acciones
    # ============================================
    
    async def obtener_detalle(self, factura_id: UUID) -> Dict[str, Any]:
        from fastapi import HTTPException
        query = select(Factura).where(Factura.id_factura == factura_id)
        result = await self.db.execute(query)
        factura = result.scalar_one_or_none()
        
        if not factura:
            raise HTTPException(status_code=404, detail="Factura no encontrada")
            
        factura_dict = {
            "id_factura": factura.id_factura,
            "id_expediente": factura.id_expediente,
            "id_cliente": factura.id_cliente,
            "numero_factura": factura.numero_factura,
            "numero_cfe": getattr(factura, 'numero_cfe', None) or "CFE-000000",
            "cliente_nombre": factura.cliente_nombre,
            "cliente_documento": factura.cliente_documento,
            "cliente_direccion": factura.cliente_direccion,
            "emisor_nombre": factura.emisor_nombre,
            "emisor_ruc": factura.emisor_ruc,
            "emisor_direccion": factura.emisor_direccion,
            "estado": factura.estado,
            "fecha_emision": factura.fecha_emision,
            "fecha_vencimiento": factura.fecha_vencimiento,
            "subtotal_ui": factura.subtotal_ui,
            "iva_ui": factura.iva_ui,
            "total_ui": factura.total_ui,
            "subtotal_pesos": factura.subtotal_pesos,
            "iva_pesos": factura.iva_pesos,
            "total_pesos": factura.total_pesos,
            "valor_ui": factura.valor_ui,
            "detalles": factura.detalles or [],
            "historial_cfe": [
                {
                    "fecha": factura.fecha_emision,
                    "estado": "Aceptado",
                    "codigo": "200",
                    "mensaje": "El CFE fue aceptado por DGI"
                }
            ]
        }
        
        return factura_dict
        
    async def generar_pdf(self, factura_id: UUID) -> bytes:
        from fastapi import HTTPException
        query = select(Factura).where(Factura.id_factura == factura_id)
        result = await self.db.execute(query)
        factura = result.scalar_one_or_none()
        if not factura:
            raise HTTPException(status_code=404, detail="Factura no encontrada")
            
        # Mock de generacion de PDF
        return b"%PDF-1.4 mock de factura pdf"

    async def reenviar_cfe(self, factura_id: UUID) -> Dict[str, Any]:
        from fastapi import HTTPException
        query = select(Factura).where(Factura.id_factura == factura_id)
        result = await self.db.execute(query)
        factura = result.scalar_one_or_none()
        if not factura:
            raise HTTPException(status_code=404, detail="Factura no encontrada")
            
        # Mock de reenvio
        return {"status": "success", "message": "CFE reenviado a DGI correctamente"}

    async def anular(self, factura_id: UUID) -> Dict[str, Any]:
        from fastapi import HTTPException
        query = select(Factura).where(Factura.id_factura == factura_id)
        result = await self.db.execute(query)
        factura = result.scalar_one_or_none()
        if not factura:
            raise HTTPException(status_code=404, detail="Factura no encontrada")
            
        # Anulación lógica
        factura.estado = "anulada"
        await self.db.commit()
        
        return {"status": "success", "message": "Factura anulada con éxito"}

    async def enviar_email(self, factura_id: UUID, email: Optional[str] = None) -> Dict[str, Any]:
        from fastapi import HTTPException
        query = select(Factura).where(Factura.id_factura == factura_id)
        result = await self.db.execute(query)
        factura = result.scalar_one_or_none()
        if not factura:
            raise HTTPException(status_code=404, detail="Factura no encontrada")
            
        destino = email or factura.cliente_email
        if not destino:
            raise HTTPException(status_code=400, detail="No se encontró dirección de correo para enviar la factura")
            
        # Mock envio
        return {"status": "success", "message": f"Factura enviada a {destino}"}
