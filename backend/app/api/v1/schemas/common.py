from typing import TypeVar, Generic, List, Optional
from pydantic import BaseModel, Field

T = TypeVar("T")

class PaginationParams:
    def __init__(self, page: int = 1, page_size: int = 20):
        self.page = page
        self.page_size = page_size
        
    @property
    def skip(self) -> int:
        return (self.page - 1) * self.page_size

class Pagination(BaseModel):
    page: int = Field(default=1, ge=1, description="Número de página (1-based)")
    page_size: int = Field(default=20, ge=1, le=100, description="Cantidad de elementos por página")
    total_items: int = Field(description="Total de elementos que coinciden con los filtros")
    total_pages: int = Field(description="Total de páginas disponibles")

class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    pagination: Pagination

class ErrorResponse(BaseModel):
    code: str = Field(..., description="Código de error interno de la aplicación (ej: WORKFLOW_NOT_FOUND)")
    message: str = Field(..., description="Mensaje legible para el usuario")
    details: Optional[dict] = Field(default=None, description="Detalles adicionales del error")
