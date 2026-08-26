from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID

class VersionDocumentoBase(BaseModel):
    numero_version: int
    url_archivo: str
    content_type: str = "application/octet-stream"
    size_bytes: int = 0
    hash_sha256: Optional[str] = None

class VersionDocumentoCreate(VersionDocumentoBase):
    pass

class VersionDocumentoResponse(VersionDocumentoBase):
    id_version: UUID
    id_documento: UUID
    id_creador: UUID
    fecha_creacion: datetime

    class Config:
        from_attributes = True

class DocumentoBase(BaseModel):
    id_expediente: UUID
    id_tarea: Optional[UUID] = None
    id_tipo_doc: UUID
    estado_validacion: str = "Pendiente"
    nombre_archivo: str
    metadata_documento: Dict[str, Any] = Field(default_factory=dict)

class DocumentoCreate(DocumentoBase):
    pass

class DocumentoUpdate(BaseModel):
    estado_validacion: Optional[str] = None
    nombre_archivo: Optional[str] = None
    metadata_documento: Optional[Dict[str, Any]] = None

class DocumentoResponse(DocumentoBase):
    id_documento: UUID
    id_creador: UUID
    fecha_creacion: datetime
    fecha_actualizacion: datetime
    versiones: List[VersionDocumentoResponse] = []

    class Config:
        from_attributes = True

class TipoDocumentoBase(BaseModel):
    nombre: str

class TipoDocumentoResponse(TipoDocumentoBase):
    id_tipo_doc: UUID

    class Config:
        from_attributes = True
