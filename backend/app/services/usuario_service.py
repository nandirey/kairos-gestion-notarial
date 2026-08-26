from uuid import UUID
from typing import Optional, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, func

from app.models.core import Usuario
from app.api.v1.schemas.usuario import UsuarioCreate, UsuarioUpdate
from app.core.security import get_password_hash, verify_password

class UsuarioService:
    
    @staticmethod
    async def get_usuario_by_email(db: AsyncSession, email: str) -> Optional[Usuario]:
        stmt = select(Usuario).filter(func.lower(Usuario.email) == email.lower())
        result = await db.execute(stmt)
        return result.scalars().first()

    @staticmethod
    async def get_usuario(db: AsyncSession, id_usuario: UUID) -> Optional[Usuario]:
        stmt = select(Usuario).filter(Usuario.id_usuario == id_usuario)
        result = await db.execute(stmt)
        return result.scalars().first()

    @staticmethod
    async def get_usuarios(db: AsyncSession, skip: int = 0, limit: int = 20) -> Tuple[List[Usuario], int]:
        stmt = select(Usuario).offset(skip).limit(limit)
        result = await db.execute(stmt)
        items = list(result.scalars().all())
        
        # En una DB real deberiamos hacer count
        total = len(items) # Simplificado para el MVP
        return items, total

    @staticmethod
    async def create_usuario(db: AsyncSession, usuario_in: UsuarioCreate) -> Usuario:
        email = usuario_in.email.lower()
        # Check if email exists
        existing = await UsuarioService.get_usuario_by_email(db, email)
        if existing:
            raise ValueError("El email ya está registrado")
            
        usuario_data = usuario_in.model_dump(exclude={"password"})
        usuario_data["email"] = email
        usuario_data["hashed_password"] = get_password_hash(usuario_in.password)
        
        db_usuario = Usuario(**usuario_data)
        db.add(db_usuario)
        await db.commit()
        await db.refresh(db_usuario)
        return db_usuario

    @staticmethod
    async def update_usuario(db: AsyncSession, id_usuario: UUID, usuario_in: UsuarioUpdate) -> Optional[Usuario]:
        db_usuario = await UsuarioService.get_usuario(db, id_usuario)
        if not db_usuario:
            return None
            
        update_data = usuario_in.model_dump(exclude_unset=True)
        
        if "password" in update_data:
            hashed_password = get_password_hash(update_data["password"])
            del update_data["password"]
            update_data["hashed_password"] = hashed_password
            
        if "email" in update_data and update_data["email"] != db_usuario.email:
            existing = await UsuarioService.get_usuario_by_email(db, update_data["email"])
            if existing:
                raise ValueError("El email ya está registrado")
                
        for field, value in update_data.items():
            setattr(db_usuario, field, value)
            
        await db.commit()
        await db.refresh(db_usuario)
        return db_usuario

    @staticmethod
    async def authenticate_usuario(db: AsyncSession, email: str, password: str) -> Optional[Usuario]:
        # El login acepta tanto el email como el nombre de usuario
        email_norm = email.strip().lower()
        stmt = select(Usuario).filter(or_(
            func.lower(Usuario.email) == email_norm,
            func.lower(Usuario.nombre) == email_norm,
        ))
        result = await db.execute(stmt)
        usuario = result.scalars().first()
        if not usuario:
            return None
        if not verify_password(password, usuario.hashed_password):
            return None
        return usuario
