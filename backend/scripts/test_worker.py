import asyncio
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.analytics.worker import ProjectionWorker

async def main():
    worker = ProjectionWorker()
    print("Corriendo una pasada del Projection Worker...")
    await worker.process_batch()
    print("Pasada finalizada.")

if __name__ == "__main__":
    asyncio.run(main())
