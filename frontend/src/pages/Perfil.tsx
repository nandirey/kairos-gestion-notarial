import React, { useState, useEffect } from 'react';
import { useAuth } from '../hooks/useAuth';
import { usuariosApi, type PreferenciasNotificacion } from '../api/usuarios';
import { Save, Mail, Bell, Shield, Loader2 } from 'lucide-react';
import './Perfil.css';

export const Perfil: React.FC = () => {
  const { user } = useAuth();
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [preferencias, setPreferencias] = useState<PreferenciasNotificacion>({
    email: true,
    push: true
  });

  useEffect(() => {
    cargarPreferencias();
  }, []);

  const cargarPreferencias = async () => {
    setLoading(true);
    try {
      const data = await usuariosApi.obtenerPreferencias();
      setPreferencias(data.preferencias);
    } catch (err) {
      console.error('Error al cargar preferencias:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleGuardar = async () => {
    setSaving(true);
    setError(null);
    setSuccess(null);

    try {
      await usuariosApi.actualizarPreferencias(preferencias);
      setSuccess('✅ Preferencias actualizadas exitosamente');
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      setError('Error al guardar las preferencias');
      console.error(err);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="perfil-loading">
        <Loader2 size={40} className="animate-spin" />
        <p>Cargando perfil...</p>
      </div>
    );
  }

  return (
    <div className="perfil-page">
      <div className="page-header">
        <h1>👤 Mi Perfil</h1>
        <p className="subtitle">Configura tu cuenta y preferencias</p>
      </div>

      <div className="perfil-grid">
        {/* Datos del usuario */}
        <div className="perfil-card glass-effect">
          <h3>📋 Información Personal</h3>
          <div className="info-row">
            <span className="label">Nombre</span>
            <span className="value">{user?.nombre}</span>
          </div>
          <div className="info-row">
            <span className="label">Email</span>
            <span className="value">{user?.email}</span>
          </div>
          <div className="info-row">
            <span className="label">Rol</span>
            <span className="value role-badge">{user?.rol}</span>
          </div>
        </div>

        {/* Preferencias de Notificación */}
        <div className="perfil-card glass-effect">
          <h3>🔔 Preferencias de Notificación</h3>
          <p className="preferencias-hint">
            Configura cómo y cuándo quieres recibir notificaciones.
          </p>

          <div className="preferencias-list">
            <div className="preferencia-item">
              <div className="preferencia-info">
                <Mail size={20} className="preferencia-icon" />
                <div>
                  <span className="preferencia-label">Notificaciones por Email</span>
                  <span className="preferencia-desc">
                    Recibir notificaciones en tu correo electrónico
                  </span>
                </div>
              </div>
              <label className="toggle-switch">
                <input
                  type="checkbox"
                  checked={preferencias.email}
                  onChange={(e) => setPreferencias({ ...preferencias, email: e.target.checked })}
                />
                <span className="toggle-slider"></span>
              </label>
            </div>

            <div className="preferencia-item">
              <div className="preferencia-info">
                <Bell size={20} className="preferencia-icon" />
                <div>
                  <span className="preferencia-label">Notificaciones en Sistema</span>
                  <span className="preferencia-desc">
                    Recibir notificaciones en la campana del sistema
                  </span>
                </div>
              </div>
              <label className="toggle-switch">
                <input
                  type="checkbox"
                  checked={preferencias.push}
                  onChange={(e) => setPreferencias({ ...preferencias, push: e.target.checked })}
                />
                <span className="toggle-slider"></span>
              </label>
            </div>
          </div>

          {error && (
            <div className="error-message">
              <span>{error}</span>
            </div>
          )}

          {success && (
            <div className="success-message">
              <span>{success}</span>
            </div>
          )}

          <button
            className="btn-guardar-preferencias"
            onClick={handleGuardar}
            disabled={saving}
          >
            {saving ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                Guardando...
              </>
            ) : (
              <>
                <Save size={18} />
                Guardar Preferencias
              </>
            )}
          </button>
        </div>
      </div>

      <div className="perfil-footer">
        <div className="info-note glass-effect">
          <Shield size={18} />
          <div>
            <p><strong>🔒 Seguridad</strong></p>
            <p>Tus preferencias se guardan de forma segura y solo tú puedes modificarlas.</p>
          </div>
        </div>
      </div>
    </div>
  );
};
