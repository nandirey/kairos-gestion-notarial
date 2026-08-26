import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.infrastructure.database.session import async_session_maker
from app.models.core import Usuario
from app.models.workflow_definition import WorkflowDefinition, CompiledWorkflow
from app.core.workflow_compiler import WorkflowCompiler
from sqlalchemy import select

WORKFLOWS_DEF = [
    {
        "nombre": "Compraventa Inmueble",
        "descripcion": "Transferencia de dominio de un inmueble.",
        "pasos": [
            {
                "id": "paso_ingreso",
                "nombre": "Ingreso de Trámite",
                "tipo": "human",
                "configuracion": {
                    "formulario": "datos_basicos",
                    "asignacion": {"rol": "notario"}
                },
                "siguiente": ["paso_revision"]
            },
            {
                "id": "paso_revision",
                "nombre": "Revisión Documental",
                "tipo": "human",
                "configuracion": {
                    "formulario": "revision",
                    "asignacion": {"rol": "notario"}
                },
                "siguiente": ["paso_firma"]
            },
            {
                "id": "paso_firma",
                "nombre": "Firma y Escritura",
                "tipo": "human",
                "configuracion": {
                    "formulario": "firma",
                    "asignacion": {"rol": "notario"}
                },
                "siguiente": ["paso_fin"]
            },
            {
                "id": "paso_fin",
                "nombre": "Finalizado",
                "tipo": "auto",
                "configuracion": {
                    "accion": "marcar_completado"
                }
            }
        ]
    },
    {
        "nombre": "Sucesión",
        "descripcion": "Trámite sucesorio y declaratoria de herederos.",
        "pasos": [
            {
                "id": "paso_ingreso",
                "nombre": "Ingreso de Trámite",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_declaratoria"]
            },
            {
                "id": "paso_declaratoria",
                "nombre": "Declaratoria de Herederos",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_pago"]
            },
            {
                "id": "paso_pago",
                "nombre": "Pago de Tasas",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_inscripcion"]
            },
            {
                "id": "paso_inscripcion",
                "nombre": "Inscripción en Registro",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_fin"]
            },
            {
                "id": "paso_fin",
                "nombre": "Finalizado",
                "tipo": "auto",
                "configuracion": {"accion": "marcar_completado"}
            }
        ]
    },
    {
        "nombre": "Poder Notarial",
        "descripcion": "Otorgamiento de poder especial o general.",
        "pasos": [
            {
                "id": "paso_ingreso",
                "nombre": "Ingreso de Trámite",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_redaccion"]
            },
            {
                "id": "paso_redaccion",
                "nombre": "Redacción de Poder",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_firma"]
            },
            {
                "id": "paso_firma",
                "nombre": "Firma",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_legalizacion"]
            },
            {
                "id": "paso_legalizacion",
                "nombre": "Legalización",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_fin"]
            },
            {
                "id": "paso_fin",
                "nombre": "Finalizado",
                "tipo": "auto",
                "configuracion": {"accion": "marcar_completado"}
            }
        ]
    },
    {
        "nombre": "Constitución S.A. / S.R.L.",
        "descripcion": "Creación de nueva sociedad comercial.",
        "pasos": [
            {
                "id": "paso_ingreso",
                "nombre": "Ingreso de Trámite",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_reserva"]
            },
            {
                "id": "paso_reserva",
                "nombre": "Reserva de Nombre",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_redaccion"]
            },
            {
                "id": "paso_redaccion",
                "nombre": "Redacción de Estatuto",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_firma"]
            },
            {
                "id": "paso_firma",
                "nombre": "Firma de Socios",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_inscripcion"]
            },
            {
                "id": "paso_inscripcion",
                "nombre": "Inscripción IGJ",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_fin"]
            },
            {
                "id": "paso_fin",
                "nombre": "Finalizado",
                "tipo": "auto",
                "configuracion": {"accion": "marcar_completado"}
            }
        ]
    },
    {
        "nombre": "Certificación de Firmas",
        "descripcion": "Certificación notarial de firmas.",
        "pasos": [
            {
                "id": "paso_ingreso",
                "nombre": "Ingreso de Trámite",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_firma"]
            },
            {
                "id": "paso_firma",
                "nombre": "Firma",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_certificacion"]
            },
            {
                "id": "paso_certificacion",
                "nombre": "Certificación Notarial",
                "tipo": "human",
                "configuracion": {},
                "siguiente": ["paso_fin"]
            },
            {
                "id": "paso_fin",
                "nombre": "Finalizado",
                "tipo": "auto",
                "configuracion": {"accion": "marcar_completado"}
            }
        ]
    }
]

async def seed_workflow_definitions():
    compiler = WorkflowCompiler()
    
    async with async_session_maker() as session:
        # Find an admin user to own the definitions
        result = await session.execute(
            select(Usuario).where(Usuario.rol == "administrador").limit(1)
        )
        admin = result.scalar_one_or_none()
        
        if not admin:
            # Fallback to any user if no admin exists, so we don't fail hard in development
            result = await session.execute(select(Usuario).limit(1))
            admin = result.scalar_one_or_none()
            if not admin:
                print("Error: No users found in database to act as creator. Create a user first.")
                return
            else:
                print(f"Warning: No admin found, using user {admin.email} as creator.")

        for wf_def_data in WORKFLOWS_DEF:
            nombre = wf_def_data["nombre"]
            print(f"Verificando WorkflowDefinition '{nombre}'...")
            
            result = await session.execute(
                select(WorkflowDefinition).filter_by(nombre=nombre)
            )
            wf_def_record = result.scalars().first()

            if wf_def_record:
                print(f"La definición de workflow '{nombre}' ya existe. Omitiendo.")
                continue

            print(f"Compilando workflow '{nombre}'...")
            compilation_result = compiler.compile(wf_def_data)
            
            if not compilation_result.success:
                print(f"Error compilando '{nombre}': {compilation_result.errors}")
                continue
                
            print(f"Creando WorkflowDefinition '{nombre}' en BD...")
            wf_def = WorkflowDefinition(
                nombre=nombre,
                descripcion=wf_def_data.get("descripcion", ""),
                version=1,
                definition=wf_def_data,
                id_usuario_creador=admin.id_usuario,
                activo=True,
                es_ultima_version=True
            )
            session.add(wf_def)
            await session.flush()
            
            print(f"Creando CompiledWorkflow para '{nombre}' en BD...")
            compiled_wf = CompiledWorkflow(
                definition_id=wf_def.id,
                compiled_data=compilation_result.compiled_data,
                compiled_by=admin.id_usuario,
                is_valid=True
            )
            session.add(compiled_wf)
            
            await session.commit()
            print(f"Workflow '{nombre}' (BPMN) creado con éxito!")

if __name__ == "__main__":
    asyncio.run(seed_workflow_definitions())
