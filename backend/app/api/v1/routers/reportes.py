from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from datetime import date
import io

from app.api.deps import get_async_session, get_current_active_user
from app.models.core import Usuario
from app.schemas.reportes import (
    ReporteFilter,
    ProductividadResponse,
    TiemposWorkflowResponse,
    ReporteFinancieroResponse
)
from app.services.reportes_service import ReportesService

router = APIRouter()

@router.get("/productividad", response_model=ProductividadResponse)
async def get_reporte_productividad(
    fecha_inicio: date,
    fecha_fin: date,
    tipo_tramite: Optional[str] = None,
    profesional_id: Optional[str] = None,
    estado: Optional[str] = None,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    # if current_user.rol.lower() not in ["admin", "notario", "gerente", "empleado"]:
    #     raise HTTPException(status_code=403, detail="No tiene permisos para ver este reporte")
        
    filtros = ReporteFilter(
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        tipo_tramite=tipo_tramite,
        profesional_id=profesional_id,
        estado=estado
    )
    
    service = ReportesService(db)
    return await service.get_productividad(filtros)

@router.get("/tiempos", response_model=TiemposWorkflowResponse)
async def get_reporte_tiempos(
    fecha_inicio: date,
    fecha_fin: date,
    tipo_tramite: Optional[str] = None,
    profesional_id: Optional[str] = None,
    estado: Optional[str] = None,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    # if current_user.rol.lower() not in ["admin", "notario", "gerente", "empleado"]:
    #     raise HTTPException(status_code=403, detail="No tiene permisos para ver este reporte")
        
    filtros = ReporteFilter(
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        tipo_tramite=tipo_tramite,
        profesional_id=profesional_id,
        estado=estado
    )
    
    service = ReportesService(db)
    return await service.get_tiempos_workflow(filtros)

@router.get("/financiero", response_model=ReporteFinancieroResponse)
async def get_reporte_financiero(
    fecha_inicio: date,
    fecha_fin: date,
    tipo_tramite: Optional[str] = None,
    profesional_id: Optional[str] = None,
    estado: Optional[str] = None,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    # if current_user.rol.lower() not in ["admin", "notario", "gerente", "empleado"]:
    #     raise HTTPException(status_code=403, detail="No tiene permisos para ver este reporte")
        
    filtros = ReporteFilter(
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        tipo_tramite=tipo_tramite,
        profesional_id=profesional_id,
        estado=estado
    )
    
    service = ReportesService(db)
    return await service.get_reporte_financiero(filtros)

@router.get("/exportar")
async def exportar_reporte(
    tipo: str,
    formato: str,
    fecha_inicio: date,
    fecha_fin: date,
    tipo_tramite: Optional[str] = None,
    profesional_id: Optional[str] = None,
    estado: Optional[str] = None,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    # if current_user.rol.lower() not in ["admin", "notario", "gerente", "empleado"]:
    #     raise HTTPException(status_code=403, detail="No tiene permisos para ver este reporte")
        
    if formato not in ["excel", "csv"]:
        raise HTTPException(status_code=400, detail="Formato no soportado")
        
    filtros = ReporteFilter(
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        tipo_tramite=tipo_tramite,
        profesional_id=profesional_id,
        estado=estado
    )
    
    service = ReportesService(db)
    content = await service.exportar(tipo, formato, filtros)
    
    media_type = (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" 
        if formato == "excel" 
        else "text/csv"
    )
    
    filename = f"reporte_{tipo}_{fecha_inicio}_al_{fecha_fin}.{'xlsx' if formato == 'excel' else 'csv'}"
    
    return StreamingResponse(
        io.BytesIO(content),
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
