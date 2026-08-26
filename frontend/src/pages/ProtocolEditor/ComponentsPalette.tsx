import React from 'react';
import { 
  CheckSquare, 
  FileText, 
  GitBranch, 
  Settings, 
  Bell, 
  Zap,
  ListTodo
} from 'lucide-react';
import type { StepType } from '../../types/workflow';

interface Props {
  onAddStep: (type: StepType) => void;
}

const componentes = [
  { type: 'paso' as StepType, nombre: 'Paso / Tarea', icon: ListTodo, color: '#3b82f6' },
  { type: 'formulario' as StepType, nombre: 'Formulario', icon: CheckSquare, color: '#8b5cf6' },
  { type: 'documento' as StepType, nombre: 'Documento', icon: FileText, color: '#10b981' },
  { type: 'decision' as StepType, nombre: 'Decisión', icon: GitBranch, color: '#f59e0b' },
  { type: 'regla' as StepType, nombre: 'Regla', icon: Settings, color: '#64748b' },
  { type: 'automatizacion' as StepType, nombre: 'Automatización', icon: Zap, color: '#ec4899' },
  { type: 'notificacion' as StepType, nombre: 'Notificación', icon: Bell, color: '#14b8a6' },
];

export const ComponentsPalette: React.FC<Props> = ({ onAddStep }) => {
  return (
    <div className="components-palette glass-panel">
      <h3>Componentes</h3>
      <div className="components-list">
        {componentes.map(comp => (
          <div 
            key={comp.type} 
            className="component-item"
            onClick={() => onAddStep(comp.type)}
            style={{ borderLeftColor: comp.color }}
          >
            <comp.icon size={18} style={{ color: comp.color }} />
            <span>{comp.nombre}</span>
          </div>
        ))}
      </div>
    </div>
  );
};
