import pytest
from uuid import uuid4
from fastapi import status

@pytest.mark.asyncio
async def test_create_workflow_and_states(async_client, db_session):
    # 1. Create Workflow
    wf_data = {
        "nombre": "Flujo de Préstamo",
        "version": "1.0",
        "activo": True
    }
    response = await async_client.post("/api/v1/workflows/definiciones", json=wf_data)
    assert response.status_code == status.HTTP_200_OK
    workflow = response.json()
    id_wf = workflow["id_workflow"]
    
    # 2. Create States
    estado_1_data = {
        "id_workflow": id_wf,
        "nombre": "Iniciado"
    }
    response = await async_client.post("/api/v1/workflows/estados", json=estado_1_data)
    assert response.status_code == status.HTTP_200_OK
    estado_1 = response.json()
    
    estado_2_data = {
        "id_workflow": id_wf,
        "nombre": "Revisión"
    }
    response = await async_client.post("/api/v1/workflows/estados", json=estado_2_data)
    assert response.status_code == status.HTTP_200_OK
    estado_2 = response.json()
    
    # 3. Create Transition
    trans_data = {
        "id_estado_origen": estado_1["id_estado"],
        "id_estado_destino": estado_2["id_estado"],
        "reglas_avance": {
            "documentos_requeridos": ["DNI Comprador"]
        }
    }
    response = await async_client.post("/api/v1/workflows/reglas", json=trans_data)
    assert response.status_code == status.HTTP_200_OK
    transicion = response.json()
    assert transicion["id_estado_origen"] == estado_1["id_estado"]
    
    # 4. Create Task Template
    plantilla_data = {
        "id_estado": estado_2["id_estado"],
        "titulo": "Revisar DNI",
        "descripcion": "Verificar validez del DNI aportado",
        "es_automatica": False
    }
    response = await async_client.post("/api/v1/workflows/plantillas-tareas", json=plantilla_data)
    assert response.status_code == status.HTTP_200_OK
    
    # 5. Create an Expediente
    exp_data = {
        "id_workflow": id_wf,
        "id_estado_actual": estado_1["id_estado"],
        "titulo": "Préstamo Hipotecario 123",
        "descripcion": "Testing workflow execution"
    }
    # Wait, the Expediente creation in expedientes.py might require id_cliente, let's bypass by creating directly in DB
    from app.models.core import Expediente
    from uuid import UUID
    expediente = Expediente(
        id_workflow=UUID(id_wf),
        id_estado_actual=UUID(estado_1["id_estado"]),
        codigo_exp="EXP-TEST-WF"
    )
    db_session.add(expediente)
    await db_session.commit()
    await db_session.refresh(expediente)
    
    id_exp = str(expediente.id_expediente)
    
    # 6. Validate Transition (should fail because DNI is not there)
    response = await async_client.get(f"/api/v1/workflows/expedientes/{id_exp}/validar-transicion/{transicion['id_transicion']}")
    assert response.status_code == status.HTTP_200_OK
    val_data = response.json()
    assert val_data["puede_avanzar"] is False
    assert len(val_data["condiciones"]) == 1
    assert val_data["condiciones"][0]["cumplida"] is False
    
    # 7. Mock Document Upload
    from app.models.documentation import TipoDocumento, Documento
    tipo_doc = TipoDocumento(nombre="DNI Comprador")
    db_session.add(tipo_doc)
    await db_session.flush()
    
    doc = Documento(
        id_expediente=UUID(id_exp),
        id_tipo_doc=tipo_doc.id_tipo_doc,
        id_creador=UUID("00000000-0000-0000-0000-000000000000"), # Dummy since no fk constraint active or needed in mock DB
        nombre_archivo="dni_front.pdf",
        estado_validacion="Validado"
    )
    db_session.add(doc)
    await db_session.commit()
    
    # 8. Re-validate
    response = await async_client.get(f"/api/v1/workflows/expedientes/{id_exp}/validar-transicion/{transicion['id_transicion']}")
    val_data = response.json()
    assert val_data["puede_avanzar"] is True
    
    # 9. Execute rules
    response = await async_client.post(f"/api/v1/expedientes/{id_exp}/ejecutar-reglas")
    assert response.status_code == status.HTTP_200_OK
    exec_data = response.json()
    assert exec_data["transicion_ejecutada"] is True
    assert exec_data["estado_nuevo"] == estado_2["id_estado"]
    assert exec_data["tareas_creadas"] == 1
    
    # Verify task was created
    from sqlalchemy import select
    from app.models.operation import Tarea
    stmt = select(Tarea).filter_by(id_expediente=UUID(id_exp))
    res = await db_session.execute(stmt)
    tareas = res.scalars().all()
    assert len(tareas) == 1
    assert tareas[0].titulo == "Revisar DNI"
