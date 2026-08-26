from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, Any
from uuid import UUID

from app.models.system import ParametroSistema

class ParametrosService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def obtener(self, clave: str) -> Optional[ParametroSistema]:
        result = await self.db.execute(
            select(ParametroSistema).where(ParametroSistema.clave == clave)
        )
        return result.scalar_one_or_none()
    
    async def listar(self):
        result = await self.db.execute(select(ParametroSistema))
        return result.scalars().all()
    
    async def obtener_valor(self, clave: str, default: Any = None) -> Any:
        parametro = await self.obtener(clave)
        if not parametro:
            return default
        
        tipo = parametro.tipo_dato
        valor = parametro.valor
        
        if tipo == "int":
            return int(valor)
        elif tipo == "float":
            return float(valor)
        elif tipo == "bool":
            return valor.lower() == "true"
        elif tipo == "json":
            import json
            return json.loads(valor)
        else:
            return valor
    
    async def actualizar(self, clave: str, valor: Any, usuario_id: UUID, tipo_dato: str = "string") -> ParametroSistema:
        parametro = await self.obtener(clave)
        
        if parametro:
            parametro.valor = str(valor)
            parametro.tipo_dato = tipo_dato
            parametro.id_usuario_actualizador = usuario_id
        else:
            parametro = ParametroSistema(
                clave=clave,
                valor=str(valor),
                tipo_dato=tipo_dato,
                id_usuario_actualizador=usuario_id
            )
            self.db.add(parametro)
        
        await self.db.commit()
        await self.db.refresh(parametro)
        return parametro
