from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException
from app.api.v1.schemas.expediente import ExpedienteResponse
from app.infrastructure.repositories.expediente_repository import ExpedienteRepository
from uuid import UUID

async def obtener_expediente_use_case(id_expediente: UUID, session: AsyncSession) -> ExpedienteResponse:
    exp_repo = ExpedienteRepository(session)
    
    expediente = await exp_repo.get_with_partes(id_expediente)
    if not expediente:
        raise HTTPException(
            status_code=404,
            detail={"code": "EXPEDIENTE_NOT_FOUND", "message": "El expediente solicitado no existe"}
        )
        
    return ExpedienteResponse.model_validate(expediente)
