from fastapi import APIRouter, Depends, Query, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, Optional
from datetime import datetime

from app.infrastructure.database.session import get_async_session as get_db
from app.api.deps import get_current_active_user
from app.models.core import Usuario
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/metrics", response_model=Dict[str, Any])
async def obtener_metricas_dashboard(
    periodo: str = Query("30d", description="Periodo de tiempo (today, 7d, 30d, this_month, 90d, this_year)"),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_user)
):
    """
    Obtiene métricas para el dashboard según el rol del usuario.
    """
    try:
        service = DashboardService(db)
        metricas = await service.obtener_metricas(
            usuario=current_user,
            periodo=periodo
        )
        return metricas
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener métricas del dashboard: {str(e)}"
        )

@router.get("/export")
async def exportar_dashboard(
    periodo: str = Query("30d", description="Periodo: today, 7d, 30d, this_month, 90d, this_year"),
    formato: str = Query("excel", description="Formato: excel, csv"),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_user)
):
    """
    Exporta los datos del dashboard en formato Excel o CSV.
    """
    from app.services.export_service import ExportService
    
    try:
        service = ExportService(db)
        data = await service.exportar_dashboard(current_user, periodo, formato)
        
        if formato == "excel":
            media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            extension = "xlsx"
        else:
            media_type = "text/csv"
            extension = "csv"
        
        return Response(
            content=data,
            media_type=media_type,
            headers={"Content-Disposition": f"attachment; filename=dashboard_export_{periodo}.{extension}"}
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al exportar dashboard: {str(e)}"
        )
