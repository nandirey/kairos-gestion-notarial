import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, desc

from app.models.protocolo import Protocolo
from app.models.finance import CatalogoArancel
from app.api.v1.schemas.protocolo import ProtocoloCreate, ProtocoloUpdate

class ProtocoloService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ============================================
    # Creación y Versionado (Inmutable)
    # ============================================
    
    async def crear(
        self,
        data: ProtocoloCreate,
        usuario_id: uuid.UUID
    ) -> Protocolo:
        """
        Crea un nuevo protocolo (versión 1)
        """
        # Verificar que el arancel existe
        arancel = await self._obtener_arancel(data.id_arancel)
        if not arancel:
            raise ValueError("Arancel no encontrado")
        
        # Validar que no exista un protocolo activo para este arancel
        existente = await self._obtener_protocolo_activo_por_arancel(data.id_arancel)
        if existente:
            raise ValueError("Este arancel ya tiene un protocolo activo")
        
        protocolo = Protocolo(
            id_protocolo=uuid.uuid4(),
            id_arancel=data.id_arancel,
            nombre=data.nombre,
            descripcion=data.descripcion,
            version=1,
            activo=True,
            es_ultima_version=True,
            pasos=data.pasos,
            configuracion=data.configuracion or {"flujo": "lineal"},
            notas_version=data.notas_version or "Versión inicial",
            id_usuario_creador=usuario_id
        )
        
        self.db.add(protocolo)
        await self.db.commit()
        await self.db.refresh(protocolo)
        return protocolo
    
    async def actualizar(
        self,
        id_protocolo: uuid.UUID,
        data: ProtocoloUpdate,
        usuario_id: uuid.UUID,
        notas: Optional[str] = None
    ) -> Protocolo:
        """
        🔥 Actualiza un protocolo creando una NUEVA VERSIÓN (Inmutable)
        """
        protocolo_actual = await self._obtener(id_protocolo)
        if not protocolo_actual:
            raise ValueError("Protocolo no encontrado")
        
        # Marcar la versión actual como no última
        protocolo_actual.es_ultima_version = False
        protocolo_actual.activo = False
        
        # Crear nueva versión
        nuevo_protocolo = Protocolo(
            id_protocolo=uuid.uuid4(),
            id_arancel=protocolo_actual.id_arancel,
            nombre=data.nombre if data.nombre is not None else protocolo_actual.nombre,
            descripcion=data.descripcion if data.descripcion is not None else protocolo_actual.descripcion,
            version=protocolo_actual.version + 1,
            activo=True,
            es_ultima_version=True,
            pasos=data.pasos if data.pasos is not None else protocolo_actual.pasos,
            configuracion=data.configuracion if data.configuracion is not None else protocolo_actual.configuracion,
            notas_version=notas or data.notas_version or f"Actualización desde versión {protocolo_actual.version}",
            id_usuario_creador=usuario_id
        )
        
        self.db.add(nuevo_protocolo)
        await self.db.commit()
        await self.db.refresh(nuevo_protocolo)
        
        return nuevo_protocolo
    
    # ============================================
    # Consultas
    # ============================================
    
    async def obtener_activo_por_tipo_tramite(self, tipo_tramite: str) -> Optional[Protocolo]:
        """
        Obtiene el protocolo activo más reciente para un tipo de trámite
        """
        # Buscar por arancel
        result = await self.db.execute(
            select(Protocolo)
            .join(CatalogoArancel, Protocolo.id_arancel == CatalogoArancel.id_arancel)
            .where(
                and_(
                    CatalogoArancel.tipo_tramite == tipo_tramite,
                    Protocolo.es_ultima_version == True,
                    Protocolo.activo == True
                )
            )
        )
        
        protocolo = result.scalar_one_or_none()
        
        # Si no hay protocolo, crear uno predeterminado
        if not protocolo:
            protocolo = await self._crear_protocolo_predeterminado(tipo_tramite)
        
        return protocolo
    
    async def listar_versiones(self, id_arancel: uuid.UUID) -> List[Protocolo]:
        """
        Lista todas las versiones de un protocolo por arancel
        """
        result = await self.db.execute(
            select(Protocolo)
            .where(Protocolo.id_arancel == id_arancel)
            .order_by(desc(Protocolo.version))
        )
        return result.scalars().all()
    
    async def obtener_por_version(self, id_arancel: uuid.UUID, version: int) -> Optional[Protocolo]:
        """
        Obtiene una versión específica de un protocolo
        """
        result = await self.db.execute(
            select(Protocolo)
            .where(
                and_(
                    Protocolo.id_arancel == id_arancel,
                    Protocolo.version == version
                )
            )
        )
        return result.scalar_one_or_none()
    
    # ============================================
    # Métodos Internos
    # ============================================
    
    async def _obtener(self, id_protocolo: uuid.UUID) -> Optional[Protocolo]:
        result = await self.db.execute(
            select(Protocolo).where(Protocolo.id_protocolo == id_protocolo)
        )
        return result.scalar_one_or_none()
    
    async def _obtener_arancel(self, id_arancel: uuid.UUID) -> Optional[CatalogoArancel]:
        result = await self.db.execute(
            select(CatalogoArancel).where(CatalogoArancel.id_arancel == id_arancel)
        )
        return result.scalar_one_or_none()
    
    async def _obtener_arancel_por_tipo(self, tipo_tramite: str) -> Optional[CatalogoArancel]:
        result = await self.db.execute(
            select(CatalogoArancel)
            .where(
                and_(
                    CatalogoArancel.tipo_tramite == tipo_tramite,
                    CatalogoArancel.activo == True
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def _obtener_protocolo_activo_por_arancel(self, id_arancel: uuid.UUID) -> Optional[Protocolo]:
        result = await self.db.execute(
            select(Protocolo)
            .where(
                and_(
                    Protocolo.id_arancel == id_arancel,
                    Protocolo.activo == True,
                    Protocolo.es_ultima_version == True
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def _crear_protocolo_predeterminado(self, tipo_tramite: str) -> Optional[Protocolo]:
        """
        Crea un protocolo predeterminado (3 pasos) si no existe
        """
        arancel = await self._obtener_arancel_por_tipo(tipo_tramite)
        if not arancel:
            # Si no existe el arancel, no podemos crear protocolo
            return None
            
        # Protocolo genérico
        pasos = [
            {"orden": 1, "nombre": "Inicio", "descripcion": f"Inicio del trámite {tipo_tramite}", "color": "#3b82f6", "icono": "📝"},
            {"orden": 2, "nombre": "Procesamiento", "descripcion": "Procesamiento del trámite", "color": "#f59e0b", "icono": "⚙️"},
            {"orden": 3, "nombre": "Finalización", "descripcion": "Finalización del trámite", "color": "#10b981", "icono": "✅", "es_final": True}
        ]
        
        # El usuario 1 (sistema/admin). En un entorno real se buscaría el primer admin o se usaría un UUID dummy.
        # Aquí obtenemos el primer usuario ADMIN para asignar.
        from app.models.core import Usuario
        admin = await self.db.execute(select(Usuario).where(Usuario.rol == "ADMINISTRADOR").limit(1))
        admin = admin.scalar_one_or_none()
        
        if not admin:
            # Fallback en caso de BD sin admin
            return None
        
        return await self.crear(
            ProtocoloCreate(
                id_arancel=arancel.id_arancel,
                nombre=f"Protocolo {tipo_tramite} (Auto)",
                descripcion=f"Protocolo generado automáticamente para {tipo_tramite}",
                pasos=pasos,
                notas_version="Generación automática"
            ),
            admin.id_usuario
        )
