import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, JSON
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Custom JSON type to support SQLite fallback for testing
CustomJSON = JSON().with_variant(JSONB, "postgresql")


class Base(DeclarativeBase):
    """Clase base para todos los modelos de SQLAlchemy."""
    
    # Podríamos definir aquí columnas comunes como created_at o updated_at
    # si se desea para toda la plataforma
    # created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    pass
