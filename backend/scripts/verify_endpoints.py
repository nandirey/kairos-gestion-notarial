import asyncio
import os
import sys

# Agregar el root del backend al path para que pueda importar 'app'
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.infrastructure.database.session import async_session
from app.services.expediente_service import ExpedienteService
from app.api.v1.schemas.expediente import ExpedienteCreate
from uuid import uuid4

async def verify():
    print("Iniciando prueba de creación de expediente...")
    async with async_session() as session:
        service = ExpedienteService(session)
        
        # ID de usuario ficticio (pero formato UUID válido) para la prueba
        id_usuario = uuid4()
        
        try:
            print("Llamando a service.crear_expediente()...")
            # En base al esquema ExpedienteCreate que revisamos:
            # tipo_tramite, codigo_exp, datos_especificos, partes
            expediente_data = ExpedienteCreate(
                tipo_tramite="COMPRAVENTA", # Debe coincidir con lo que WorkflowEngine espere
                codigo_exp="TEST-0001",
                datos_especificos={
                    "caratula": "Expediente de Prueba Script",
                    "cliente_nombre": "Juan Test",
                    "cliente_email": "test@test.com"
                },
                partes=[]
            )
            
            expediente = await service.crear_expediente(
                expediente_data=expediente_data,
                id_creador=id_usuario
            )
            print(f"✅ Expediente creado con éxito: {expediente.id_expediente}")
        except Exception as e:
            print(f"❌ Error al crear expediente: {e}")

if __name__ == "__main__":
    asyncio.run(verify())
