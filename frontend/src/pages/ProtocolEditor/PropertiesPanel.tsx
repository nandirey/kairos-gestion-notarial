import React from 'react';
import { Settings, Plus, Trash2 } from 'lucide-react';
import type { WorkflowStep, WorkflowBranch } from '../../types/workflow';

interface Props {
  step: WorkflowStep | null;
  onUpdate: (updates: Partial<WorkflowStep>) => void;
}

export const PropertiesPanel: React.FC<Props> = ({ step, onUpdate }) => {
  if (!step) {
    return (
      <div className="properties-empty">
        <Settings size={48} className="text-muted" />
        <p>Selecciona un paso para editar sus propiedades</p>
      </div>
    );
  }

  const handleBranchAdd = () => {
    const newBranch: WorkflowBranch = {
      id: `branch_${Date.now()}`,
      nombre: 'Nueva Rama',
      condition: 'true',
      next_step_id: ''
    };
    onUpdate({
      branches: [...(step.branches || []), newBranch]
    });
  };

  const handleBranchUpdate = (index: number, field: keyof WorkflowBranch, value: string) => {
    if (!step.branches) return;
    const newBranches = [...step.branches];
    newBranches[index] = { ...newBranches[index], [field]: value };
    onUpdate({ branches: newBranches });
  };

  const handleBranchDelete = (index: number) => {
    if (!step.branches) return;
    const newBranches = step.branches.filter((_, i) => i !== index);
    onUpdate({ branches: newBranches });
  };

  return (
    <div className="properties-form">
      <h3>Propiedades del {step.type}</h3>
      
      <div className="form-group">
        <label>ID Interno 🔒</label>
        <input 
          type="text" 
          value={step.id} 
          disabled 
          title="El ID no puede modificarse tras su creación para evitar referencias rotas."
        />
        <small>El ID no puede modificarse tras su creación.</small>
      </div>

      <div className="form-group">
        <label>Nombre del paso</label>
        <input 
          type="text" 
          value={step.nombre} 
          onChange={(e) => onUpdate({ nombre: e.target.value })}
        />
      </div>

      <div className="form-group">
        <label>Descripción</label>
        <textarea 
          value={step.descripcion || ''} 
          onChange={(e) => onUpdate({ descripcion: e.target.value })}
          rows={3}
        />
      </div>

      <div className="form-row">
        <div className="form-group checkbox-group">
          <label>
            <input 
              type="checkbox" 
              checked={step.requerido ?? true} 
              onChange={(e) => onUpdate({ requerido: e.target.checked })}
            />
            Paso Requerido
          </label>
        </div>
      </div>

      <div className="form-group">
        <label>Siguiente Paso (ID)</label>
        <input 
          type="text" 
          value={step.next_step_id || ''} 
          onChange={(e) => onUpdate({ next_step_id: e.target.value })}
          placeholder="Ej: documentacion_2"
        />
        <small>Dejar vacío si es el último paso o si el flujo es estrictamente lineal al siguiente.</small>
      </div>

      {step.type === 'decision' && (
        <div className="properties-section">
          <div className="section-header">
            <h4>Ramas de Decisión</h4>
            <button className="btn-icon" onClick={handleBranchAdd}>
              <Plus size={16} />
            </button>
          </div>
          
          {(step.branches || []).map((branch, idx) => (
            <div key={branch.id} className="branch-editor-card">
              <div className="form-group">
                <label>Nombre de rama</label>
                <input 
                  type="text" 
                  value={branch.nombre} 
                  onChange={(e) => handleBranchUpdate(idx, 'nombre', e.target.value)}
                />
              </div>
              <div className="form-group">
                <label>Condición Lógica</label>
                <input 
                  type="text" 
                  value={branch.condition} 
                  onChange={(e) => handleBranchUpdate(idx, 'condition', e.target.value)}
                  placeholder="ej: documentacion_completa == true"
                />
              </div>
              <div className="form-group">
                <label>Ir al paso (ID)</label>
                <div className="input-with-action">
                  <input 
                    type="text" 
                    value={branch.next_step_id} 
                    onChange={(e) => handleBranchUpdate(idx, 'next_step_id', e.target.value)}
                  />
                  <button className="btn-icon delete-btn" onClick={() => handleBranchDelete(idx)}>
                    <Trash2 size={16} />
                  </button>
                </div>
              </div>
            </div>
          ))}
          
          {(!step.branches || step.branches.length === 0) && (
            <div className="empty-message">No hay ramas configuradas. El workflow fallará la validación.</div>
          )}
        </div>
      )}

      {/* Aquí podemos agregar más editores específicos de config para formularios, documentos, etc. */}
      {step.type === 'formulario' && (
        <div className="properties-section">
          <h4>Configuración de Formulario</h4>
          <p className="text-muted small">MVP: El editor visual de campos de formulario se implementará en la siguiente fase.</p>
        </div>
      )}
    </div>
  );
};
