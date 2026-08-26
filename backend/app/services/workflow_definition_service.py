from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime

from app.models.workflow_definition import WorkflowDefinition, CompiledWorkflow
from app.schemas.workflow import WorkflowDefinitionCreate, WorkflowDefinitionUpdate
from app.core.workflow_compiler import WorkflowCompiler

class WorkflowDefinitionService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.compiler = WorkflowCompiler()
    
    async def crear(
        self,
        data: WorkflowDefinitionCreate,
        usuario_id: UUID
    ) -> WorkflowDefinition:
        """Crea una nueva definición de workflow"""
        
        definition = WorkflowDefinition(
            nombre=data.nombre,
            descripcion=data.descripcion,
            version=1,
            definition=data.model_dump(), # Pydantic v2 support
            activo=True,
            es_ultima_version=True,
            id_usuario_creador=usuario_id,
            notas_version="Versión inicial"
        )
        
        self.db.add(definition)
        await self.db.commit()
        await self.db.refresh(definition)
        
        # Auto-compilar después de crear
        await self.compilar(definition.id, usuario_id)
        
        return definition

    async def listar(self) -> List[WorkflowDefinition]:
        """Lista todas las definiciones de workflow"""
        result = await self.db.execute(
            select(WorkflowDefinition).order_by(desc(WorkflowDefinition.fecha_creacion))
        )
        return result.scalars().all()
        
    async def obtener(self, definition_id: UUID) -> Optional[WorkflowDefinition]:
        """Obtiene una definición de workflow por ID"""
        result = await self.db.execute(
            select(WorkflowDefinition).filter(WorkflowDefinition.id == definition_id)
        )
        return result.scalar_one_or_none()
    
    async def compilar(
        self,
        definition_id: UUID,
        usuario_id: UUID
    ) -> Dict[str, Any]:
        """Compila una definición de workflow"""
        
        definition = await self.obtener(definition_id)
        if not definition:
            raise ValueError("Workflow definition not found")
        
        # Usar el compilador
        result = self.compiler.compile(definition.definition)
        
        if result.success:
            # Guardar el compilado
            compiled = CompiledWorkflow(
                definition_id=definition_id,
                compiled_data=result.compiled_data,
                compiled_at=datetime.utcnow(),
                compiled_by=usuario_id,
                is_valid=True
            )
            self.db.add(compiled)
            await self.db.commit()
            
            return {
                "success": True,
                "compiled_id": compiled.id,
                "message": "Workflow compiled successfully"
            }
        else:
            # Guardar errores
            compiled = CompiledWorkflow(
                definition_id=definition_id,
                compiled_data={},
                compiled_at=datetime.utcnow(),
                compiled_by=usuario_id,
                is_valid=False,
                validation_errors=result.errors
            )
            self.db.add(compiled)
            await self.db.commit()
            
            return {
                "success": False,
                "errors": result.errors,
                "message": "Workflow compilation failed"
            }
