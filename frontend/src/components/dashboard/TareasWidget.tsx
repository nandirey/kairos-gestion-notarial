import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { tareasApi } from '../../api/tareas';
import type { Tarea } from '../../api/tareas';
import { Clock, AlertCircle, ChevronRight, CheckCircle } from 'lucide-react';
import './TareasWidget.css';

export const TareasWidget: React.FC = () => {
  const navigate = useNavigate();
  const [tareas, setTareas] = useState<Tarea[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    cargarTareasUrgentes();
  }, []);

  const cargarTareasUrgentes = async () => {
    try {
      const data = await tareasApi.listarMisTareas({
        estado: 'Pendiente',
        limit: 5
      });
      setTareas(data.items || data || []);
    } catch (err) {
      console.error('Error al cargar tareas:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <div className="tareas-widget-loading">Cargando tareas...</div>;
  }

  if (tareas.length === 0) {
    return (
      <div className="tareas-widget glass-effect empty">
        <div className="empty-content">
          <CheckCircle size={32} className="icon-success" />
          <p>🎉 ¡No tienes tareas pendientes!</p>
          <span>Disfruta tu día</span>
        </div>
      </div>
    );
  }

  return (
    <div className="tareas-widget glass-effect">
      <div className="widget-header">
        <h3>📋 Tareas Pendientes</h3>
        <button className="btn-ver-todas" onClick={() => navigate('/mis-tareas')}>
          Ver todas
          <ChevronRight size={16} />
        </button>
      </div>

      <div className="widget-tareas">
        {tareas.map((tarea) => (
          <div 
            key={tarea.id_tarea} 
            className="widget-tarea-item"
            onClick={() => navigate(`/expedientes/${tarea.id_expediente}`)}
          >
            <div className="tarea-info">
              <span className="tarea-titulo">{tarea.titulo}</span>
              <span className="tarea-expediente">
                {tarea.expediente?.titulo || tarea.expediente?.codigo || 'Sin expediente'}
              </span>
            </div>
            <div className="tarea-meta">
              {tarea.prioridad === 'Urgente' && (
                <AlertCircle size={16} className="icon-urgente" />
              )}
              {tarea.fecha_limite && (
                <span className="tarea-fecha">
                  <Clock size={12} />
                  {new Date(tarea.fecha_limite).toLocaleDateString('es-UY')}
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
