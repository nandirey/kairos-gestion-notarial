// frontend/src/components/usuarios/PrivilegiosModal.tsx
import React, { useState, useEffect } from 'react';
import { X } from 'lucide-react';
import type { Usuario } from '../../api/usuarios';
import './PrivilegiosModal.css';

interface PrivilegiosModalProps {
  isOpen: boolean;
  usuario: Usuario | null;
  onClose: () => void;
  onSave: (id: string, data: any) => Promise<void>;
}

const MODULOS = [
  { id: 'expedientes', label: '📋 Expedientes' },
  { id: 'clientes', label: '👥 Clientes' },
  { id: 'documentos', label: '📄 Documentos' },
  { id: 'tareas', label: '✅ Tareas' },
  { id: 'finanzas', label: '💰 Finanzas' },
  { id: 'servicios_terceros', label: '🤝 Servicios B2B' },
  { id: 'usuarios', label: '👤 Usuarios' },
  { id: 'configuracion', label: '⚙️ Configuración' },
  { id: 'workflows', label: '🔄 Workflows' },
  { id: 'reportes', label: '📊 Reportes' },
];

const TIPOS_PERMISO = ['read', 'write', 'delete', 'admin'];

export const PrivilegiosModal: React.FC<PrivilegiosModalProps> = ({
  isOpen,
  usuario,
  onClose,
  onSave
}) => {
  const [loading, setLoading] = useState(false);
  const [rol, setRol] = useState('');
  const [permisos, setPermisos] = useState<Record<string, string[]>>({});

  useEffect(() => {
    if (usuario) {
      setRol(usuario.rol);
      setPermisos(usuario.permisos || {});
    }
  }, [usuario]);

  const handleTogglePermiso = (modulo: string, tipo: string) => {
    setPermisos(prev => {
      const current = prev[modulo] || [];
      const updated = current.includes(tipo)
        ? current.filter(p => p !== tipo)
        : [...current, tipo];
      
      return { ...prev, [modulo]: updated };
    });
  };

  const handleSubmit = async () => {
    if (!usuario) return;
    setLoading(true);
    try {
      await onSave(usuario.id_usuario, { rol, permisos });
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen || !usuario) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content glass-effect" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>🔐 Gestión de Privilegios</h2>
          <button className="btn-close" onClick={onClose}>
            <X size={24} />
          </button>
        </div>

        <div className="modal-body">
          <div className="usuario-info-modal">
            <div className="info-avatar">
              {usuario.nombre?.charAt(0)}{usuario.apellido?.charAt(0)}
            </div>
            <div className="info-text">
              <span className="info-nombre">{usuario.nombre} {usuario.apellido}</span>
              <span className="info-email">{usuario.email}</span>
            </div>
          </div>

          <div className="form-group">
            <label>Rol Base</label>
            <select value={rol} onChange={(e) => setRol(e.target.value)}>
              <option value="ADMINISTRADOR">Administrador</option>
              <option value="GERENTE">Gerente</option>
              <option value="NOTARIO">Notario</option>
              <option value="ASISTENTE">Asistente</option>
              <option value="AUDITOR">Auditor</option>
              <option value="CLIENTE_EXTERNO">Cliente Externo</option>
            </select>
          </div>

          <div className="permisos-section">
            <h3>Permisos Granulares</h3>
            <p className="permisos-hint">
              Los permisos granulares sobrescriben los permisos base del rol.
              <br />
              <strong>read:</strong> Ver datos | <strong>write:</strong> Crear/Editar | <strong>delete:</strong> Eliminar | <strong>admin:</strong> Configuración
            </p>

            <div className="permisos-grid">
              {MODULOS.map((modulo) => (
                <div key={modulo.id} className="permiso-modulo">
                  <div className="modulo-header">
                    <span className="modulo-label">{modulo.label}</span>
                  </div>
                  <div className="modulo-permisos">
                    {TIPOS_PERMISO.map((tipo) => (
                      <label key={tipo} className="permiso-toggle">
                        <input
                          type="checkbox"
                          checked={permisos[modulo.id]?.includes(tipo) || false}
                          onChange={() => handleTogglePermiso(modulo.id, tipo)}
                        />
                        <span className="toggle-label">{tipo}</span>
                      </label>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="modal-actions">
          <button className="btn-cancel" onClick={onClose} disabled={loading}>
            Cancelar
          </button>
          <button 
            className="btn-submit" 
            onClick={handleSubmit}
            disabled={loading}
          >
            {loading ? 'Guardando...' : 'Guardar Cambios'}
          </button>
        </div>
      </div>
    </div>
  );
};
