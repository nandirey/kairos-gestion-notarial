import React from 'react';
import { useSortable } from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import { 
  GripVertical, 
  Trash2, 
  User, 
  Bot, 
  GitBranch, 
  FormInput,
  ArrowRight,
  AlertCircle
} from 'lucide-react';
import type { WorkflowStep } from '../../api/workflowDefinitions';
import './StepList.css';

interface StepListProps {
  steps: WorkflowStep[];
  selectedStepId: string | null;
  onSelectStep: (id: string) => void;
  onDeleteStep: (id: string) => void;
  onCloneStep: (id: string) => void;
}

const StepItem: React.FC<{
  step: WorkflowStep;
  allSteps: WorkflowStep[];
  index: number;
  totalSteps: number;
  isSelected: boolean;
  onSelect: () => void;
  onDelete: () => void;
  onClone: () => void;
}> = ({ step, allSteps, index, totalSteps, isSelected, onSelect, onDelete, onClone }) => {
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
    opacity: isDragging ? 0.5 : 1,
  };

  // 🔥 Iconos por tipo
  const getTypeIcon = (tipo: string) => {
    const icons: Record<string, any> = {
      human: User,
      auto: Bot,
      decision: GitBranch,
      form: FormInput
    };
    return icons[tipo] || User;
  };

  const getTypeColor = (tipo: string) => {
    const colors: Record<string, string> = {
      human: '#3b82f6',     // Azul
      auto: '#10b981',       // Verde
      decision: '#f59e0b',   // Amarillo
      form: '#8b5cf6'        // Púrpura
    };
    return colors[tipo] || '#6b7280';
  };

  const getTypeLabel = (tipo: string) => {
    const labels: Record<string, string> = {
      human: 'Humano',
      auto: 'Auto',
      decision: 'Decisión',
      form: 'Formulario'
    };
    return labels[tipo] || tipo;
  };

  const Icon = getTypeIcon(step.tipo);
  const color = getTypeColor(step.tipo);

  // Validar si el paso tiene problemas
  const hasConditions = step.tipo === 'decision' && step.configuracion?.condiciones && step.configuracion.condiciones.length > 0;
  const hasIssues = !step.nombre.trim() || ((!step.siguiente || step.siguiente.length === 0) && !hasConditions);
  const isOrphan = (!step.siguiente || step.siguiente.length === 0) && !hasConditions && index < totalSteps - 1;

  return (
    <div
      ref={setNodeRef}
      style={style}
      className={`step-item ${isSelected ? 'selected' : ''} ${isDragging ? 'dragging' : ''}`}
      onClick={onSelect}
    >
      {/* Drag Handle */}
      <div className="step-drag" {...attributes} {...listeners}>
        <GripVertical size={16} className="drag-icon" />
      </div>

      {/* Número de paso */}
      <div className="step-number">{index + 1}</div>

      {/* Contenido principal */}
      <div className="step-content">
        <div className="step-header">
          <div className="step-title">
            <div className="step-icon" style={{ color }}>
              <Icon size={18} strokeWidth={2} />
            </div>
            <span className="step-name">{step.nombre || 'Sin nombre'}</span>
            {hasIssues && (
              <AlertCircle size={14} className="step-warning" />
            )}
            {isOrphan && (
              <span className="step-warning" title="Este paso no tiene siguiente definido y no es el último" style={{ fontSize: '11px', display: 'flex', alignItems: 'center', gap: '4px' }}>
                ⚠️ Huérfano
              </span>
            )}
          </div>
          <div className="step-type" style={{ background: `${color}15`, color }}>
            {getTypeLabel(step.tipo)}
          </div>
        </div>

        {/* Descripción */}
        {step.descripcion && (
          <div className="step-description">{step.descripcion}</div>
        )}

        {/* Siguiente(s) */}
        {step.siguiente && step.siguiente.length > 0 && (
          <div className="step-next">
            <ArrowRight size={12} className="next-icon" />
            <span className="next-label">
              {step.siguiente.map(id => allSteps.find(s => s.id === id)?.nombre || id).join(', ')}
            </span>
          </div>
        )}

        {/* Configuración extra para Decision */}
        {step.tipo === 'decision' && step.configuracion?.condiciones && (
          <div className="step-conditions">
            {step.configuracion.condiciones.map((cond: any, idx: number) => (
              <span key={idx} className="condition-tag">
                {cond.label || `Rama ${idx + 1}`} → {cond.siguiente}
              </span>
            ))}
          </div>
        )}

        {/* Configuración extra para Form */}
        {step.tipo === 'form' && step.configuracion?.fields && (
          <div className="step-fields">
            <span className="fields-label">
              📝 {step.configuracion.fields.length} campos
            </span>
          </div>
        )}
      </div>

      {/* Acciones */}
      <div className="step-actions" style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
        <button 
          className="btn-clone-step"
          onClick={(e) => {
            e.stopPropagation();
            onClone();
          }}
          title="Clonar paso"
        >
          📋
        </button>
        <button 
          className="btn-delete-step"
          onClick={(e) => {
            e.stopPropagation();
            onDelete();
          }}
          title="Eliminar paso"
        >
          <Trash2 size={14} />
        </button>
      </div>
    </div>
  );
};

export const StepList: React.FC<StepListProps> = ({
  steps,
  selectedStepId,
  onSelectStep,
  onDeleteStep,
  onCloneStep
}) => {
  // 🔥 Agrupar pasos por tipo para estadísticas
  const stats = {
    total: steps.length,
    human: steps.filter(s => s.tipo === 'human').length,
    auto: steps.filter(s => s.tipo === 'auto').length,
    decision: steps.filter(s => s.tipo === 'decision').length,
    form: steps.filter(s => s.tipo === 'form').length,
  };

  // 🔥 Verificar problemas en el workflow
  const hasIssues = steps.some(s => {
    const hasConds = s.tipo === 'decision' && s.configuracion?.condiciones && s.configuracion.condiciones.length > 0;
    return !s.nombre.trim() || ((!s.siguiente || s.siguiente.length === 0) && !hasConds);
  });

  return (
    <div className="step-list-container">
      {/* Header con estadísticas */}
      <div className="list-header">
        <div className="list-title">
          <span>📋 Pasos</span>
          <span className="step-count">{steps.length}</span>
        </div>
        <div className="list-stats">
          <span className="stat-human">👤 {stats.human}</span>
          <span className="stat-auto">🤖 {stats.auto}</span>
          <span className="stat-decision">🔀 {stats.decision}</span>
          <span className="stat-form">📝 {stats.form}</span>
        </div>
        {hasIssues && (
          <span className="warning-badge">⚠️ Problemas detectados</span>
        )}
      </div>

      {/* Lista */}
      <div className="step-list">
        {steps.length === 0 ? (
          <div className="empty-state">
            <p>📐 No hay pasos</p>
            <span>Añade tu primer paso usando los botones de abajo</span>
          </div>
        ) : (
          steps.map((step, index) => (
            <StepItem
              key={step.id}
              step={step}
              allSteps={steps}
              index={index}
              totalSteps={steps.length}
              isSelected={selectedStepId === step.id}
              onSelect={() => onSelectStep(step.id)}
              onDelete={() => onDeleteStep(step.id)}
              onClone={() => onCloneStep(step.id)}
            />
          ))
        )}
      </div>
    </div>
  );
};
