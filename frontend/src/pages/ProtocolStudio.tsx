import React, { useState, useEffect } from 'react';
import { 
  DndContext, 
  closestCenter,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors
} from '@dnd-kit/core';
import type { DragEndEvent } from '@dnd-kit/core';
import {
  SortableContext,
  sortableKeyboardCoordinates,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable';
import { Upload, Save, Rocket, CheckCircle, AlertCircle, ChevronLeft, Loader2, FileJson, LayoutList, Share2 } from 'lucide-react';
import { workflowDefinitionsApi } from '../api/workflowDefinitions';
import type { WorkflowDefinition, WorkflowStep } from '../api/workflowDefinitions';
import { StepList } from '../components/workflows/StepList';
import { StepPropertiesPanel } from '../components/workflows/StepPropertiesPanel';
import { ImportWorkflow } from '../components/workflows/ImportWorkflow';
import { ExportWorkflow } from '../components/workflows/ExportWorkflow';
import { WorkflowPreview } from '../components/workflows/WorkflowPreview';
import { WorkflowGraphView } from '../components/workflows/WorkflowGraphView';
import { TemplateSelector } from '../components/workflows/TemplateSelector';
import type { WorkflowTemplate } from '../components/workflows/workflowTemplates';
import { useNavigate } from 'react-router-dom';
import './ProtocolStudio.css';

const DEFAULT_STEPS: WorkflowStep[] = [
  {
    id: 'inicio',
    nombre: 'Inicio de Trámite',
    descripcion: 'Paso inicial del workflow',
    tipo: 'human',
    siguiente: []
  }
];

export const ProtocolStudio: React.FC = () => {
  const [workflow, setWorkflow] = useState<WorkflowDefinition>({
    nombre: 'Mi Workflow',
    descripcion: 'Descripción del workflow',
    pasos: DEFAULT_STEPS
  });
  const navigate = useNavigate();
  const [selectedStepId, setSelectedStepId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  // @ts-ignore
  const [saving, setSaving] = useState(false);
  // @ts-ignore
  const [publishing, setPublishing] = useState(false);
  const [showImportModal, setShowImportModal] = useState(false);
  const [compilationResult, setCompilationResult] = useState<any>(null);
  const [showPreview, setShowPreview] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<'list' | 'graph'>('list');
  const [showTemplateSelector, setShowTemplateSelector] = useState(false);

  const sensors = useSensors(
    useSensor(PointerSensor),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    })
  );

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const id = params.get('id');
    if (id) {
      cargarWorkflow(id);
    } else {
      // Intentar cargar borrador local
      const draft = localStorage.getItem('workflow_draft');
      if (draft) {
        try {
          setWorkflow(JSON.parse(draft));
        } catch (e) {
          console.error("Error al parsear borrador");
        }
      }
    }
  }, []);

  const cargarWorkflow = async (id: string) => {
    setLoading(true);
    try {
      const data = await workflowDefinitionsApi.obtener(id);
      setWorkflow(data);
    } catch (err) {
      setError('Error al cargar el workflow');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    if (active.id !== over?.id) {
      const oldIndex = workflow.pasos.findIndex(p => p.id === active.id);
      const newIndex = workflow.pasos.findIndex(p => p.id === over?.id);
      
      const newPasos = [...workflow.pasos];
      const [removed] = newPasos.splice(oldIndex, 1);
      newPasos.splice(newIndex, 0, removed);
      
      setWorkflow({ ...workflow, pasos: newPasos });
    }
  };

  const handleAddStep = (tipo: WorkflowStep['tipo']) => {
    const newStepId = `step_${Date.now()}_${Math.floor(Math.random() * 1000)}`;
    const newStep: WorkflowStep = {
      id: newStepId,
      nombre: `Nuevo Paso`,
      tipo,
      siguiente: []
    };
    
    setWorkflow(prev => ({
      ...prev,
      pasos: [...prev.pasos, newStep]
    }));
    setSelectedStepId(newStep.id);
  };

  const handleUpdateStep = (stepId: string, updates: Partial<WorkflowStep>) => {
    setWorkflow(prev => ({
      ...prev,
      pasos: prev.pasos.map(p => 
        p.id === stepId ? { ...p, ...updates } : p
      )
    }));

    if (updates.id !== undefined && updates.id !== stepId) {
      setSelectedStepId(updates.id);
      
      // Update any references to this step in other steps' 'siguiente' arrays
      setWorkflow(prev => ({
        ...prev,
        pasos: prev.pasos.map(p => {
          if (p.siguiente && p.siguiente.includes(stepId)) {
            return {
              ...p,
              siguiente: p.siguiente.map(s => s === stepId ? updates.id! : s)
            };
          }
          return p;
        })
      }));
    }
  };

  const handleDeleteStep = (stepId: string) => {
    if (workflow.pasos.length <= 1) {
      setError('El workflow debe tener al menos un paso');
      return;
    }
    
    setWorkflow(prev => ({
      ...prev,
      pasos: prev.pasos.filter(p => p.id !== stepId).map(p => {
        // Also remove this step from other steps' 'siguiente' arrays
        if (p.siguiente && p.siguiente.includes(stepId)) {
          return {
            ...p,
            siguiente: p.siguiente.filter(s => s !== stepId)
          };
        }
        return p;
      })
    }));
    
    if (selectedStepId === stepId) {
      setSelectedStepId(null);
    }
  };

  const handleCloneStep = (stepId: string) => {
    const stepToClone = workflow.pasos.find(p => p.id === stepId);
    if (!stepToClone) return;
    
    const newStep: WorkflowStep = {
      ...stepToClone,
      id: `step_${Date.now()}_${Math.floor(Math.random() * 1000)}`,
      nombre: `${stepToClone.nombre} (Copia)`,
      siguiente: [...(stepToClone.siguiente || [])], // Deep copy to avoid array reference sharing
      configuracion: stepToClone.configuracion ? JSON.parse(JSON.stringify(stepToClone.configuracion)) : undefined
    };
    
    setWorkflow(prev => {
      const index = prev.pasos.findIndex(p => p.id === stepId);
      const newPasos = [...prev.pasos];
      newPasos.splice(index + 1, 0, newStep);
      return {
        ...prev,
        pasos: newPasos
      };
    });
    setSelectedStepId(newStep.id);
  };

  const handleImportSuccess = (importedData: any) => {
    // Limpiar IDs internos si existen
    const cleanData = {
      nombre: importedData.nombre || 'Workflow Importado',
      descripcion: importedData.descripcion || '',
      pasos: importedData.pasos.map((p: any) => ({
        id: p.id || `step_${Math.random().toString(36).substr(2, 6)}`,
        nombre: p.nombre || 'Paso sin nombre',
        descripcion: p.descripcion || '',
        tipo: p.tipo || 'human',
        configuracion: p.configuracion || {},
        siguiente: p.siguiente || []
      }))
    };
    
    setWorkflow(cleanData as WorkflowDefinition);
    setSelectedStepId(null);
  };

  const handleGuardarBorrador = async () => {
    try {
      localStorage.setItem('workflow_draft', JSON.stringify(workflow));
      setSuccess('Borrador guardado localmente');
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      setError('Error al guardar borrador');
    }
  };

  const handlePublicar = async () => {
    setPublishing(true);
    setError(null);
    setCompilationResult(null);

    try {
      let workflowId = workflow.id;
      
      if (workflowId) {
        await workflowDefinitionsApi.actualizar(workflowId, workflow);
      } else {
        const created = await workflowDefinitionsApi.crear(workflow);
        workflowId = created.id;
        setWorkflow(created); // Update local state with DB ID
      }
      
      // Compilar siempre al publicar
      let result;
      if (workflowId) {
        result = await workflowDefinitionsApi.compilar(workflowId);
        setCompilationResult(result);
      }
      
      if (result?.success) {
        setSuccess('✅ Workflow publicado y compilado exitosamente');
        setShowPreview(true);
        localStorage.removeItem('workflow_draft');
      } else {
        setError(`❌ Error de compilación: ${result.errors?.join(', ')}`);
        setShowPreview(true);
      }
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      if (Array.isArray(detail)) {
        if (detail.length > 0 && typeof detail[0] === 'string') {
          setError(`Error del Motor: ${detail.join(', ')}`);
        } else {
          // Pydantic validation error array
          setError(`Error de validación: ${detail.map((e: any) => e.msg).join(', ')}`);
        }
      } else if (typeof detail === 'string') {
        setError(detail);
      } else {
        setError(err.message || 'Error al publicar el workflow');
      }
    } finally {
      setPublishing(false);
    }
  };

  const handleValidar = async () => {
    const errors: string[] = [];
    
    workflow.pasos.forEach(p => {
      if (!p.nombre.trim()) {
        errors.push(`El paso ${p.id} no tiene nombre`);
      }
      if (!p.id.trim()) {
        errors.push(`Un paso no tiene ID válido`);
      }
    });
    
    const ids = workflow.pasos.map(p => p.id);
    workflow.pasos.forEach(p => {
      if (p.siguiente) {
        p.siguiente.forEach(s => {
          if (!ids.includes(s)) {
            errors.push(`El paso ${p.id} referencia a "${s}" que no existe`);
          }
        });
      }
    });
    
    if (errors.length > 0) {
      setError(`❌ Errores de validación:\n${errors.join('\n')}`);
    } else {
      setSuccess('✅ Workflow válido (local)');
      setTimeout(() => setSuccess(null), 3000);
    }
  };

  if (loading) {
    return (
      <div className="protocol-studio-loading">
        <Loader2 size={40} className="animate-spin" />
        <p>Cargando workflow...</p>
      </div>
    );
  }

  return (
    <div className="protocol-studio">
      <div className="studio-header">
        <div className="header-left">
          <button className="btn-back" onClick={() => navigate('/configuracion')}>
            <ChevronLeft size={20} />
            Volver
          </button>
          <div className="header-info">
            <input 
              type="text" 
              className="workflow-name-input"
              value={workflow.nombre}
              onChange={(e) => setWorkflow({...workflow, nombre: e.target.value})}
              placeholder="Nombre del workflow"
            />
          </div>
        </div>
        <div className="studio-actions">
          <button className="btn-secondary" onClick={() => setShowTemplateSelector(true)}>
            <FileJson size={16} />
            Templates
          </button>
          <button className="btn-secondary" onClick={() => setShowImportModal(true)}>
            <Upload size={16} />
            Importar JSON
          </button>
          <ExportWorkflow workflow={workflow} />
          <button className="btn-secondary" onClick={handleValidar}>
            <CheckCircle size={18} />
            Validar
          </button>
          <button className="btn-secondary" onClick={handleGuardarBorrador} disabled={saving || publishing}>
            <Save size={18} />
            Guardar Borrador
          </button>
          <button className="btn-primary" onClick={handlePublicar} disabled={publishing}>
            {publishing ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                Publicando...
              </>
            ) : (
              <>
                <Rocket size={18} />
                Publicar
              </>
            )}
          </button>
        </div>
      </div>

      {error && (
        <div className="message error">
          <AlertCircle size={18} />
          <span>{error}</span>
          <button onClick={() => setError(null)}>✕</button>
        </div>
      )}
      {success && (
        <div className="message success">
          <CheckCircle size={18} />
          <span>{success}</span>
          <button onClick={() => setSuccess(null)}>✕</button>
        </div>
      )}

      <div className="studio-body">
        <DndContext
          sensors={sensors}
          collisionDetection={closestCenter}
          onDragEnd={handleDragEnd}
        >
          <div className="studio-grid">
            <div className="step-list-container glass-effect" style={{ flex: viewMode === 'graph' ? 2 : 1 }}>
              <div className="list-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
                  <h3>📋 Pasos</h3>
                  <div className="view-toggle" style={{ display: 'flex', background: 'var(--bg-primary)', borderRadius: '4px', padding: '2px' }}>
                    <button 
                      className={`btn-icon ${viewMode === 'list' ? 'active' : ''}`}
                      onClick={() => setViewMode('list')}
                      title="Vista de Lista"
                      style={{ padding: '4px 8px', borderRadius: '4px', border: 'none', background: viewMode === 'list' ? 'var(--accent-color)' : 'transparent', color: viewMode === 'list' ? 'white' : 'var(--text-secondary)' }}
                    >
                      <LayoutList size={16} />
                    </button>
                    <button 
                      className={`btn-icon ${viewMode === 'graph' ? 'active' : ''}`}
                      onClick={() => setViewMode('graph')}
                      title="Vista de Grafo"
                      style={{ padding: '4px 8px', borderRadius: '4px', border: 'none', background: viewMode === 'graph' ? 'var(--accent-color)' : 'transparent', color: viewMode === 'graph' ? 'white' : 'var(--text-secondary)' }}
                    >
                      <Share2 size={16} />
                    </button>
                  </div>
                </div>
                <div className="add-buttons">
                  <button 
                    className="btn-add-step" 
                    onClick={() => handleAddStep('human')}
                    title="Añadir paso humano"
                  >
                    👤
                  </button>
                  <button 
                    className="btn-add-step" 
                    onClick={() => handleAddStep('auto')}
                    title="Añadir paso automático"
                  >
                    🤖
                  </button>
                  <button 
                    className="btn-add-step" 
                    onClick={() => handleAddStep('decision')}
                    title="Añadir paso de decisión"
                  >
                    🔀
                  </button>
                  <button 
                    className="btn-add-step" 
                    onClick={() => handleAddStep('form')}
                    title="Añadir paso de formulario"
                  >
                    📝
                  </button>
                </div>
              </div>
              
              
              {viewMode === 'list' ? (
                <SortableContext
                  items={workflow.pasos.map(p => p.id)}
                  strategy={verticalListSortingStrategy}
                >
                  <StepList
                    steps={workflow.pasos}
                    selectedStepId={selectedStepId}
                    onSelectStep={setSelectedStepId}
                    onDeleteStep={handleDeleteStep}
                    onCloneStep={handleCloneStep}
                  />
                </SortableContext>
              ) : (
                <WorkflowGraphView
                  steps={workflow.pasos}
                  selectedStepId={selectedStepId}
                  onSelectStep={setSelectedStepId}
                  onUpdateSteps={(newSteps) => setWorkflow({ ...workflow, pasos: newSteps })}
                />
              )}
            </div>

            <div className="properties-container glass-effect">
              <StepPropertiesPanel
                key={workflow.pasos.findIndex(p => p.id === selectedStepId)}
                step={workflow.pasos.find(p => p.id === selectedStepId)}
                allSteps={workflow.pasos}
                onUpdate={handleUpdateStep}
                onClose={() => setSelectedStepId(null)}
              />
            </div>

            <div className="preview-container glass-effect">
              <WorkflowPreview
                workflow={workflow}
                compilationResult={compilationResult}
                onToggle={() => setShowPreview(!showPreview)}
                isVisible={showPreview}
              />
            </div>
          </div>
        </DndContext>
      </div>
      
      {/* Import Modal */}
      <ImportWorkflow
        isOpen={showImportModal}
        onClose={() => setShowImportModal(false)}
        onImport={handleImportSuccess}
      />
      
      {/* Template Selector Modal */}
      <TemplateSelector
        isOpen={showTemplateSelector}
        onClose={() => setShowTemplateSelector(false)}
        onSelect={(template: WorkflowTemplate) => {
          setWorkflow({
            nombre: template.nombre,
            descripcion: template.descripcion,
            pasos: template.pasos
          });
          setSelectedStepId(null);
          setSuccess('Template cargado exitosamente');
          setTimeout(() => setSuccess(null), 3000);
        }}
      />
    </div>
  );
};
