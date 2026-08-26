// frontend/src/components/usuarios/UsuarioModal.tsx
import React, { useState, useEffect } from 'react';
import { X } from 'lucide-react';
import type { Usuario, UsuarioCreate } from '../../api/usuarios';

interface UsuarioModalProps {
  isOpen: boolean;
  usuario: Usuario | null;
  onClose: () => void;
  onSave: (data: UsuarioCreate) => Promise<void>;
}

export const UsuarioModal: React.FC<UsuarioModalProps> = ({
  isOpen,
  usuario,
  onClose,
  onSave
}) => {
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    nombre: '',
    apellido: '',
    email: '',
    password: '',
    rol: 'EMPLEADO',
    cargo: '',
    especialidad: '',
    telefono: ''
  });

  useEffect(() => {
    if (usuario) {
      setFormData({
        nombre: usuario.nombre || '',
        apellido: usuario.apellido || '',
        email: usuario.email || '',
        password: '',
        rol: usuario.rol || 'EMPLEADO',
        cargo: usuario.cargo || '',
        especialidad: usuario.especialidad || '',
        telefono: usuario.telefono || ''
      });
    } else {
      setFormData({
        nombre: '',
        apellido: '',
        email: '',
        password: '',
        rol: 'EMPLEADO',
        cargo: '',
        especialidad: '',
        telefono: ''
      });
    }
  }, [usuario, isOpen]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await onSave(formData as UsuarioCreate);
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>{usuario ? 'Editar Usuario' : 'Nuevo Usuario'}</h2>
          <button className="btn-close" onClick={onClose}><X size={20} /></button>
        </div>

        <form onSubmit={handleSubmit} className="modal-body">
          <div className="form-row">
            <div className="form-group">
              <label>Nombre *</label>
              <input
                type="text"
                name="nombre"
                value={formData.nombre}
                onChange={handleChange}
                required
              />
            </div>
            <div className="form-group">
              <label>Apellido *</label>
              <input
                type="text"
                name="apellido"
                value={formData.apellido}
                onChange={handleChange}
                required
              />
            </div>
          </div>

          <div className="form-group">
            <label>Email *</label>
            <input
              type="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              required
            />
          </div>

          {!usuario && (
            <div className="form-group">
              <label>Contraseña Temporal *</label>
              <input
                type="password"
                name="password"
                value={formData.password}
                onChange={handleChange}
                required
              />
            </div>
          )}

          <div className="form-row">
            <div className="form-group">
              <label>Rol Inicial *</label>
              <select name="rol" value={formData.rol} onChange={handleChange} required>
                <option value="ADMINISTRADOR">Administrador</option>
                <option value="GERENTE">Gerente</option>
                <option value="NOTARIO">Notario</option>
                <option value="ASISTENTE">Asistente</option>
                <option value="AUDITOR">Auditor</option>
                <option value="CLIENTE_EXTERNO">Cliente Externo</option>
                <option value="EMPLEADO">Empleado (Básico)</option>
              </select>
            </div>
            <div className="form-group">
              <label>Teléfono</label>
              <input
                type="text"
                name="telefono"
                value={formData.telefono}
                onChange={handleChange}
              />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Cargo</label>
              <input
                type="text"
                name="cargo"
                value={formData.cargo}
                onChange={handleChange}
                placeholder="Ej: Escribano Adjunto"
              />
            </div>
            <div className="form-group">
              <label>Especialidad</label>
              <input
                type="text"
                name="especialidad"
                value={formData.especialidad}
                onChange={handleChange}
                placeholder="Ej: Comercial"
              />
            </div>
          </div>

          <div className="modal-actions mt-4">
            <button type="button" className="btn-cancel" onClick={onClose} disabled={loading}>
              Cancelar
            </button>
            <button type="submit" className="btn-submit" disabled={loading}>
              {loading ? 'Guardando...' : 'Guardar Usuario'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
