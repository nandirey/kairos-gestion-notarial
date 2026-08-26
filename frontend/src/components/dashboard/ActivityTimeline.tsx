import React from 'react';
import './ActivityTimeline.css';

interface ActivityItem {
  id: string;
  tipo: string;
  descripcion: string;
  fecha: string;
  usuario: string;
  expediente: string;
}

interface ActivityTimelineProps {
  activities: ActivityItem[];
}

export const ActivityTimeline: React.FC<ActivityTimelineProps> = ({ activities }) => {
  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleString('es-ES', {
      day: '2-digit',
      month: 'short',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const getIconForType = (tipo: string) => {
    // Basic mapping, could be expanded
    if (tipo.toLowerCase().includes('creado')) return '📝';
    if (tipo.toLowerCase().includes('documento')) return '📄';
    if (tipo.toLowerCase().includes('tarea')) return '✓';
    if (tipo.toLowerCase().includes('estado')) return '🔄';
    return '🔹';
  };

  if (!activities || activities.length === 0) {
    return (
      <div className="activity-empty">
        <p>No hay actividad reciente para mostrar.</p>
      </div>
    );
  }

  return (
    <div className="activity-timeline">
      {activities.map((activity, index) => (
        <div key={activity.id} className="timeline-item">
          <div className="timeline-marker">
            <span className="timeline-icon">{getIconForType(activity.tipo)}</span>
            {index < activities.length - 1 && <div className="timeline-connector"></div>}
          </div>
          
          <div className="timeline-content">
            <div className="timeline-header">
              <span className="timeline-user">{activity.usuario}</span>
              <span className="timeline-date">{formatDate(activity.fecha)}</span>
            </div>
            <div className="timeline-body">
              <p className="timeline-desc">{activity.descripcion}</p>
              {activity.expediente && (
                <span className="timeline-badge">{activity.expediente}</span>
              )}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
};
