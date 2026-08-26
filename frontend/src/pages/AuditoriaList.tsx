// frontend/src/pages/AuditoriaList.tsx
import React, { useState, useEffect } from 'react';
import { auditoriaApi } from '../api/auditoria';
import type { AuditoriaLog } from '../api/auditoria';
import { useNavigate } from 'react-router-dom';
import { 
  Search, 
  Filter, 
  Eye, 
  RefreshCw,
  ChevronLeft,
  ChevronRight,
  AlertCircle,
  ArrowLeft
} from 'lucide-react';
import './AuditoriaList.css';

export const AuditoriaList: React.FC = () => {
  const [logs, setLogs] = useState<AuditoriaLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filtroModulo, setFiltroModulo] = useState<string>('');
  const [filtroUsuario, setFiltroUsuario] = useState<string>('');
  const [pagina, setPagina] = useState(1);
  const [total, setTotal] = useState(0);
  const [selectedLog, setSelectedLog] = useState<AuditoriaLog | null>(null);
  const navigate = useNavigate();
  const limit = 20;

  useEffect(() => {
    cargarLogs();
  }, [pagina, filtroModulo, filtroUsuario]);

  const cargarLogs = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await auditoriaApi.listar({
        modulo: filtroModulo || undefined,
        usuario_id: filtroUsuario || undefined,
        limit,
        offset: (pagina - 1) * limit
      });
      setLogs(data.items);
      setTotal(data.total);
    } catch (err) {
      setError('Error al cargar auditoría');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const getModuloColor = (modulo: string) => {
    const colors: Record<string, string> = {
      expedientes: '#3b82f6',
      aranceles: '#f59e0b',
      usuarios: '#8b5cf6',
      workflows: '#10b981',
      parametros: '#6b7280',
    };
    return colors[modulo] || '#6b7280';
  };

  const getAccionBadge = (accion: string) => {
    const badges: Record<string, { class: string, icon: string }> = {
      CREAR: { class: 'badge-crear', icon: '➕' },
      ACTUALIZAR: { class: 'badge-actualizar', icon: '✏️' },
      ELIMINAR: { class: 'badge-eliminar', icon: '🗑️' },
      CANCELAR: { class: 'badge-cancelar', icon: '🚫' },
    };
    return badges[accion] || { class: 'badge-default', icon: '📌' };
  };

  const totalPaginas = Math.ceil(total / limit);

  return (
    <div className="auditoria-page">
      <div className="page-header" style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
        <button 
          className="btn-secondary" 
          onClick={() => navigate('/configuracion')}
          title="Volver a Configuración"
          style={{ padding: '8px', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}
        >
          <ArrowLeft size={20} />
        </button>
        <div style={{ flex: 1 }}>
          <h1>📜 Auditoría del Sistema</h1>
          <p className="subtitle">Historial inmutable de acciones de usuarios</p>
        </div>
        <button className="btn-refresh" onClick={cargarLogs}>
          <RefreshCw size={18} />
          Actualizar
        </button>
      </div>

      {/* Filtros */}
      <div className="filters-section glass-effect">
        <div className="filter-group">
          <Search size={18} />
          <input
            type="text"
            placeholder="Buscar por módulo..."
            value={filtroModulo}
            onChange={(e) => setFiltroModulo(e.target.value)}
          />
        </div>
        <div className="filter-group">
          <Filter size={18} />
          <input
            type="text"
            placeholder="Buscar por usuario..."
            value={filtroUsuario}
            onChange={(e) => setFiltroUsuario(e.target.value)}
          />
        </div>
        <button className="btn-clear-filters" onClick={() => {
          setFiltroModulo('');
          setFiltroUsuario('');
          setPagina(1);
        }}>
          Limpiar filtros
        </button>
      </div>

      {error && (
        <div className="error-banner">
          <AlertCircle size={18} />
          <span>{error}</span>
          <button onClick={() => setError(null)}>✕</button>
        </div>
      )}

      {/* Tabla */}
      <div className="auditoria-table-container glass-effect">
        <div className="table-header">
          <span className="total-registros">{total} registros encontrados</span>
        </div>

        {loading ? (
          <div className="loading-state">
            <div className="spinner"></div>
            <span>Cargando logs...</span>
          </div>
        ) : logs.length === 0 ? (
          <div className="empty-state">
            <p>No hay registros de auditoría</p>
            <span>Las acciones del sistema aparecerán aquí</span>
          </div>
        ) : (
          <table className="auditoria-table">
            <thead>
              <tr>
                <th>Fecha</th>
                <th>Usuario</th>
                <th>Acción</th>
                <th>Módulo</th>
                <th>Detalles</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {logs.map((log) => {
                const badge = getAccionBadge(log.accion);
                return (
                  <tr key={log.id}>
                    <td className="fecha-cell">
                      {new Date(log.fecha).toLocaleString('es-UY')}
                    </td>
                    <td className="usuario-cell">{log.usuario_nombre || 'Sistema'}</td>
                    <td>
                      <span className={`accion-badge ${badge.class}`}>
                        {badge.icon} {log.accion}
                      </span>
                    </td>
                    <td>
                      <span 
                        className="modulo-badge"
                        style={{ 
                          background: `${getModuloColor(log.modulo)}20`,
                          color: getModuloColor(log.modulo)
                        }}
                      >
                        {log.modulo}
                      </span>
                    </td>
                    <td className="detalles-cell">
                      {log.detalles ? JSON.stringify(log.detalles).slice(0, 60) + '...' : '-'}
                    </td>
                    <td>
                      <button 
                        className="btn-ver-detalle"
                        onClick={() => setSelectedLog(log)}
                        title="Ver detalles"
                      >
                        <Eye size={16} />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}

        {/* Paginación */}
        {totalPaginas > 1 && (
          <div className="pagination">
            <button
              className="page-btn"
              disabled={pagina === 1}
              onClick={() => setPagina(pagina - 1)}
            >
              <ChevronLeft size={16} />
              Anterior
            </button>
            <span className="page-info">
              Página {pagina} de {totalPaginas}
            </span>
            <button
              className="page-btn"
              disabled={pagina === totalPaginas}
              onClick={() => setPagina(pagina + 1)}
            >
              Siguiente
              <ChevronRight size={16} />
            </button>
          </div>
        )}
      </div>

      {/* Modal de Detalle */}
      {selectedLog && (
        <div className="detalle-modal-overlay" onClick={() => setSelectedLog(null)}>
          <div className="detalle-modal glass-effect" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>📋 Detalle del Log</h3>
              <button className="btn-close" onClick={() => setSelectedLog(null)}>
                ✕
              </button>
            </div>
            <div className="modal-body">
              <div className="detalle-item">
                <span className="label">Fecha</span>
                <span className="value">{new Date(selectedLog.fecha).toLocaleString('es-UY')}</span>
              </div>
              <div className="detalle-item">
                <span className="label">Usuario</span>
                <span className="value">{selectedLog.usuario_nombre || 'Sistema'}</span>
              </div>
              <div className="detalle-item">
                <span className="label">Acción</span>
                <span className="value">{selectedLog.accion}</span>
              </div>
              <div className="detalle-item">
                <span className="label">Módulo</span>
                <span className="value">{selectedLog.modulo}</span>
              </div>
              <div className="detalle-item">
                <span className="label">Detalles</span>
                <pre className="detalle-json">
                  {JSON.stringify(selectedLog.detalles, null, 2)}
                </pre>
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn-cerrar" onClick={() => setSelectedLog(null)}>
                Cerrar
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
