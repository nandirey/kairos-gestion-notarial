from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import os

from app.infrastructure.database.session import get_async_session
from app.api.v1.api import api_router

app = FastAPI(
    title="KAIROS API",
    description="Backend API para Plataforma de Gestión Notarial KAIROS",
    version="0.1.0",
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex="https?://.*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")

# Crear carpeta uploads si no existe y montarla
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

@app.get("/health")
async def root():
    return {"message": "KAIROS API está funcionando correctamente"}

@app.get("/health/db")
async def health_db(session: AsyncSession = Depends(get_async_session)):
    try:
        # Ejecutamos una consulta simple para verificar la conexión
        result = await session.execute(text("SELECT 1"))
        value = result.scalar()
        return {"status": "ok", "message": "Conexión a la base de datos exitosa", "value": value}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error conectando a la base de datos: {str(e)}")
