import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

@pytest.mark.asyncio
class TestWorkflowEngineE2E:
    
    async def test_full_workflow_lifecycle(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession
    ):
        """
        Prueba E2E del ciclo de vida completo de un workflow:
        1. Crear definición
        2. Compilar
        3. Iniciar instancia
        4. Completar pasos
        5. Verificar estado final
        """
        
        # ============================================
        # PASO 1: Crear definición de workflow
        # ============================================
        definition_payload = {
            "nombre": "Compraventa Simple E2E",
            "descripcion": "Flujo de prueba para E2E",
            "pasos": [
                {
                    "id": "inicio",
                    "nombre": "Inicio de Trámite",
                    "tipo": "human",
                    "configuracion": {},
                    "siguiente": ["validacion"]
                },
                {
                    "id": "validacion",
                    "nombre": "Validación de Documentos",
                    "descripcion": "Verificar documentos del inmueble",
                    "tipo": "human",
                    "configuracion": {},
                    "siguiente": ["decision"]
                },
                {
                    "id": "decision",
                    "nombre": "Decisión de Aprobación",
                    "tipo": "decision",
                    "configuracion": {
                        "condiciones": [
                            {
                                "expresion": "{documentos_validos} == True",
                                "siguiente": "firma",
                                "label": "Aprobar"
                            },
                            {
                                "expresion": "{documentos_validos} == False",
                                "siguiente": "revision",
                                "label": "Revisar"
                            }
                        ]
                    },
                    "siguiente": ["firma"]
                },
                {
                    "id": "firma",
                    "nombre": "Firma de Escritura",
                    "tipo": "human",
                    "configuracion": {},
                    "siguiente": []
                },
                {
                    "id": "revision",
                    "nombre": "Revisión Adicional",
                    "tipo": "human",
                    "configuracion": {},
                    "siguiente": []
                }
            ]
        }
        
        response = await async_client.post(
            "/api/v1/workflows/definitions/",
            json=definition_payload
        )
        
        assert response.status_code == 201
        definition_id = response.json()["id"]
        
        # ============================================
        # PASO 2: Compilar la definición
        # ============================================
        response = await async_client.post(
            f"/api/v1/workflows/definitions/{definition_id}/compile"
        )
        
        assert response.status_code == 200
        compile_result = response.json()
        assert compile_result["success"] is True
        
        compiled_workflow_id = compile_result["compiled_id"]
        
        # ============================================
        # PASO 3: Iniciar instancia del workflow
        # ============================================
        start_payload = {
            "compiled_workflow_id": compiled_workflow_id,
            "initial_variables": {
                "documentos_validos": False
            }
        }
        
        response = await async_client.post(
            "/api/v1/workflows/engine/instances",
            json=start_payload
        )
        
        assert response.status_code == 200
        instance_id = response.json()["id"]
        assert response.json()["status"] == "WAITING"
        assert response.json()["current_step_id"] == "inicio"
        
        # ============================================
        # PASO 4: Obtener estado de la instancia
        # ============================================
        response = await async_client.get(
            f"/api/v1/workflows/engine/instances/{instance_id}/status"
        )
        
        assert response.status_code == 200
        assert response.json()["status"] == "WAITING"
        assert response.json()["current_step"]["id"] == "inicio"
        
        # ============================================
        # PASO 5: Completar paso humano (inicio)
        # ============================================
        complete_payload = {
            "variables": {
                "documentos_validos": True
            }
        }
        
        response = await async_client.post(
            f"/api/v1/workflows/engine/instances/{instance_id}/complete",
            json=complete_payload
        )
        
        assert response.status_code == 200
        assert response.json()["status"] == "WAITING"
        
        # Verificar que avanzó al siguiente paso
        response = await async_client.get(
            f"/api/v1/workflows/engine/instances/{instance_id}/status"
        )
        
        assert response.json()["current_step"]["id"] == "validacion"
        
        # ============================================
        # PASO 6: Completar paso humano (validacion)
        # ============================================
        complete_payload = {
            "variables": {
                "documentos_validos": True
            }
        }
        
        response = await async_client.post(
            f"/api/v1/workflows/engine/instances/{instance_id}/complete",
            json=complete_payload
        )
        
        assert response.status_code == 200
        
        # Verificar que la decisión evaluó correctamente
        # (documentos_validos == True → debe ir a "firma")
        response = await async_client.get(
            f"/api/v1/workflows/engine/instances/{instance_id}/status"
        )
        
        assert response.json()["current_step"]["id"] == "firma"
        
        # ============================================
        # PASO 7: Completar paso final (firma)
        # ============================================
        complete_payload = {
            "variables": {
                "firma_realizada": True
            }
        }
        
        response = await async_client.post(
            f"/api/v1/workflows/engine/instances/{instance_id}/complete",
            json=complete_payload
        )
        
        assert response.status_code == 200
        assert response.json()["status"] == "COMPLETED"
        
        # ============================================
        # PASO 8: Verificar estado final
        # ============================================
        response = await async_client.get(
            f"/api/v1/workflows/engine/instances/{instance_id}/status"
        )
        
        assert response.status_code == 200
        assert response.json()["status"] == "COMPLETED"
        assert response.json()["completed_at"] is not None
    
    async def test_workflow_compilation_with_errors(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession
    ):
        """
        Prueba que la compilación falle correctamente con JSON inválido
        """
        # Definición inválida (pasos sin siguiente -> nodo inalcanzable)
        invalid_payload = {
            "nombre": "Workflow Inválido",
            "descripcion": "Flujo de prueba inválido",
            "pasos": [
                {
                    "id": "paso1",
                    "nombre": "Paso 1",
                    "tipo": "human",
                    "configuracion": {},
                    "siguiente": ["paso2"]
                },
                {
                    "id": "paso2",
                    "nombre": "Paso 2",
                    "tipo": "human",
                    "configuracion": {},
                    "siguiente": ["paso3"]
                },
                {
                    "id": "paso3",
                    "nombre": "Paso 3",
                    "tipo": "human",
                    "configuracion": {},
                    "siguiente": ["paso1"]  # 🔥 Ciclo!
                }
            ]
        }
        
        response = await async_client.post(
            "/api/v1/workflows/definitions/",
            json=invalid_payload
        )
        
        assert response.status_code == 201
        definition_id = response.json()["id"]

        # Intentar compilar, debería fallar
        response = await async_client.post(
            f"/api/v1/workflows/definitions/{definition_id}/compile"
        )
        
        assert response.status_code == 400
        error_msg = str(response.json()["detail"]).lower()
        assert "ciclo" in error_msg or "cycle" in error_msg
