import React from 'react';
import { CheckCircle, Circle, Clock, AlertCircle } from 'lucide-react';
import './TaskList.css';

// Usaremos esta interfaz mock mientras no conectemos el backend
export interface Tarea {
  id_tarea: string;
  titulo: string;
  descripcion: string;
  estado_tarea: 'Pendiente' | 'En_Progreso' | 'Completada' | 'Bloqueada';
  prioridad: 'Baja' | 'Media' | 'Alta' | 'Urgente';
  fecha_limite?: string;
}

interface TaskListProps {
  tareas: Tarea[];
  onCompletar: (id: string) => void;
}

export const TaskList: React.FC<TaskListProps> = ({ tareas, onCompletar }) => {
  const getPriorityIcon = (prioridad: string) => {
    switch (prioridad) {
      case 'Urgente': return <AlertCircle size={16} className="priority-urgent" />;
      case 'Alta': return <AlertCircle size={16} className="priority-high" />;
      case 'Media': return <Clock size={16} className="priority-medium" />;
      default: return <Clock size={16} className="priority-low" />;
    }
  };

  const getPriorityClass = (prioridad: string) => {
    return `priority-${prioridad.toLowerCase()}`;
  };

  return (
    <div className="task-list">
      {tareas.length === 0 ? (
        <div className="empty-tasks">
          <p>✨ No hay tareas pendientes</p>
          <span>Todas las tareas han sido completadas</span>
        </div>
      ) : (
        tareas.map((tarea) => (
          <div 
            key={tarea.id_tarea} 
            className={`task-item ${tarea.estado_tarea === 'Completada' ? 'completed' : ''}`}
            onClick={() => tarea.estado_tarea !== 'Completada' && onCompletar(tarea.id_tarea)}
          >
            <div className="task-check">
              {tarea.estado_tarea === 'Completada' ? (
                <CheckCircle size={20} className="check-completed" />
              ) : (
                <Circle size={20} className="check-pending" />
              )}
            </div>
            <div className="task-content">
              <span className="task-title">{tarea.titulo}</span>
              <span className="task-desc">{tarea.descripcion}</span>
            </div>
            <div className="task-meta">
              <span className={`task-priority ${getPriorityClass(tarea.prioridad)}`}>
                {getPriorityIcon(tarea.prioridad)}
                {tarea.prioridad}
              </span>
              {tarea.fecha_limite && (
                <span className="task-due">
                  Vence: {new Date(tarea.fecha_limite).toLocaleDateString()}
                </span>
              )}
            </div>
          </div>
        ))
      )}
    </div>
  );
};
