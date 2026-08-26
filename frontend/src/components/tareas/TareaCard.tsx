import React from 'react';
import { 
  Clock, 
  CheckCircle, 
  Play, 
  Pause,
  AlertCircle,
  FileText,
  User
} from 'lucide-react';
import type { Tarea } from '../../api/tareas';
import './TareaCard.css';

interface TareaCardProps {
  tarea: Tarea;
  onAction: (id: string, accion: string) => void;
}

const PRIORITY_COLORS: Record<string, string> = {
  'Urgente': '#ef4444',
  'Alta': '#f59e0b',
  'Media': '#3b82f6',
  'Baja': '#10b981'
};

const PRIORITY_LABELS: Record<string, string> = {
  'Urgente': '⚠️ Urgente',
  'Alta': '🔴 Alta',
  'Media': '🟡 Media',
  'Baja': '🟢 Baja'
};

export const TareaCard: React.FC<TareaCardProps> = ({ tarea, onAction }) => {
  const isVencida = tarea.fecha_limite && 
    new Date(tarea.fecha_limite) < new Date() && 
    tarea.estado_tarea !== 'Completada';

  return (
    <div className={`tarea-card glass-effect ${tarea.estado_tarea === 'Completada' ? 'completada' : ''}`}>
      <div className="tarea-header">
        <div className="tarea-title-section">
          <span className="tarea-titulo">{tarea.titulo}</span>
          <span 
            className="tarea-prioridad"
            style={{ background: PRIORITY_COLORS[tarea.prioridad] }}
          >
            {PRIORITY_LABELS[tarea.prioridad]}
          </span>
          {isVencida && (
            <span className="tarea-vencida-badge">
              <AlertCircle size={14} />
              Vencida
            </span>
          )}
        </div>
        <span className={`tarea-estado estado-${tarea.estado_tarea.toLowerCase()}`}>
          {tarea.estado_tarea}
        </span>
      </div>

      <div className="tarea-body">
        <p className="tarea-descripcion">{tarea.descripcion}</p>
        
        <div className="tarea-metadata">
          <div className="metadata-item">
            <FileText size={14} />
            <span>{tarea.expediente?.titulo || 'Sin expediente'}</span>
          </div>
          {tarea.fecha_limite && (
            <div className="metadata-item">
              <Clock size={14} />
              <span className={isVencida ? 'text-danger' : ''}>
                Vence: {new Date(tarea.fecha_limite).toLocaleDateString('es-UY')}
              </span>
            </div>
          )}
          {tarea.responsable && (
            <div className="metadata-item">
              <User size={14} />
              <span>{tarea.responsable.nombre}</span>
            </div>
          )}
        </div>
      </div>

      <div className="tarea-actions">
        {tarea.estado_tarea === 'Pendiente' && (
          <button 
            className="btn-action btn-iniciar"
            onClick={() => onAction(tarea.id_tarea, 'iniciar')}
          >
            <Play size={16} />
            Iniciar
          </button>
        )}
        {tarea.estado_tarea === 'En_Progreso' && (
          <>
            <button 
              className="btn-action btn-completar"
              onClick={() => onAction(tarea.id_tarea, 'completar')}
            >
              <CheckCircle size={16} />
              Completar
            </button>
            <button 
              className="btn-action btn-pausar"
              onClick={() => onAction(tarea.id_tarea, 'pausar')}
            >
              <Pause size={16} />
              Pausar
            </button>
          </>
        )}
        <button 
          className="btn-action btn-ver-expediente"
          onClick={() => window.location.href = `/expedientes/${tarea.id_expediente}`}
        >
          <FileText size={16} />
          Ver Expediente
        </button>
      </div>
    </div>
  );
};
