import React, { useState } from 'react';
import { X, Plus, GitBranch, Trash2 } from 'lucide-react';
import type { WorkflowStep } from '../../api/workflowDefinitions';
import './StepPropertiesPanel.css';

interface StepPropertiesPanelProps {
  step?: WorkflowStep;
  allSteps: WorkflowStep[];
  onUpdate: (stepId: string, updates: Partial<WorkflowStep>) => void;
  onClose: () => void;
}

export const StepPropertiesPanel: React.FC<StepPropertiesPanelProps> = ({
  step,
  allSteps,
  onUpdate,
  onClose
}) => {
  const [newSiguiente, setNewSiguiente] = useState('');
  const [newCondition, setNewCondition] = useState<{
    label: string;
    expresion: string;
    siguiente: string;
  }>({
    label: '',
    expresion: '',
    siguiente: '',
  });

  if (!step) {
    return (
      <div className="properties-panel empty">
        <div className="empty-state">
          <p>📐 Selecciona un paso</p>
          <span>Haz clic en un paso de la lista para editar sus propiedades</span>
        </div>
      </div>
    );
  }

  const handleAddSiguiente = () => {
    if (!newSiguiente || step.siguiente?.includes(newSiguiente)) return;
    const siguientes = [...(step.siguiente || []), newSiguiente];
    onUpdate(step.id, { siguiente: siguientes });
    setNewSiguiente('');
  };

  const handleRemoveSiguiente = (id: string) => {
    const siguientes = (step.siguiente || []).filter(s => s !== id);
    onUpdate(step.id, { siguiente: siguientes });
  };

  const handleAddCondition = () => {
    if (!newCondition.label || !newCondition.expresion || !newCondition.siguiente) {
      return;
    }

    const currentConditions = step.configuracion?.condiciones || [];
    const updatedConfig = {
      ...step.configuracion,
      condiciones: [...currentConditions, { ...newCondition }]
    };

    onUpdate(step.id, { configuracion: updatedConfig });
    setNewCondition({ label: '', expresion: '', siguiente: '' });
  };

  const handleUpdateCondition = (index: number, field: string, value: string) => {
    const currentConditions = step.configuracion?.condiciones || [];
    const updatedConditions = currentConditions.map((cond: any, i: number) =>
      i === index ? { ...cond, [field]: value } : cond
    );

    onUpdate(step.id, {
      configuracion: { ...step.configuracion, condiciones: updatedConditions }
    });
  };

  const handleRemoveCondition = (index: number) => {
    const currentConditions = step.configuracion?.condiciones || [];
    const updatedConditions = currentConditions.filter((_: any, i: number) => i !== index);

    onUpdate(step.id, {
      configuracion: { ...step.configuracion, condiciones: updatedConditions }
    });
  };

  const availableSteps = allSteps
    .filter(s => s.id !== step.id && !step.siguiente?.includes(s.id));

  return (
    <div className="properties-panel">
      <div className="panel-header">
        <h4>✏️ Editar Paso</h4>
        <button className="btn-close-panel" onClick={onClose}>
          <X size={18} />
        </button>
      </div>

      <div className="panel-body">
        <div className="form-group">
          <label>ID</label>
          <input
            type="text"
            value={step.id}
            onChange={(e) => onUpdate(step.id, { id: e.target.value })}
            placeholder="identificador_unico"
          />
        </div>

        <div className="form-group">
          <label>Nombre *</label>
          <input
            type="text"
            value={step.nombre}
            onChange={(e) => onUpdate(step.id, { nombre: e.target.value })}
            placeholder="Nombre del paso"
          />
        </div>

        <div className="form-group">
          <label>Descripción</label>
          <textarea
            value={step.descripcion || ''}
            onChange={(e) => onUpdate(step.id, { descripcion: e.target.value })}
            placeholder="Descripción del paso"
            rows={2}
          />
        </div>

        <div className="form-group">
          <label>Tipo</label>
          <select
            value={step.tipo}
            onChange={(e) => onUpdate(step.id, { tipo: e.target.value as any })}
          >
            <option value="human">👤 Humano</option>
            <option value="auto">🤖 Automático</option>
            <option value="decision">🔀 Decisión</option>
            <option value="form">📝 Formulario</option>
          </select>
        </div>

        <div className="form-group">
          <label>
            {step.tipo === 'decision' ? 'Siguiente por defecto (Fallback)' : 'Siguiente(s)'}
          </label>
          {step.tipo === 'decision' && (
            <span style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px', display: 'block' }}>
              Paso al que irá el flujo si no se cumple ninguna de las condiciones de arriba. (Ej. un paso de revisión manual).
            </span>
          )}
          <div className="siguiente-list">
            {(step.siguiente || []).map(id => {
              const targetStep = allSteps.find(s => s.id === id);
              const displayName = targetStep ? targetStep.nombre : id;
              return (
                <div key={id} className="siguiente-tag">
                  <span>{displayName}</span>
                  <button onClick={() => handleRemoveSiguiente(id)}>
                    <X size={14} />
                  </button>
                </div>
              );
            })}
          </div>
          <div className="siguiente-add">
            <select
              value={newSiguiente}
              onChange={(e) => setNewSiguiente(e.target.value)}
            >
              <option value="">Seleccionar paso...</option>
              {availableSteps.map(s => (
                <option key={s.id} value={s.id}>{s.nombre} ({s.id})</option>
              ))}
            </select>
            <button 
              className="btn-add-siguiente"
              onClick={handleAddSiguiente}
              disabled={!newSiguiente}
            >
              <Plus size={16} />
            </button>
          </div>
        </div>

        {step.tipo === 'decision' && (
          <div className="form-group conditions-group">
            <label className="conditions-label">
              <GitBranch size={16} />
              Condiciones
            </label>
            <p className="conditions-hint">
              Define las condiciones que evaluará el motor para decidir qué paso seguir.
            </p>

            {/* Lista de condiciones existentes */}
            {step.configuracion?.condiciones && step.configuracion.condiciones.length > 0 && (
              <div className="conditions-list">
                {step.configuracion.condiciones.map((cond: any, index: number) => (
                  <div key={index} className="condition-item glass-effect">
                    <div className="condition-row">
                      <div className="condition-field">
                        <label>Etiqueta</label>
                        <input
                          type="text"
                          value={cond.label || ''}
                          onChange={(e) =>
                            handleUpdateCondition(index, 'label', e.target.value)
                          }
                          placeholder="Ej: Aprobado"
                        />
                      </div>
                      <div className="condition-field">
                        <label>Expresión</label>
                        <input
                          type="text"
                          value={cond.expresion || ''}
                          onChange={(e) =>
                            handleUpdateCondition(index, 'expresion', e.target.value)
                          }
                          placeholder='Ej: {estado} == "Aprobado"'
                        />
                      </div>
                      <div className="condition-field">
                        <label>Siguiente</label>
                        <select
                          value={cond.siguiente || ''}
                          onChange={(e) =>
                            handleUpdateCondition(index, 'siguiente', e.target.value)
                          }
                        >
                          <option value="">Seleccionar paso...</option>
                          {allSteps
                            .filter(s => s.id !== step.id)
                            .map(s => (
                              <option key={s.id} value={s.id}>
                                {s.nombre || s.id}
                              </option>
                            ))}
                        </select>
                      </div>
                      <button
                        className="btn-remove-condition"
                        onClick={() => handleRemoveCondition(index)}
                        title="Eliminar condición"
                      >
                        <Trash2 size={16} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {/* Formulario para agregar nueva condición */}
            <div className="add-condition-form">
              <div className="condition-row">
                <div className="condition-field">
                  <input
                    type="text"
                    placeholder="Etiqueta (ej: Aprobado)"
                    value={newCondition.label}
                    onChange={(e) =>
                      setNewCondition({ ...newCondition, label: e.target.value })
                    }
                  />
                </div>
                <div className="condition-field">
                  <input
                    type="text"
                    placeholder='Expresión (ej: {estado} == "Aprobado")'
                    value={newCondition.expresion}
                    onChange={(e) =>
                      setNewCondition({ ...newCondition, expresion: e.target.value })
                    }
                  />
                </div>
                <div className="condition-field">
                  <select
                    value={newCondition.siguiente}
                    onChange={(e) =>
                      setNewCondition({ ...newCondition, siguiente: e.target.value })
                    }
                  >
                    <option value="">Siguiente...</option>
                    {allSteps
                      .filter(s => s.id !== step.id)
                      .map(s => (
                        <option key={s.id} value={s.id}>
                          {s.nombre || s.id}
                        </option>
                      ))}
                  </select>
                </div>
                <button
                  className="btn-add-condition"
                  onClick={handleAddCondition}
                  disabled={!newCondition.label || !newCondition.expresion || !newCondition.siguiente}
                >
                  <Plus size={16} />
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
