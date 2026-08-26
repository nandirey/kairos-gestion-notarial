import os
import shutil
import hashlib
from uuid import UUID
from datetime import datetime, timezone
from typing import List, Tuple, Optional, Dict, Any
from fastapi import UploadFile, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload
from collections import namedtuple

from app.models.documentation import Documento, VersionDocumento, TipoDocumento
from app.models.core import Usuario
from app.api.v1.schemas.documento import DocumentoCreate, DocumentoUpdate

# Configuración básica para el MVP
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

class DocumentoService:
    @staticmethod
    async def get_documento(db: AsyncSession, id_documento: UUID) -> Documento:
        stmt = select(Documento).options(selectinload(Documento.versiones)).filter(Documento.id_documento == id_documento)
        result = await db.execute(stmt)
        documento = result.scalar_one_or_none()
        if not documento:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Documento {id_documento} no encontrado"
            )
        return documento

    @staticmethod
    async def get_documentos_by_expediente(
        db: AsyncSession, 
        id_expediente: UUID, 
        skip: int = 0, 
        limit: int = 100
    ) -> Tuple[List[Documento], int]:
        from sqlalchemy import func
        # Contar total
        count_stmt = select(func.count(Documento.id_documento)).filter(Documento.id_expediente == id_expediente)
        total = await db.scalar(count_stmt)

        # Obtener paginado
        stmt = select(Documento).options(selectinload(Documento.versiones)).filter(Documento.id_expediente == id_expediente).offset(skip).limit(limit)
        result = await db.execute(stmt)
        documentos = list(result.scalars().all())
        
        return documentos, total

    @staticmethod
    async def _save_upload_file(file: UploadFile, documento_id: UUID, version: int) -> Tuple[str, str, int]:
        # Generar ruta segura
        extension = os.path.splitext(file.filename)[1] if file.filename else ""
        filename = f"{documento_id}_v{version}{extension}"
        file_path = os.path.join(UPLOAD_DIR, filename)
        
        # Guardar y calcular hash/size
        size = 0
        sha256_hash = hashlib.sha256()
        
        with open(file_path, "wb") as buffer:
            while chunk := await file.read(8192):
                buffer.write(chunk)
                sha256_hash.update(chunk)
                size += len(chunk)
                
        # IMPORTANTE: Rebobinar el archivo por si se vuelve a usar en el mismo request (aunque aquí no lo usamos más)
        await file.seek(0)
        
        return f"/uploads/{filename}", sha256_hash.hexdigest(), size

    @staticmethod
    async def create_documento(
        db: AsyncSession, 
        id_expediente: UUID, 
        documento_in: DocumentoCreate, 
        file: UploadFile,
        current_user: Usuario
    ) -> Documento:
        
        # Validar tipo de documento
        stmt_tipo = select(TipoDocumento).filter(TipoDocumento.id_tipo_doc == documento_in.id_tipo_doc)
        result_tipo = await db.execute(stmt_tipo)
        if not result_tipo.scalar_one_or_none():
             raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"TipoDocumento {documento_in.id_tipo_doc} no válido"
            )

        db_documento = Documento(
            id_expediente=id_expediente,
            id_tarea=documento_in.id_tarea,
            id_tipo_doc=documento_in.id_tipo_doc,
            id_creador=current_user.id_usuario,
            estado_validacion=documento_in.estado_validacion,
            nombre_archivo=documento_in.nombre_archivo,
            metadata_documento=documento_in.metadata_documento
        )
        db.add(db_documento)
        await db.flush() # Para obtener el ID del documento
        
        # Guardar archivo
        url_archivo, hash_sha256, size_bytes = await DocumentoService._save_upload_file(file, db_documento.id_documento, 1)

        db_version = VersionDocumento(
            id_documento=db_documento.id_documento,
            id_creador=current_user.id_usuario,
            numero_version=1,
            url_archivo=url_archivo,
            content_type=file.content_type or "application/octet-stream",
            size_bytes=size_bytes,
            hash_sha256=hash_sha256
        )
        db.add(db_version)
        
        await db.commit()
        await db.refresh(db_documento)
        return db_documento

    @staticmethod
    async def add_version(
        db: AsyncSession, 
        id_documento: UUID, 
        file: UploadFile,
        current_user: Usuario
    ) -> Documento:
        documento = await DocumentoService.get_documento(db, id_documento)
        
        # Obtener nueva versión
        next_version_num = max([v.numero_version for v in documento.versiones], default=0) + 1
        
        url_archivo, hash_sha256, size_bytes = await DocumentoService._save_upload_file(file, documento.id_documento, next_version_num)

        db_version = VersionDocumento(
            id_documento=documento.id_documento,
            id_creador=current_user.id_usuario,
            numero_version=next_version_num,
            url_archivo=url_archivo,
            content_type=file.content_type or "application/octet-stream",
            size_bytes=size_bytes,
            hash_sha256=hash_sha256
        )
        db.add(db_version)
        
        # Actualizar fecha del documento
        documento.fecha_actualizacion = datetime.now(timezone.utc)
        
        await db.commit()
        await db.refresh(documento)
        return documento

    @staticmethod
    async def update_estado(
        db: AsyncSession, 
        id_documento: UUID, 
        estado_validacion: str,
        current_user: Usuario
    ) -> Documento:
        documento = await DocumentoService.get_documento(db, id_documento)
        documento.estado_validacion = estado_validacion
        documento.fecha_actualizacion = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(documento)
        return documento

    @staticmethod
    async def _obtener_requisitos_estado(tipo_tramite: str, estado_actual: str) -> List[Any]:
        # Mock de requisitos basado en el tipo de trámite y estado actual
        Requisito = namedtuple('Requisito', ['tipo_documento', 'requerido'])
        
        requisitos_db = {
            "COMPRAVENTA_DE_INMUEBLE": {
                "Solicitud Inicial": [
                    Requisito("DNI Comprador", True),
                    Requisito("DNI Vendedor", True),
                    Requisito("Reserva", False)
                ],
                "Revisión de Documentación": [
                    Requisito("DNI Comprador", True),
                    Requisito("DNI Vendedor", True),
                    Requisito("Título de Propiedad", True),
                    Requisito("Informe de Dominio", True)
                ]
            }
        }
        
        # Si no hay requisitos específicos, requerir solo DNI por defecto
        return requisitos_db.get(tipo_tramite, {}).get(estado_actual, [
            Requisito("DNI", True)
        ])

    @staticmethod
    async def validar_documentos_requeridos(
        db: AsyncSession,
        expediente_id: UUID,
        tipo_tramite: str,
        estado_actual: str
    ) -> Dict[str, Any]:
        requisitos = await DocumentoService._obtener_requisitos_estado(tipo_tramite, estado_actual)
        documentos, _ = await DocumentoService.get_documentos_by_expediente(db, expediente_id, limit=1000)
        
        resultado = {
            "cumple": True,
            "requisitos": [],
            "faltantes": [],
            "pendientes": []
        }
        
        for req in requisitos:
            # Buscar si el expediente tiene algún documento de este tipo_documento
            # En nuestro modelo, el tipo viene por la relación id_tipo_doc,
            # pero asumiremos el nombre_archivo o metadata para simplificar si no hay join de tipo
            # Para el MVP lo comprobamos contra el nombre del archivo o metadata temporalmente.
            # Lo correcto es hacer un join con TipoDocumento, pero vamos a asumir que podemos encontrarlo
            # por metadata_documento.get("tipo") o similar.
            doc = next(
                (d for d in documentos if (d.metadata_documento and d.metadata_documento.get("tipo") == req.tipo_documento) or req.tipo_documento.lower() in (d.nombre_archivo or "").lower()),
                None
            )
            
            if not doc and req.requerido:
                resultado["cumple"] = False
                resultado["faltantes"].append(req.tipo_documento)
            elif doc and doc.estado_validacion != "Aprobado":
                resultado["cumple"] = False
                resultado["pendientes"].append({
                    "tipo": req.tipo_documento,
                    "estado": doc.estado_validacion
                })
            
            resultado["requisitos"].append({
                "tipo": req.tipo_documento,
                "requerido": req.requerido,
                "cumplido": doc is not None and doc.estado_validacion == "Aprobado"
            })
        
        return resultado
