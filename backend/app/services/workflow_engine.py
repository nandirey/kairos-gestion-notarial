import json
import uuid
from typing import List, Dict, Any, Optional
from uuid import UUID
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.operation import Estado, Transicion, Tarea, AccionAutomatica
from app.models.core import Expediente
from app.models.core import Expediente, Usuario
from app.services.documento_service import DocumentoService

class WorkflowEngine:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def _obtener_expediente(self, expediente_id: UUID) -> Expediente:
        stmt = select(Expediente).where(Expediente.id_expediente == expediente_id)
        result = await self.db.execute(stmt)
        expediente = result.scalar_one_or_none()
        if not expediente:
            raise Exception("Expediente no encontrado")
        return expediente

    async def _obtener_estado(self, estado_id: UUID) -> Estado:
        stmt = select(Estado).where(Estado.id_estado == estado_id)
        result = await self.db.execute(stmt)
        estado = result.scalar_one_or_none()
        if not estado:
            raise Exception("Estado no encontrado")
        return estado

    async def _obtener_estados(self, workflow_id: UUID) -> List[Estado]:
        stmt = select(Estado).where(Estado.id_workflow == workflow_id).order_by(Estado.orden)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def _obtener_transiciones(self, workflow_id: UUID) -> List[Transicion]:
        stmt = (
            select(Transicion)
            .join(Estado, Transicion.id_estado_origen == Estado.id_estado)
            .where(Estado.id_workflow == workflow_id)
            .order_by(Transicion.orden)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def _obtener_transiciones_disponibles(self, workflow_id: UUID, estado_origen_id: UUID) -> List[Transicion]:
        stmt = select(Transicion).where(
            Transicion.id_estado_origen == estado_origen_id
        ).order_by(Transicion.orden)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def _obtener_tareas(self, expediente_id: UUID) -> List[Tarea]:
        stmt = select(Tarea).where(Tarea.id_expediente == expediente_id)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def obtener_workflow_visual(
        self,
        expediente_id: UUID
    ) -> Dict[str, Any]:
        """Obtiene el workflow completo para visualización"""
        expediente = await self._obtener_expediente(expediente_id)
        
        # Obtener todos los estados del workflow
        estados = await self._obtener_estados(expediente.id_workflow)
        transiciones = await self._obtener_transiciones(expediente.id_workflow)
        
        estado_actual_obj = next((e for e in estados if e.id_estado == expediente.id_estado_actual), None)
        estado_actual_orden = estado_actual_obj.orden if estado_actual_obj else 0
        estado_actual_nombre = estado_actual_obj.nombre if estado_actual_obj else "Desconocido"
        
        return {
            "id_workflow": str(expediente.id_workflow),
            "estado_actual": estado_actual_nombre,
            "estados": [{
                "id": str(e.id_estado),
                "nombre": e.nombre,
                "descripcion": e.descripcion,
                "orden": e.orden,
                "tipo": e.tipo,
                "color": e.color,
                "icono": e.icono,
                "completado": e.orden <= estado_actual_orden
            } for e in estados],
            "transiciones": [{
                "id": str(t.id_transicion),
                "origen": str(t.id_estado_origen),
                "destino": str(t.id_estado_destino),
                "nombre": t.nombre,
                "descripcion": t.descripcion,
                "tipo": t.tipo,
                "condiciones": t.condiciones
            } for t in transiciones]
        }
    
    async def evaluar_y_ejecutar(
        self,
        expediente_id: UUID,
        usuario_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """Evalúa y ejecuta todas las reglas posibles para un expediente"""
        expediente = await self._obtener_expediente(expediente_id)
        if not expediente.id_estado_actual:
            return {"ejecutadas": [], "pendientes": [], "estado_actual": "Desconocido"}
            
        estado_actual = await self._obtener_estado(expediente.id_estado_actual)
        
        # Obtener transiciones disponibles
        transiciones = await self._obtener_transiciones_disponibles(
            expediente.id_workflow,
            estado_actual.id_estado
        )
        
        resultados = []
        ejecutadas = []
        
        for transicion in transiciones:
            # Evaluar condiciones
            condiciones_cumplidas = await self._evaluar_condiciones(
                transicion.condiciones,
                expediente
            )
            
            if condiciones_cumplidas and transicion.tipo in ["automatica", "condicional"]:
                # Ejecutar transición
                resultado = await self._ejecutar_transicion(
                    expediente,
                    transicion,
                    usuario_id
                )
                ejecutadas.append(resultado)
                break
            else:
                resultados.append({
                    "transicion": transicion.nombre,
                    "cumple": condiciones_cumplidas,
                    "tipo": transicion.tipo
                })
        
        return {
            "ejecutadas": ejecutadas,
            "pendientes": resultados,
            "estado_actual": estado_actual.nombre
        }
    
    async def _ejecutar_transicion(
        self,
        expediente: Expediente,
        transicion: Transicion,
        usuario_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """Ejecuta una transición específica"""
        # Obtener estado destino
        estado_destino = await self._obtener_estado(transicion.id_estado_destino)
        
        # Ejecutar acciones de salida del estado actual
        estado_actual = await self._obtener_estado(expediente.id_estado_actual)
        await self._ejecutar_acciones(
            estado_actual.acciones_salida or [],
            expediente,
            usuario_id
        )
        
        # Cambiar estado
        expediente.id_estado_actual = estado_destino.id_estado
        expediente.fecha_actualizacion = datetime.utcnow()
        
        self.db.add(expediente)
        await self.db.commit()
        await self.db.refresh(expediente)
        
        # Ejecutar acciones de entrada del nuevo estado
        tareas_creadas = await self._ejecutar_acciones(
            estado_destino.acciones_entrada or [],
            expediente,
            usuario_id
        )
        
        # Registrar evento
        await self._registrar_evento(expediente, transicion, usuario_id)
        
        return {
            "transicion": transicion.nombre,
            "estado_anterior": estado_actual.nombre,
            "estado_nuevo": estado_destino.nombre,
            "tareas_creadas": tareas_creadas,
            "acciones_ejecutadas": []
        }

    async def avanzar_estado_manual(self, expediente_id: UUID, usuario_id: Optional[UUID] = None) -> Dict[str, Any]:
        """Avanza al siguiente estado de forma manual"""
        expediente = await self._obtener_expediente(expediente_id)
        if not expediente.id_estado_actual:
            raise Exception("El expediente no tiene estado actual")
            
        estado_actual = await self._obtener_estado(expediente.id_estado_actual)
        
        # Obtener transiciones disponibles
        transiciones = await self._obtener_transiciones_disponibles(
            expediente.id_workflow,
            estado_actual.id_estado
        )
        
        if not transiciones:
            raise Exception("No hay estados siguientes disponibles")
            
        # Elegir la primera transición válida para simplificar el MVP manual
        for transicion in transiciones:
            condiciones_cumplidas = await self._evaluar_condiciones(
                transicion.condiciones,
                expediente
            )
            if condiciones_cumplidas:
                return await self._ejecutar_transicion(expediente, transicion, usuario_id)
                
        raise Exception("No se cumplen las condiciones para avanzar al siguiente estado")
    
    async def _evaluar_condiciones(
        self,
        condiciones: Dict[str, Any],
        expediente: Expediente
    ) -> bool:
        """Evalúa condiciones complejas con AND/OR"""
        if not condiciones:
            return True
        
        # Obtener tipo de operador (AND por defecto)
        operador = condiciones.get("operador", "AND")
        reglas = condiciones.get("reglas", [])
        
        if not reglas:
            return True
        
        resultados = []
        for regla in reglas:
            resultado = await self._evaluar_regla(regla, expediente)
            resultados.append(resultado)
        
        if operador == "AND":
            return all(resultados)
        elif operador == "OR":
            return any(resultados)
        else:
            return False
    
    async def _evaluar_regla(
        self,
        regla: Dict[str, Any],
        expediente: Expediente
    ) -> bool:
        """Evalúa una regla individual"""
        tipo = regla.get("tipo")
        campo = regla.get("campo")
        valor = regla.get("valor")
        operador = regla.get("operador", "=")
        
        if tipo == "documento":
            # Verificar que el documento exista y esté aprobado
            documentos, _ = await DocumentoService.get_documentos_by_expediente(
                self.db, expediente.id_expediente
            )
            doc = next((d for d in documentos if (d.metadata_documento and d.metadata_documento.get("tipo") == campo) or campo.lower() in (d.nombre_archivo or "").lower()), None)
            
            if not doc:
                return False
            
            if operador == "=":
                return doc.estado == valor
            elif operador == "!=":
                return doc.estado != valor
            elif operador == "in" and isinstance(valor, list):
                return doc.estado in valor
        
        elif tipo == "tarea":
            # Verificar que la tarea esté completada
            tareas = await self._obtener_tareas(expediente.id_expediente)
            tarea = next((t for t in tareas if t.titulo == campo), None)
            
            if not tarea:
                return False
            
            return tarea.estado_tarea == "Completada"
        
        elif tipo == "metadata":
            # Verificar campo en metadata del expediente
            if not expediente.datos_especificos:
                return False
                
            valor_real = expediente.datos_especificos.get(campo)
            if valor_real is None:
                return False
                
            if operador == "=":
                return valor_real == valor
            elif operador == ">":
                return valor_real > valor
            elif operador == "<":
                return valor_real < valor
            elif operador == ">=":
                return valor_real >= valor
            elif operador == "<=":
                return valor_real <= valor
            elif operador == "!=":
                return valor_real != valor
        
        return True
    
    async def _ejecutar_acciones(
        self,
        acciones: List[Dict[str, Any]],
        expediente: Expediente,
        usuario_id: Optional[UUID] = None
    ) -> List[Dict[str, Any]]:
        """Ejecuta una lista de acciones"""
        resultados = []
        
        if not acciones:
            return resultados
            
        for accion in acciones:
            tipo = accion.get("tipo")
            
            if tipo == "facturar":
                from app.services.finance_service import FinanceService
                finance_service = FinanceService(self.db)
                factura = await finance_service.generar_factura(
                    expediente_id=expediente.id_expediente,
                    usuario_id=usuario_id,
                    valor_inmueble=accion.get("valor_inmueble"),
                    ajuste_manual_ui=accion.get("ajuste_manual"),
                    razon_ajuste=accion.get("razon_ajuste")
                )
                resultados.append({
                    "accion": "facturar",
                    "factura_id": str(factura.id_factura),
                    "numero": factura.numero_factura,
                    "total_pesos": factura.total_pesos
                })
            
            elif tipo == "notificacion":
                resultado = await self._ejecutar_notificacion(accion, expediente)
                resultados.append(resultado)
            
            elif tipo == "asignacion":
                resultado = await self._ejecutar_asignacion(accion, expediente)
                resultados.append(resultado)
            
            elif tipo == "tarea":
                resultado = await self._ejecutar_crear_tarea(accion, expediente)
                resultados.append(resultado)
            
            elif tipo == "email":
                resultado = await self._ejecutar_email(accion, expediente)
                resultados.append(resultado)
            
            elif tipo == "webhook":
                resultado = await self._ejecutar_webhook(accion, expediente)
                resultados.append(resultado)
        
        return resultados
    
    async def _ejecutar_crear_tarea(
        self,
        accion: Dict[str, Any],
        expediente: Expediente
    ) -> Dict[str, Any]:
        """Crea una tarea automática"""
        tarea = Tarea(
            id_tarea=uuid.uuid4(),
            id_expediente=expediente.id_expediente,
            id_estado=expediente.id_estado_actual,
            titulo=accion.get("titulo", "Tarea automática"),
            descripcion=accion.get("descripcion", ""),
            estado_tarea="Pendiente",
            prioridad=accion.get("prioridad", "Media"),
            es_automatica=True,
            fecha_creacion=datetime.utcnow()
        )
        
        if accion.get("id_responsable"):
            tarea.id_responsable = UUID(accion.get("id_responsable"))
        
        self.db.add(tarea)
        await self.db.commit()
        await self.db.refresh(tarea)
        
        return {
            "tarea_id": str(tarea.id_tarea),
            "titulo": tarea.titulo,
            "accion": "crear_tarea"
        }

    async def _ejecutar_notificacion(self, accion: Dict[str, Any], expediente: Expediente) -> Dict[str, Any]:
        # Implementación mock para notificaciones
        print(f"Notificando: {accion.get('mensaje')}")
        return {"accion": "notificacion", "status": "sent"}

    async def _ejecutar_asignacion(self, accion: Dict[str, Any], expediente: Expediente) -> Dict[str, Any]:
        return {"accion": "asignacion", "status": "assigned"}

    async def _ejecutar_email(self, accion: Dict[str, Any], expediente: Expediente) -> Dict[str, Any]:
        return {"accion": "email", "status": "sent"}

    async def _ejecutar_webhook(self, accion: Dict[str, Any], expediente: Expediente) -> Dict[str, Any]:
        return {"accion": "webhook", "status": "called"}

    async def _registrar_evento(self, expediente: Expediente, transicion: Transicion, usuario_id: Optional[UUID] = None) -> None:
        pass
