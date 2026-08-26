import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { 
  DndContext, 
  closestCenter,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
} from '@dnd-kit/core';
import type { DragEndEvent } from '@dnd-kit/core';
import {
  arrayMove,
  SortableContext,
  sortableKeyboardCoordinates,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable';
import { Save, CheckCircle, Code, Eye, ArrowLeft } from 'lucide-react';

import { protocolosApi } from '../../api/protocolos';
import { arancelesApi } from '../../api/aranceles';
import type { WorkflowDefinition, WorkflowStep } from '../../types/workflow';

import { ComponentsPalette } from './ComponentsPalette';
import { SortableStep } from './SortableStep';
import { PropertiesPanel } from './PropertiesPanel';
import './ProtocolEditor.css';

const ProtocolEditor: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  
  const [definition, setDefinition] = useState<WorkflowDefinition | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'visual' | 'json'>('visual');
  const [selectedStepId, setSelectedStepId] = useState<string | null>(null);
  const [isDraft, setIsDraft] = useState(false);
  const [arancelNombre, setArancelNombre] = useState('');

  const sensors = useSensors(
    useSensor(PointerSensor),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    })
  );

  useEffect(() => {
    const loadProtocolo = async () => {
      if (!id) return;
      try {
        setLoading(true);
        // Intentar cargar borrador local
        const draft = localStorage.getItem(`protocol_draft_${id}`);
        if (draft) {
          setDefinition(JSON.parse(draft));
          setIsDraft(true);
        } else {
          // Cargar desde BD
          const versiones = await protocolosApi.listarVersionesPorArancel(id);
          const activa = versiones.find((v: any) => v.activo && v.es_ultima_version);
          if (activa) {
            // Reconstruir definition si no existe, o usar si existe
            let loadedDef: WorkflowDefinition;
            if (activa.pasos && activa.pasos.length > 0 && (activa.pasos[0] as any).type) {
              // Ya tiene formato de Definition (simplificado para MVP)
              loadedDef = {
                schema_version: 1,
                workflow: {
                  id: activa.id_protocolo,
                  nombre: activa.nombre,
                  version: activa.version
                },
                steps: activa.pasos as unknown as WorkflowStep[]
              };
            } else {
              // Legacy conversion
              loadedDef = {
                schema_version: 1,
                workflow: {
                  id: activa.id_protocolo,
                  nombre: activa.nombre,
                  version: activa.version
                },
                steps: activa.pasos.map((p: any) => ({
                  id: p.nombre.toLowerCase().replace(/\s+/g, '_'),
                  type: 'paso',
                  nombre: p.nombre,
                  descripcion: p.descripcion,
                  requerido: true
                }))
              };
            }
            setDefinition(loadedDef);
          }
        }
        
        // Cargar nombre del arancel
        const aranceles = await arancelesApi.listar();
        const arancel = aranceles.find(a => a.id_arancel === id);
        if (arancel) {
          setArancelNombre(arancel.tipo_tramite);
        }
      } catch (error) {
        console.error('Error loading protocol:', error);
      } finally {
        setLoading(false);
      }
    };
    loadProtocolo();
  }, [id]);

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    
    if (active.id !== over?.id && definition) {
      setDefinition((prev) => {
        if (!prev) return prev;
        const oldIndex = prev.steps.findIndex((s) => s.id === active.id);
        const newIndex = prev.steps.findIndex((s) => s.id === over?.id);
        
        const newSteps = arrayMove(prev.steps, oldIndex, newIndex);
        return { ...prev, steps: newSteps };
      });
      setIsDraft(true);
    }
  };

  const addStep = (type: WorkflowStep['type']) => {
    if (!definition) return;
    
    const newId = `${type}_${Date.now()}`;
    const newStep: WorkflowStep = {
      id: newId,
      type,
      nombre: `Nuevo ${type}`,
      requerido: true
    };
    
    setDefinition(prev => {
      if (!prev) return prev;
      return {
        ...prev,
        steps: [...prev.steps, newStep]
      };
    });
    setSelectedStepId(newId);
    setIsDraft(true);
  };

  const updateStep = (stepId: string, updates: Partial<WorkflowStep>) => {
    if (!definition) return;
    
    setDefinition(prev => {
      if (!prev) return prev;
      return {
        ...prev,
        steps: prev.steps.map(s => s.id === stepId ? { ...s, ...updates } : s)
      };
    });
    setIsDraft(true);
  };

  const deleteStep = (stepId: string) => {
    if (!definition) return;
    
    setDefinition(prev => {
      if (!prev) return prev;
      return {
        ...prev,
        steps: prev.steps.filter(s => s.id !== stepId)
      };
    });
    if (selectedStepId === stepId) setSelectedStepId(null);
    setIsDraft(true);
  };

  const handleSaveDraft = () => {
    if (definition && id) {
      localStorage.setItem(`protocol_draft_${id}`, JSON.stringify(definition));
      setIsDraft(true);
      alert('Borrador guardado localmente');
    }
  };

  const validateWorkflow = (): string[] => {
    const errors: string[] = [];
    if (!definition) return ['No hay definición'];
    
    const ids = new Set<string>();
    
    // Check IDs and build set
    definition.steps.forEach((step, i) => {
      if (!step.id) errors.push(`Paso #${i+1} no tiene ID`);
      if (ids.has(step.id)) errors.push(`ID duplicado: ${step.id}`);
      ids.add(step.id);
      
      if (!step.nombre) errors.push(`Paso ${step.id || i+1} no tiene nombre`);
    });
    
    // Check references
    definition.steps.forEach(step => {
      if (step.next_step_id && !ids.has(step.next_step_id)) {
        errors.push(`Paso ${step.nombre} referencia a ID inexistente: ${step.next_step_id}`);
      }
      
      if (step.type === 'decision' && step.branches) {
        if (step.branches.length === 0) {
           errors.push(`Decisión ${step.nombre} no tiene ramas configuradas`);
        }
        step.branches.forEach(b => {
          if (!b.next_step_id || !ids.has(b.next_step_id)) {
            errors.push(`Rama '${b.nombre}' en ${step.nombre} referencia a ID inexistente`);
          }
        });
      }
    });
    
    return errors;
  };

  const handlePublish = async () => {
    const errors = validateWorkflow();
    if (errors.length > 0) {
      alert(`No se puede publicar. Errores encontrados:\n- ${errors.join('\n- ')}`);
      return;
    }
    
    try {
      if (!id || !definition) return;
      
      // En un flujo real, obtendríamos el ID del protocolo activo para llamar a actualizar_protocolo
      const versiones = await protocolosApi.listarVersionesPorArancel(id);
      const activa = versiones.find((v: any) => v.activo && v.es_ultima_version);
      
      if (activa) {
        await protocolosApi.actualizar(activa.id_protocolo, {
          nombre: definition.workflow.nombre,
          descripcion: activa.descripcion,
          pasos: definition.steps,
          configuracion: { flujo: 'dinamico', schema_version: definition.schema_version }
        });
        
        localStorage.removeItem(`protocol_draft_${id}`);
        setIsDraft(false);
        alert('Workflow publicado exitosamente (nueva versión creada)');
        navigate('/aranceles');
      }
    } catch (err) {
      console.error(err);
      alert('Error al publicar workflow');
    }
  };

  if (loading || !definition) {
    return <div className="p-8">Cargando editor...</div>;
  }

  const selectedStep = definition.steps.find(s => s.id === selectedStepId) || null;

  return (
    <div className="protocol-editor-page">
      {/* HEADER */}
      <div className="editor-header glass-panel">
        <div className="header-left">
          <button className="btn-icon" onClick={() => navigate('/aranceles')}>
            <ArrowLeft size={20} />
          </button>
          <div>
            <h1>{arancelNombre}</h1>
            <div className="status-indicator">
              <span className={`status-dot ${isDraft ? 'draft' : 'published'}`}></span>
              {isDraft ? 'Borrador · cambios sin publicar' : `Publicado · v${definition.workflow.version}`}
            </div>
          </div>
        </div>
        
        <div className="header-right">
          <div className="view-toggles">
            <button 
              className={`toggle-btn ${activeTab === 'visual' ? 'active' : ''}`}
              onClick={() => setActiveTab('visual')}
            >
              <Eye size={16} /> Visual
            </button>
            <button 
              className={`toggle-btn ${activeTab === 'json' ? 'active' : ''}`}
              onClick={() => setActiveTab('json')}
            >
              <Code size={16} /> JSON (Dev)
            </button>
          </div>
          
          <button className="btn btn-secondary" onClick={handleSaveDraft}>
            <Save size={16} /> Guardar Borrador
          </button>
          <button className="btn btn-primary" onClick={handlePublish}>
            <CheckCircle size={16} /> Validar y Publicar
          </button>
        </div>
      </div>

      {/* WORKSPACE */}
      <div className="editor-workspace">
        {activeTab === 'visual' ? (
          <>
            <ComponentsPalette onAddStep={addStep} />
            
            <div className="canvas-column">
              <h3>Workflow Canvas</h3>
              <div className="canvas-area">
                <DndContext 
                  sensors={sensors}
                  collisionDetection={closestCenter}
                  onDragEnd={handleDragEnd}
                >
                  <SortableContext 
                    items={definition.steps.map(s => s.id)}
                    strategy={verticalListSortingStrategy}
                  >
                    {definition.steps.map((step, index) => (
                      <SortableStep 
                        key={step.id}
                        step={step}
                        index={index}
                        isSelected={selectedStepId === step.id}
                        onSelect={() => setSelectedStepId(step.id)}
                        onDelete={() => deleteStep(step.id)}
                      />
                    ))}
                  </SortableContext>
                </DndContext>
                
                {definition.steps.length === 0 && (
                  <div className="empty-canvas">
                    Arrastra o haz clic en los componentes para comenzar
                  </div>
                )}
              </div>
            </div>
            
            <div className="properties-column glass-panel">
              <PropertiesPanel 
                step={selectedStep} 
                onUpdate={(updates) => {
                  if (selectedStep) updateStep(selectedStep.id, updates);
                }} 
              />
            </div>
          </>
        ) : (
          <div className="json-view glass-panel">
            <pre>{JSON.stringify(definition, null, 2)}</pre>
          </div>
        )}
      </div>
    </div>
  );
};

export default ProtocolEditor;
