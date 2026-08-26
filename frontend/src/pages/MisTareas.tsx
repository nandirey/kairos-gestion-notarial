import React, { useState, useEffect, useMemo } from 'react';
import { useAuth } from '../hooks/useAuth';
import { tareasApi } from '../api/tareas';
import type { Tarea } from '../api/tareas';
import { 
  Clock, 
  CheckCircle, 
  AlertCircle, 
  Play,
  Search
} from 'lucide-react';
import { TareaCard } from '../components/tareas/TareaCard';
import { TareaStats } from '../components/tareas/TareaStats';
import './MisTareas.css';

type FilterType = 'todas' | 'pendientes' | 'en_progreso' | 'completadas' | 'vencidas';
type PriorityFilter = 'todas' | 'Urgente' | 'Alta' | 'Media' | 'Baja';

export const MisTareas: React.FC = () => {
  useAuth(); // keep hook if needed for route protection, or just remove if not needed
  const [tareas, setTareas] = useState<Tarea[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterType>('todas');
  const [priorityFilter, setPriorityFilter] = useState<PriorityFilter>('todas');
  const [searchTerm, setSearchTerm] = useState('');
  const [stats, setStats] = useState<any>(null);

  useEffect(() => {
    cargarTareas();
    cargarEstadisticas();
  }, []);

  const cargarTareas = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await tareasApi.listarMisTareas();
      // Assuming data is an array directly, or inside data.items if paginated.
      setTareas(data.items || data || []);
    } catch (err) {
      setError('Error al cargar tus tareas');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const cargarEstadisticas = async () => {
    try {
      const data = await tareasApi.obtenerEstadisticas();
      setStats(data);
    } catch (err) {
      console.error('Error al cargar estadísticas:', err);
    }
  };

  const handleAction = async (tareaId: string, accion: string) => {
    try {
      if (accion === 'completar') {
        await tareasApi.completar(tareaId);
      } else if (accion === 'iniciar') {
        await tareasApi.actualizarEstado(tareaId, 'En_Progreso');
      } else if (accion === 'pausar') {
        await tareasApi.actualizarEstado(tareaId, 'Pendiente');
      }
      await cargarTareas();
      await cargarEstadisticas();
    } catch (err) {
      console.error('Error al ejecutar acción:', err);
    }
  };

  const tareasFiltradas = useMemo(() => {
    let result = tareas;

    // Filtro por estado
    if (filter !== 'todas') {
      const estadoMap: Record<string, string> = {
        'pendientes': 'Pendiente',
        'en_progreso': 'En_Progreso',
        'completadas': 'Completada',
        'vencidas': 'Vencida' // Note: API side filtering for vencidas might be needed if they are mixed
      };
      if (filter === 'vencidas') {
        result = result.filter(t => t.fecha_limite && new Date(t.fecha_limite) < new Date() && t.estado_tarea !== 'Completada');
      } else {
        result = result.filter(t => t.estado_tarea === estadoMap[filter]);
      }
    }

    // Filtro por prioridad
    if (priorityFilter !== 'todas') {
      result = result.filter(t => t.prioridad === priorityFilter);
    }

    // Búsqueda por texto
    if (searchTerm) {
      const term = searchTerm.toLowerCase();
      result = result.filter(t => 
        t.titulo.toLowerCase().includes(term) ||
        t.descripcion?.toLowerCase().includes(term) ||
        t.expediente?.titulo?.toLowerCase().includes(term)
      );
    }

    return result;
  }, [tareas, filter, priorityFilter, searchTerm]);

  if (loading) {
    return (
      <div className="mis-tareas-loading">
        <div className="spinner"></div>
        <span>Cargando tus tareas...</span>
      </div>
    );
  }

  return (
    <div className="mis-tareas-page">
      {error && <div className="error-message">{error}</div>}
      {/* Header */}
      <div className="page-header">
        <div>
          <h1>📋 Mis Tareas</h1>
          <p className="subtitle">
            Gestiona tu carga de trabajo diaria
          </p>
        </div>
        <div className="header-actions">
          <button className="btn-refresh" onClick={() => {
            cargarTareas();
            cargarEstadisticas();
          }}>
            <Clock size={18} />
            Actualizar
          </button>
        </div>
      </div>

      {/* Estadísticas */}
      {stats && <TareaStats stats={stats} />}

      {/* Filtros */}
      <div className="filters-section">
        <div className="filter-tabs">
          <button
            className={`tab ${filter === 'todas' ? 'active' : ''}`}
            onClick={() => setFilter('todas')}
          >
            Todas ({stats?.total || 0})
          </button>
          <button
            className={`tab ${filter === 'pendientes' ? 'active' : ''}`}
            onClick={() => setFilter('pendientes')}
          >
            <Clock size={14} />
            Pendientes ({stats?.pendientes || 0})
          </button>
          <button
            className={`tab ${filter === 'en_progreso' ? 'active' : ''}`}
            onClick={() => setFilter('en_progreso')}
          >
            <Play size={14} />
            En Progreso ({stats?.en_progreso || 0})
          </button>
          <button
            className={`tab ${filter === 'vencidas' ? 'active' : ''}`}
            onClick={() => setFilter('vencidas')}
          >
            <AlertCircle size={14} />
            Vencidas ({stats?.vencidas || 0})
          </button>
          <button
            className={`tab ${filter === 'completadas' ? 'active' : ''}`}
            onClick={() => setFilter('completadas')}
          >
            <CheckCircle size={14} />
            Completadas ({stats?.completadas || 0})
          </button>
        </div>

        <div className="filter-actions">
          <div className="search-box">
            <Search size={16} />
            <input
              type="text"
              placeholder="Buscar por título o expediente..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>

          <select 
            className="priority-filter"
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value as PriorityFilter)}
          >
            <option value="todas">Todas las prioridades</option>
            <option value="Urgente">⚠️ Urgente</option>
            <option value="Alta">🔴 Alta</option>
            <option value="Media">🟡 Media</option>
            <option value="Baja">🟢 Baja</option>
          </select>
        </div>
      </div>

      {/* Lista de Tareas */}
      <div className="tareas-grid">
        {tareasFiltradas.length === 0 ? (
          <div className="empty-state">
            {filter === 'vencidas' ? (
              <>
                <CheckCircle size={48} />
                <p>🎉 ¡No tienes tareas vencidas!</p>
                <span>Mantén el buen trabajo</span>
              </>
            ) : (
              <>
                <Clock size={48} />
                <p>No hay tareas que coincidan con los filtros</p>
                <span>Prueba ajustando los filtros o busca otra cosa</span>
              </>
            )}
          </div>
        ) : (
          tareasFiltradas.map((tarea) => (
            <TareaCard
              key={tarea.id_tarea}
              tarea={tarea}
              onAction={handleAction}
            />
          ))
        )}
      </div>
    </div>
  );
};
