import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.infrastructure.database.session import async_session_maker
from app.models.operation import Workflow, Estado, Transicion, PlantillaTarea
from sqlalchemy import select

WORKFLOWS_DEF = [
    {
        "nombre": "COMPRAVENTA_DE_INMUEBLE",
        "estados": [
            {"nombre": "Ingreso de Trámite", "sla": 24, "tarea": {"titulo": "Solicitar DNI de Partes", "desc": "Contactar al cliente para DNI.", "tipo": "documentacion"}},
            {"nombre": "Revisión Documental", "sla": 48, "tarea": {"titulo": "Verificar Título de Propiedad", "desc": "Revisar título en regla.", "tipo": "revision"}},
            {"nombre": "Preparación de Escritura", "sla": 72, "tarea": {"titulo": "Redactar Borrador", "desc": "Redactar borrador de la escritura.", "tipo": "general"}},
            {"nombre": "Firma", "sla": 24, "tarea": {"titulo": "Coordinar Firma", "desc": "Agendar cita para la firma.", "tipo": "coordinacion"}},
            {"nombre": "Inscripción en Registro", "sla": 168, "tarea": {"titulo": "Enviar a Registro", "desc": "Presentar escritura en registro.", "tipo": "tramite"}},
            {"nombre": "Finalizado", "sla": None, "tarea": None}
        ]
    },
    {
        "nombre": "SUCESION",
        "estados": [
            {"nombre": "Ingreso de Trámite", "sla": 48, "tarea": {"titulo": "Solicitar Certificado de Defunción", "desc": "Recopilar actas y certificados.", "tipo": "documentacion"}},
            {"nombre": "Declaratoria de Herederos", "sla": 360, "tarea": {"titulo": "Presentar Escrito Inicial", "desc": "Iniciar trámite en juzgado.", "tipo": "tramite"}},
            {"nombre": "Pago de Tasas", "sla": 72, "tarea": {"titulo": "Liquidar Tasa de Justicia", "desc": "Pagar tasas correspondientes.", "tipo": "general"}},
            {"nombre": "Inscripción en Registro", "sla": 168, "tarea": {"titulo": "Inscribir Declaratoria", "desc": "Inscribir en el registro.", "tipo": "tramite"}},
            {"nombre": "Finalizado", "sla": None, "tarea": None}
        ]
    },
    {
        "nombre": "PODER",
        "estados": [
            {"nombre": "Ingreso de Trámite", "sla": 24, "tarea": {"titulo": "Solicitar DNI del Otorgante", "desc": "Identificar al otorgante.", "tipo": "documentacion"}},
            {"nombre": "Redacción de Poder", "sla": 48, "tarea": {"titulo": "Redactar Texto del Poder", "desc": "Confeccionar el poder notarial.", "tipo": "general"}},
            {"nombre": "Firma", "sla": 24, "tarea": {"titulo": "Agendar Firma", "desc": "Citar para firma del poder.", "tipo": "coordinacion"}},
            {"nombre": "Legalización", "sla": 72, "tarea": {"titulo": "Legalizar en Colegio", "desc": "Enviar al Colegio Notarial.", "tipo": "tramite"}},
            {"nombre": "Finalizado", "sla": None, "tarea": None}
        ]
    },
    {
        "nombre": "SOCIEDAD",
        "estados": [
            {"nombre": "Ingreso de Trámite", "sla": 24, "tarea": {"titulo": "Solicitar DNIs de Socios", "desc": "Documentación de los socios.", "tipo": "documentacion"}},
            {"nombre": "Reserva de Nombre", "sla": 72, "tarea": {"titulo": "Reservar Nombre IGJ", "desc": "Asegurar denominación social.", "tipo": "tramite"}},
            {"nombre": "Redacción de Estatuto", "sla": 96, "tarea": {"titulo": "Redactar Contrato Social", "desc": "Elaborar estatuto de la sociedad.", "tipo": "general"}},
            {"nombre": "Firma de Socios", "sla": 24, "tarea": {"titulo": "Coordinar Firma de Socios", "desc": "Agendar cita para firmas.", "tipo": "coordinacion"}},
            {"nombre": "Inscripción IGJ", "sla": 336, "tarea": {"titulo": "Inscribir Sociedad", "desc": "Presentar trámite en IGJ/DPPJ.", "tipo": "tramite"}},
            {"nombre": "Finalizado", "sla": None, "tarea": None}
        ]
    },
    {
        "nombre": "CERTIFICACION",
        "estados": [
            {"nombre": "Ingreso de Trámite", "sla": 12, "tarea": {"titulo": "Revisar Documento", "desc": "Analizar documento a certificar.", "tipo": "revision"}},
            {"nombre": "Firma", "sla": 12, "tarea": {"titulo": "Agendar Firma", "desc": "Coordinar comparecencia.", "tipo": "coordinacion"}},
            {"nombre": "Certificación Notarial", "sla": 12, "tarea": {"titulo": "Firmar y Sellar", "desc": "Agregar foja de certificación.", "tipo": "general"}},
            {"nombre": "Finalizado", "sla": None, "tarea": None}
        ]
    }
]

async def seed_workflows():
    async with async_session_maker() as session:
        for wf_def in WORKFLOWS_DEF:
            nombre = wf_def["nombre"]
            print(f"Verificando workflow '{nombre}'...")
            result = await session.execute(select(Workflow).filter_by(nombre=nombre))
            workflow = result.scalar_one_or_none()

            if workflow:
                print(f"El workflow '{nombre}' ya existe. Omitiendo.")
                continue

            print(f"Creando workflow '{nombre}'...")
            workflow = Workflow(nombre=nombre, version="1.0", activo=True)
            session.add(workflow)
            await session.flush()

            estados_obj = []
            for i, ed in enumerate(wf_def["estados"]):
                estado = Estado(
                    id_workflow=workflow.id_workflow,
                    nombre=ed["nombre"],
                    sla_esperado_horas=ed["sla"]
                )
                session.add(estado)
                await session.flush()
                estados_obj.append(estado)

                if ed["tarea"]:
                    t = ed["tarea"]
                    plantilla = PlantillaTarea(
                        id_estado=estado.id_estado,
                        titulo=t["titulo"],
                        descripcion=t["desc"],
                        tipo_tarea=t["tipo"],
                        es_automatica=True
                    )
                    session.add(plantilla)

            for i in range(len(estados_obj) - 1):
                transicion = Transicion(
                    id_estado_origen=estados_obj[i].id_estado,
                    id_estado_destino=estados_obj[i+1].id_estado,
                    reglas_avance={}
                )
                session.add(transicion)

            await session.commit()
            print(f"Workflow '{nombre}' creado con éxito!")

if __name__ == "__main__":
    asyncio.run(seed_workflows())
