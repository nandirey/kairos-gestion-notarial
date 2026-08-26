import asyncio
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import app.models  # Import first to avoid circular import

from app.analytics.infrastructure.projection_worker import ProjectionWorker

async def run():
    print("Iniciando procesamiento de eventos...")
    w = ProjectionWorker()
    await w.process_batch()
    print("Eventos procesados.")

if __name__ == "__main__":
    asyncio.run(run())
