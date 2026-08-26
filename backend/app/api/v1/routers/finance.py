from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any, Dict, List, Optional

from app.api.deps import get_current_active_user
from app.infrastructure.database.session import get_async_session
from app.models.core import Usuario
from app.services.finance_service import FinanceService

router = APIRouter()

@router.get("/metricas", response_model=Dict[str, Any])
async def obtener_metricas(
    periodo: str = Query("month", description="Período: week, month, year"),
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """
    Obtener métricas financieras para el dashboard.
    """
    try:
        finance_service = FinanceService(db)
        metricas = await finance_service.obtener_metricas_financieras(periodo=periodo)
        return metricas
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error al obtener métricas financieras: {str(e)}"
        )

from app.api.v1.schemas.finance import (
    CatalogoArancelResponse, CatalogoArancelCreate, CatalogoArancelUpdate,
    FacturaResponse, FacturaCreate
)
from app.models.finance import Factura
from sqlalchemy import select
import uuid

@router.get("/aranceles", response_model=List[CatalogoArancelResponse])
async def obtener_aranceles(
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    finance_service = FinanceService(db)
    return await finance_service.obtener_catalogo()

@router.put("/aranceles/{tipo_tramite}", response_model=CatalogoArancelResponse)
async def actualizar_arancel(
    tipo_tramite: str,
    arancel_in: CatalogoArancelUpdate,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    finance_service = FinanceService(db)
    arancel = await finance_service.actualizar_arancel(
        tipo_tramite=tipo_tramite,
        monto_base_ui=arancel_in.monto_base_ui if arancel_in.monto_base_ui is not None else 0,
        usuario_id=current_user.id_usuario,
        monto_minimo_ui=arancel_in.monto_minimo_ui,
        monto_maximo_ui=arancel_in.monto_maximo_ui
    )
    if arancel_in.descripcion is not None:
        arancel.descripcion = arancel_in.descripcion
    if arancel_in.porcentaje_honorarios is not None:
        arancel.porcentaje_honorarios = arancel_in.porcentaje_honorarios
    if arancel_in.activo is not None:
        arancel.activo = arancel_in.activo
        
    await db.commit()
    await db.refresh(arancel)
    return arancel

@router.post("/facturas", response_model=FacturaResponse)
async def generar_factura(
    factura_in: FacturaCreate,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    finance_service = FinanceService(db)
    factura = await finance_service.generar_factura(
        expediente_id=factura_in.id_expediente,
        usuario_id=current_user.id_usuario,
        valor_inmueble=factura_in.valor_inmueble,
        ajuste_manual_ui=factura_in.ajuste_manual_ui,
        razon_ajuste=factura_in.razon_ajuste
    )
    
    from app.services.cache_service import get_cache_service
    cache = get_cache_service()
    await cache.delete_pattern("dashboard:summary:*")
    
    return factura

from fastapi.responses import Response

@router.get("/facturas/exportar")
async def exportar_facturas(
    formato: str = "csv",
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    from app.services.export_service import ExportService
    query = select(Factura).order_by(Factura.fecha_emision.desc())
    result = await db.execute(query)
    facturas = result.scalars().all()
    
    export_service = ExportService()
    contenido = await export_service.exportar_facturas(facturas, formato)
    
    # Headers para descargar como archivo
    headers = {
        "Content-Disposition": f"attachment; filename=facturas_export.{formato}"
    }
    content_type = "text/csv; charset=utf-8" if formato == "csv" else "application/octet-stream"
    
    return Response(content=contenido, media_type=content_type, headers=headers)

@router.get("/facturas", response_model=List[FacturaResponse])
async def listar_facturas(
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    query = select(Factura).order_by(Factura.fecha_emision.desc())
    result = await db.execute(query)
    return result.scalars().all()

from app.api.v1.schemas.finance import FacturaDetalleResponse

@router.get("/facturas/{factura_id}", response_model=FacturaDetalleResponse)
async def obtener_factura(
    factura_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    finance_service = FinanceService(db)
    return await finance_service.obtener_detalle(factura_id)

@router.get("/facturas/{factura_id}/pdf")
async def descargar_pdf(
    factura_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    finance_service = FinanceService(db)
    pdf_bytes = await finance_service.generar_pdf(factura_id)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=factura-{factura_id}.pdf"}
    )

@router.post("/facturas/{factura_id}/reenviar")
async def reenviar_cfe(
    factura_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    finance_service = FinanceService(db)
    return await finance_service.reenviar_cfe(factura_id)

@router.post("/facturas/{factura_id}/anular")
async def anular_factura(
    factura_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    finance_service = FinanceService(db)
    result = await finance_service.anular(factura_id)
    
    from app.services.cache_service import get_cache_service
    cache = get_cache_service()
    await cache.delete_pattern("dashboard:summary:*")
    
    return result

@router.post("/facturas/{factura_id}/email")
async def enviar_por_email(
    factura_id: uuid.UUID,
    email: Optional[str] = None,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    finance_service = FinanceService(db)
    return await finance_service.enviar_email(factura_id, email)
