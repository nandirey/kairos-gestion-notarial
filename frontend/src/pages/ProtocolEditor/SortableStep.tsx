import React from 'react';
import { useSortable } from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import { GripVertical, Trash2, GitBranch } from 'lucide-react';
import type { WorkflowStep } from '../../types/workflow';

interface Props {
  step: WorkflowStep;
  index: number;
  isSelected: boolean;
  onSelect: () => void;
  onDelete: () => void;
}

export const SortableStep: React.FC<Props> = ({ step, index, isSelected, onSelect, onDelete }) => {
  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({ id: step.id });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  const getStepColor = (type: string) => {
    switch(type) {
      case 'paso': return '#3b82f6';
      case 'formulario': return '#8b5cf6';
      case 'documento': return '#10b981';
      case 'decision': return '#f59e0b';
      case 'regla': return '#64748b';
      case 'automatizacion': return '#ec4899';
      case 'notificacion': return '#14b8a6';
      default: return '#ccc';
    }
  };

  return (
    <div 
      ref={setNodeRef} 
      style={style} 
      className={`sortable-step ${isSelected ? 'selected' : ''} ${isDragging ? 'dragging' : ''}`}
      onClick={onSelect}
    >
      <div className="step-header">
        <div className="step-drag-handle" {...attributes} {...listeners}>
          <GripVertical size={16} />
        </div>
        
        <div className="step-number">{String(index + 1).padStart(2, '0')}</div>
        
        <div className="step-icon" style={{ backgroundColor: getStepColor(step.type) }}>
          {step.type.charAt(0).toUpperCase()}
        </div>
        
        <div className="step-content">
          <div className="step-title">{step.nombre}</div>
          <div className="step-meta">
            ID: {step.id} • Tipo: {step.type}
            {step.requerido && ' • Requerido'}
          </div>
        </div>
        
        <button 
          className="btn-icon delete-btn" 
          onClick={(e) => { e.stopPropagation(); onDelete(); }}
        >
          <Trash2 size={16} />
        </button>
      </div>

      {/* Visualización indentada para ramas de decisión (sólo visual) */}
      {step.type === 'decision' && step.branches && step.branches.length > 0 && (
        <div className="step-branches">
          {step.branches.map(branch => (
            <div key={branch.id} className="branch-item">
              <GitBranch size={14} className="branch-icon" />
              <div className="branch-content">
                <strong>{branch.nombre}</strong> (Si: {branch.condition}) 
                <span className="branch-target"> 
                  → Salta a: {branch.next_step_id || '(Sin configurar)'}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
