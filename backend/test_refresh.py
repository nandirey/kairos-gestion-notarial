import asyncio
import sys
import uuid
sys.path.append('.')
from app.infrastructure.database.session import async_session_maker
from app.models.core import Expediente, Usuario
from app.models.operation import Workflow, Estado
from sqlalchemy import select

async def test():
    async with async_session_maker() as session:
        # Get a workflow and state
        wf = (await session.execute(select(Workflow))).scalars().first()
        st = (await session.execute(select(Estado))).scalars().first()
        usr = (await session.execute(select(Usuario))).scalars().first()
        
        if not usr:
            print("No users in DB. Can't test properly")
            return

        exp_in = {
            "codigo_exp": f"EXP-TEST-{uuid.uuid4().hex[:6]}",
            "id_workflow": wf.id_workflow,
            "id_estado_actual": st.id_estado,
            "id_creador": usr.id_usuario,
            "datos_especificos": {}
        }
        exp = Expediente(**exp_in)
        session.add(exp)
        await session.flush()
        
        try:
            await session.refresh(exp, ["partes"])
            print("Refresh with partes worked!")
        except Exception as e:
            print("Exception during refresh:", repr(e))

asyncio.run(test())
