from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
import uuid

from app.models.cliente import Cliente
from app.api.v1.schemas.cliente import ClienteCreate, ClienteUpdate

class ClienteService:
    @staticmethod
    async def get_all(
        db: AsyncSession, 
        skip: int = 0, 
        limit: int = 100, 
        search: str = None,
        activos_solo: bool = True
    ):
        query = select(Cliente)
        
        if activos_solo:
            query = query.where(Cliente.activo == True)
            
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Cliente.nombre.ilike(search_term),
                    Cliente.apellido.ilike(search_term),
                    Cliente.razon_social.ilike(search_term),
                    Cliente.numero_documento.ilike(search_term)
                )
            )
            
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def get_by_id(db: AsyncSession, cliente_id: uuid.UUID):
        result = await db.execute(
            select(Cliente).where(Cliente.id_cliente == cliente_id)
        )
        cliente = result.scalar_one_or_none()
        if not cliente:
            raise HTTPException(status_code=404, detail="Cliente no encontrado")
        return cliente

    @staticmethod
    async def create(db: AsyncSession, cliente_in: ClienteCreate, usuario_id: uuid.UUID):
        # Validar DNI único
        result = await db.execute(
            select(Cliente).where(Cliente.numero_documento == cliente_in.numero_documento)
        )
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Ya existe un cliente con ese número de documento")
            
        db_cliente = Cliente(
            **cliente_in.model_dump(),
            id_usuario_creador=usuario_id
        )
        db.add(db_cliente)
        try:
            await db.commit()
            await db.refresh(db_cliente)
            return db_cliente
        except IntegrityError:
            await db.rollback()
            raise HTTPException(status_code=400, detail="Error de integridad de datos")

    @staticmethod
    async def update(db: AsyncSession, cliente_id: uuid.UUID, cliente_in: ClienteUpdate):
        db_cliente = await ClienteService.get_by_id(db, cliente_id)
        
        update_data = cliente_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_cliente, field, value)
            
        await db.commit()
        await db.refresh(db_cliente)
        return db_cliente

    @staticmethod
    async def delete(db: AsyncSession, cliente_id: uuid.UUID):
        db_cliente = await ClienteService.get_by_id(db, cliente_id)
        # Soft delete
        db_cliente.activo = False
        await db.commit()
        return {"ok": True, "message": "Cliente desactivado correctamente"}
