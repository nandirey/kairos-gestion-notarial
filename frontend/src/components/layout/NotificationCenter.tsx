import React, { useState, useEffect, useRef } from 'react';
import { Bell, Check, X, AlertCircle, Info, CheckCircle, AlertTriangle } from 'lucide-react';
import { notificacionesApi } from '../../api/notificaciones';
import type { Notificacion } from '../../api/notificaciones';
import { useNotifications } from '../../hooks/useNotifications';
import { getToken } from '../../utils/storage';
import './NotificationCenter.css';

export const NotificationCenter: React.FC = () => {
  const token = getToken();
  const [isOpen, setIsOpen] = useState(false);
  const [notificaciones, setNotificaciones] = useState<Notificacion[]>([]);
  const [noLeidas, setNoLeidas] = useState(0);
  const [loading, setLoading] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  // Hook de WebSocket
  const { lastNotification, isConnected } = useNotifications(token);

  // Cargar notificaciones iniciales
  useEffect(() => {
    if (token) {
      cargarNotificaciones();
      actualizarContador();
    }
  }, [token]);

  // Recibir notificaciones en tiempo real
  useEffect(() => {
    if (lastNotification) {
      setNotificaciones(prev => [lastNotification, ...prev]);
      setNoLeidas(prev => prev + 1);
      // Mostrar toast (aquí se puede integrar react-hot-toast si existe, por ahora log)
      console.log(`🔔 ${lastNotification.titulo}: ${lastNotification.mensaje}`);
    }
  }, [lastNotification]);

  const cargarNotificaciones = async () => {
    setLoading(true);
    try {
      const data = await notificacionesApi.listar({ limit: 20 });
      setNotificaciones(data.items);
    } catch (err) {
      console.error('Error al cargar notificaciones:', err);
    } finally {
      setLoading(false);
    }
  };

  const actualizarContador = async () => {
    try {
      const data = await notificacionesApi.contar();
      setNoLeidas(data.no_leidas);
    } catch (err) {
      console.error('Error al obtener contador:', err);
    }
  };

  const handleMarcarLeida = async (id: string) => {
    try {
      await notificacionesApi.marcarLeida(id);
      setNotificaciones(prev =>
        prev.map(n => n.id === id ? { ...n, leido: true } : n)
      );
      setNoLeidas(prev => Math.max(0, prev - 1));
    } catch (err) {
      console.error('Error al marcar como leída:', err);
    }
  };

  const handleMarcarTodasLeidas = async () => {
    try {
      await notificacionesApi.marcarTodasLeidas();
      setNotificaciones(prev =>
        prev.map(n => ({ ...n, leido: true }))
      );
      setNoLeidas(0);
    } catch (err) {
      console.error('Error al marcar todas como leídas:', err);
    }
  };

  const getIcono = (tipo: string) => {
    const icons = {
      INFO: Info,
      SUCCESS: CheckCircle,
      WARNING: AlertTriangle,
      ERROR: AlertCircle
    };
    const Icon = icons[tipo as keyof typeof icons] || Info;
    return <Icon size={16} />;
  };

  const getColor = (tipo: string) => {
    const colors = {
      INFO: 'var(--info)',
      SUCCESS: 'var(--success)',
      WARNING: 'var(--warning)',
      ERROR: 'var(--error)'
    };
    return colors[tipo as keyof typeof colors] || 'var(--text-secondary)';
  };

  // Cerrar dropdown al hacer clic fuera
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  return (
    <div className="notification-center" ref={dropdownRef}>
      <button
        className={`notification-bell ${isConnected ? 'connected' : 'disconnected'}`}
        onClick={() => setIsOpen(!isOpen)}
        title="Notificaciones"
      >
        <Bell size={20} />
        {noLeidas > 0 && (
          <span className="notification-badge">{noLeidas > 99 ? '99+' : noLeidas}</span>
        )}
      </button>

      {isOpen && (
        <div className="notification-dropdown glass-panel">
          <div className="dropdown-header">
            <span className="dropdown-title">🔔 Notificaciones</span>
            <div className="dropdown-actions">
              {noLeidas > 0 && (
                <button className="btn-marcar-todas" onClick={handleMarcarTodasLeidas}>
                  Marcar todas
                </button>
              )}
              <button className="btn-close" onClick={() => setIsOpen(false)}>
                <X size={16} />
              </button>
            </div>
          </div>

          <div className="dropdown-body">
            {loading ? (
              <div className="loading-notificaciones">
                <span className="spinner"></span>
                <span>Cargando...</span>
              </div>
            ) : notificaciones.length === 0 ? (
              <div className="empty-notificaciones">
                <Bell size={32} className="empty-icon" />
                <p>No hay notificaciones</p>
                <span>Las notificaciones aparecerán aquí</span>
              </div>
            ) : (
              <ul className="notificaciones-list">
                {notificaciones.map((notif) => (
                  <li
                    key={notif.id}
                    className={`notificacion-item ${notif.leido ? 'leido' : 'no-leido'}`}
                    onClick={() => !notif.leido && handleMarcarLeida(notif.id)}
                  >
                    <div className="notificacion-icon" style={{ color: getColor(notif.tipo) }}>
                      {getIcono(notif.tipo)}
                    </div>
                    <div className="notificacion-content">
                      <div className="notificacion-header">
                        <span className="notificacion-titulo">{notif.titulo}</span>
                        <span className="notificacion-fecha">
                          {new Date(notif.fecha_creacion).toLocaleTimeString('es-UY', {
                            hour: '2-digit',
                            minute: '2-digit'
                          })}
                        </span>
                      </div>
                      <p className="notificacion-mensaje">{notif.mensaje}</p>
                      {notif.accion_url && (
                        <a href={notif.accion_url} className="notificacion-accion" onClick={e => e.stopPropagation()}>
                          Ver más →
                        </a>
                      )}
                    </div>
                    {!notif.leido && (
                      <button
                        className="btn-marcar-leida"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleMarcarLeida(notif.id);
                        }}
                        title="Marcar como leída"
                      >
                        <Check size={14} />
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="dropdown-footer">
            <button className="btn-ver-todas">
              Ver todas las notificaciones
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
