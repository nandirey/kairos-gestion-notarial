from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from datetime import datetime
from typing import Dict, Any, List, Optional
import uuid

from app.models.profesional import Profesional, EstadoProfesional, Especialidad
from app.models.core import Usuario, Expediente

class ValidationError(Exception):
    pass

class NotFoundError(Exception):
    pass

class ProfesionalService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ============================================
    # CRUD
    # ============================================
    
    async def listar(
        self,
        estado: Optional[str] = None,
        especialidad: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 20,
        offset: int = 0
    ) -> Dict[str, Any]:
        """Lista profesionales con filtros"""
        
        query = select(Profesional).join(Usuario, Profesional.id_usuario == Usuario.id_usuario)
        
        # Filtros
        if estado:
            query = query.where(Profesional.estado == estado)
        
        if especialidad:
            query = query.where(Profesional.especialidad == especialidad)
        
        if search:
            query = query.where(
                or_(
                    Usuario.nombre.ilike(f"%{search}%"),
                    Profesional.matricula.ilike(f"%{search}%"),
                    Profesional.ruc.ilike(f"%{search}%")
                )
            )
        
        # Paginación
        total_query = select(func.count()).select_from(query.subquery())
        total = await self.db.execute(total_query)
        
        query = query.offset(offset).limit(limit)
        result = await self.db.execute(query)
        profesionales = result.scalars().all()
        
        return {
            "items": profesionales,
            "total": total.scalar() or 0,
            "limit": limit,
            "offset": offset
        }
    
    async def crear(
        self,
        usuario_id: uuid.UUID,
        data: Dict[str, Any],
        creador_id: uuid.UUID
    ) -> Profesional:
        """Crea un nuevo profesional"""
        
        # Verificar que el usuario existe
        usuario = await self._obtener_usuario(usuario_id)
        
        # Verificar que el usuario no sea ya profesional
        existing = await self._obtener_por_usuario(usuario_id)
        if existing:
            raise ValidationError("El usuario ya es profesional")
        
        # Verificar matrícula única
        matricula = data.get("matricula")
        if matricula:
            existente = await self._obtener_por_matricula(matricula)
            if existente:
                raise ValidationError("La matrícula ya está registrada")
        
        # Crear profesional
        profesional = Profesional(
            id_profesional=uuid.uuid4(),
            id_usuario=usuario_id,
            matricula=matricula,
            especialidad=data.get("especialidad", Especialidad.GENERAL.value),
            años_experiencia=data.get("años_experiencia"),
            ruc=data.get("ruc"),
            telefono_profesional=data.get("telefono_profesional"),
            email_profesional=data.get("email_profesional"),
            direccion_profesional=data.get("direccion_profesional"),
            estudio_nombre=data.get("estudio_nombre"),
            estudio_direccion=data.get("estudio_direccion"),
            estudio_telefono=data.get("estudio_telefono"),
            estudio_email=data.get("estudio_email"),
            carga_maxima=data.get("carga_maxima", 15),
            estado=data.get("estado", EstadoProfesional.ACTIVO.value),
            notificaciones=data.get("notificaciones", {"email": True, "sms": False, "push": True}),
            horario=data.get("horario", {
                "lunes": {"inicio": "09:00", "fin": "18:00"},
                "martes": {"inicio": "09:00", "fin": "18:00"},
                "miercoles": {"inicio": "09:00", "fin": "18:00"},
                "jueves": {"inicio": "09:00", "fin": "18:00"},
                "viernes": {"inicio": "09:00", "fin": "18:00"},
                "sabado": {"inicio": None, "fin": None},
                "domingo": {"inicio": None, "fin": None}
            }),
            id_usuario_creador=creador_id
        )
        
        self.db.add(profesional)
        await self.db.commit()
        await self.db.refresh(profesional)
        
        return profesional
    
    async def actualizar(
        self,
        profesional_id: uuid.UUID,
        data: Dict[str, Any],
        usuario_id: uuid.UUID
    ) -> Profesional:
        """Actualiza un profesional"""
        
        profesional = await self._obtener(profesional_id)
        if not profesional:
            raise NotFoundError("Profesional no encontrado")
        
        # Verificar si la nueva matrícula ya existe
        matricula = data.get("matricula")
        if matricula and matricula != profesional.matricula:
            existente = await self._obtener_por_matricula(matricula)
            if existente:
                raise ValidationError("La matrícula ya está registrada por otro profesional")
        
        # Actualizar campos
        for key, value in data.items():
            if hasattr(profesional, key) and value is not None:
                setattr(profesional, key, value)
        
        profesional.fecha_actualizacion = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(profesional)
        
        return profesional
    
    async def desactivar(self, profesional_id: uuid.UUID) -> bool:
        """Desactiva un profesional"""
        
        profesional = await self._obtener(profesional_id)
        if not profesional:
            raise NotFoundError("Profesional no encontrado")
        
        profesional.estado = EstadoProfesional.INACTIVO.value
        profesional.fecha_actualizacion = datetime.utcnow()
        
        await self.db.commit()
        return True
    
    # ============================================
    # Consultas Específicas
    # ============================================
    
    async def obtener_carga_trabajo(self, profesional_id: uuid.UUID) -> Dict[str, Any]:
        """Obtiene la carga de trabajo de un profesional"""
        
        profesional = await self._obtener(profesional_id)
        if not profesional:
            raise NotFoundError("Profesional no encontrado")

        # Contar expedientes activos vinculados al id_usuario del profesional
        query = select(func.count()).where(
            and_(
                Expediente.id_responsable == profesional.id_usuario,
                Expediente.estado_asignacion.in_(["asignado", "en_revision"])
            )
        )
        result = await self.db.execute(query)
        activos = result.scalar() or 0
        
        return {
            "profesional_id": profesional_id,
            "expedientes_activos": activos,
            "carga_maxima": profesional.carga_maxima,
            "disponible": max(0, profesional.carga_maxima - activos),
            "porcentaje_carga": round((activos / profesional.carga_maxima) * 100, 1) if profesional.carga_maxima > 0 else 0
        }
    
    async def obtener_disponibles(
        self,
        limit: int = 10
    ) -> List[Profesional]:
        """Obtiene profesionales disponibles (con carga baja)"""
        
        subquery = select(
            Expediente.id_responsable,
            func.count().label("activos")
        ).where(
            Expediente.estado_asignacion.in_(["asignado", "en_revision"])
        ).group_by(Expediente.id_responsable).subquery()
        
        # Enlazar con id_usuario porque Expediente guarda id_usuario
        query = select(Profesional).outerjoin(
            subquery,
            Profesional.id_usuario == subquery.c.id_responsable
        ).where(
            and_(
                Profesional.estado == EstadoProfesional.ACTIVO.value,
                or_(
                    func.coalesce(subquery.c.activos, 0) < Profesional.carga_maxima,
                    subquery.c.activos.is_(None)
                )
            )
        ).order_by(
            func.coalesce(subquery.c.activos, 0).asc()
        ).limit(limit)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    # ============================================
    # Métodos Internos
    # ============================================
    
    async def _obtener(self, profesional_id: uuid.UUID) -> Optional[Profesional]:
        result = await self.db.execute(
            select(Profesional).where(Profesional.id_profesional == profesional_id)
        )
        return result.scalar_one_or_none()
    
    async def _obtener_por_usuario(self, usuario_id: uuid.UUID) -> Optional[Profesional]:
        result = await self.db.execute(
            select(Profesional).where(Profesional.id_usuario == usuario_id)
        )
        return result.scalar_one_or_none()
    
    async def _obtener_por_matricula(self, matricula: str) -> Optional[Profesional]:
        result = await self.db.execute(
            select(Profesional).where(Profesional.matricula == matricula)
        )
        return result.scalar_one_or_none()
    
    async def _obtener_usuario(self, usuario_id: uuid.UUID) -> Usuario:
        result = await self.db.execute(
            select(Usuario).where(Usuario.id_usuario == usuario_id)
        )
        usuario = result.scalar_one_or_none()
        if not usuario:
            raise NotFoundError("Usuario no encontrado")
        return usuario
