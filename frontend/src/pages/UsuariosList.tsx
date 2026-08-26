// frontend/src/pages/UsuariosList.tsx
import React, { useState, useEffect } from 'react';
import { useAuth } from '../hooks/useAuth';
import { usuariosApi } from '../api/usuarios';
import type { Usuario, UsuarioCreate } from '../api/usuarios';
import { 
  Plus, 
  Search, 
  Edit, 
  Shield,
  CheckCircle,
  XCircle,
  Filter,
  ArrowLeft
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { UsuarioModal } from '../components/usuarios/UsuarioModal';
import { PrivilegiosModal } from '../components/usuarios/PrivilegiosModal';
import './UsuariosList.css';

const ROLES = ['ADMINISTRADOR', 'GERENTE', 'NOTARIO', 'ASISTENTE', 'AUDITOR', 'CLIENTE_EXTERNO'];

export const UsuariosList: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [usuarios, setUsuarios] = useState<Usuario[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filtroRol, setFiltroRol] = useState<string>('todos');
  const [modalOpen, setModalOpen] = useState(false);
  const [privilegiosOpen, setPrivilegiosOpen] = useState(false);
  const [selectedUsuario, setSelectedUsuario] = useState<Usuario | null>(null);

  const esAdmin = user?.rol === 'ADMINISTRADOR' || user?.rol === 'GERENTE';

  useEffect(() => {
    if (esAdmin) {
      cargarUsuarios();
    }
  }, [esAdmin, searchTerm, filtroRol]);

  const cargarUsuarios = async () => {
    setLoading(true);
    setError(null);
    try {
      const params: any = {};
      if (searchTerm) params.search = searchTerm;
      if (filtroRol !== 'todos') params.rol = filtroRol;
      
      const data = await usuariosApi.listar(params);
      setUsuarios(data);
    } catch (err) {
      setError('Error al cargar usuarios');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async (data: UsuarioCreate) => {
    try {
      await usuariosApi.crear(data);
      setModalOpen(false);
      await cargarUsuarios();
    } catch (err) {
      console.error('Error al guardar:', err);
    }
  };

  const handleUpdatePrivilegios = async (id: string, data: any) => {
    try {
      await usuariosApi.actualizar(id, data);
      setPrivilegiosOpen(false);
      setSelectedUsuario(null);
      await cargarUsuarios();
    } catch (err) {
      console.error('Error al actualizar privilegios:', err);
    }
  };

  const toggleUsuarioActivo = async (id: string, activo: boolean) => {
    try {
      await usuariosApi.actualizar(id, { activo: !activo });
      await cargarUsuarios();
    } catch (err) {
      console.error('Error al cambiar estado:', err);
    }
  };

  if (!esAdmin) {
    return (
      <div className="access-denied">
        <Shield size={48} />
        <h2>Acceso Denegado</h2>
        <p>No tienes permisos para ver esta página</p>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="loading-container">
        <div className="spinner"></div>
        <span>Cargando usuarios...</span>
      </div>
    );
  }

  return (
    <div className="usuarios-page">
      {/* Header */}
      <div className="page-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <button 
            className="btn-secondary" 
            onClick={() => navigate('/configuracion')}
            title="Volver a Configuración"
            style={{ padding: '8px', borderRadius: '50%' }}
          >
            <ArrowLeft size={20} />
          </button>
          <div>
            <h1>👥 Gestión de Usuarios</h1>
            <p className="subtitle">Administra roles y permisos del sistema</p>
          </div>
        </div>
        <button className="btn-primary" onClick={() => {
          setSelectedUsuario(null);
          setModalOpen(true);
        }}>
          <Plus size={18} />
          Nuevo Usuario
        </button>
      </div>

      {/* Filtros */}
      {error && <div className="error-message" style={{ color: 'var(--danger-color)', marginBottom: '16px' }}>{error}</div>}
      <div className="filters-section">
        <div className="search-box">
          <Search size={18} />
          <input
            type="text"
            placeholder="Buscar por nombre o email..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>
        <div className="filter-select">
          <Filter size={18} />
          <select value={filtroRol} onChange={(e) => setFiltroRol(e.target.value)}>
            <option value="todos">Todos los Roles</option>
            {ROLES.map(rol => (
              <option key={rol} value={rol}>{rol}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Tabla de Usuarios */}
      <div className="table-container">
        <table className="usuarios-table">
          <thead>
            <tr>
              <th>Usuario</th>
              <th>Email</th>
              <th>Rol</th>
              <th>Estado</th>
              <th>Último Acceso</th>
              <th>Acciones</th>
            </tr>
          </thead>
          <tbody>
            {usuarios.map((usuario) => (
              <tr key={usuario.id_usuario}>
                <td>
                  <div className="usuario-info">
                    <div className="usuario-avatar">
                      {usuario.nombre?.charAt(0)}{usuario.apellido?.charAt(0)}
                    </div>
                    <span>{usuario.nombre} {usuario.apellido}</span>
                  </div>
                </td>
                <td>{usuario.email}</td>
                <td>
                  <span className={`rol-badge rol-${usuario.rol?.toLowerCase()}`}>
                    {usuario.rol}
                  </span>
                </td>
                <td>
                  {usuario.activo ? (
                    <span className="estado-badge activo">
                      <CheckCircle size={14} />
                      Activo
                    </span>
                  ) : (
                    <span className="estado-badge inactivo">
                      <XCircle size={14} />
                      Inactivo
                    </span>
                  )}
                </td>
                <td>
                  {usuario.fecha_ultimo_acceso 
                    ? new Date(usuario.fecha_ultimo_acceso).toLocaleDateString()
                    : 'Nunca'
                  }
                </td>
                <td>
                  <div className="acciones">
                    <button 
                      className="btn-action"
                      onClick={() => {
                        setSelectedUsuario(usuario);
                        setPrivilegiosOpen(true);
                      }}
                      title="Gestionar privilegios"
                    >
                      <Shield size={16} />
                    </button>
                    <button 
                      className="btn-action"
                      onClick={() => {
                        setSelectedUsuario(usuario);
                        setModalOpen(true);
                      }}
                      title="Editar"
                    >
                      <Edit size={16} />
                    </button>
                    <button 
                      className={`btn-action ${usuario.activo ? 'danger' : 'success'}`}
                      onClick={() => toggleUsuarioActivo(usuario.id_usuario, usuario.activo)}
                      title={usuario.activo ? 'Desactivar' : 'Activar'}
                    >
                      {usuario.activo ? <XCircle size={16} /> : <CheckCircle size={16} />}
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Modales */}
      {modalOpen && (
      <UsuarioModal
        isOpen={modalOpen}
        usuario={selectedUsuario}
        onClose={() => {
          setModalOpen(false);
          setSelectedUsuario(null);
        }}
        onSave={handleSave}
      />
      )}

      {privilegiosOpen && (
      <PrivilegiosModal
        isOpen={privilegiosOpen}
        usuario={selectedUsuario}
        onClose={() => {
          setPrivilegiosOpen(false);
          setSelectedUsuario(null);
        }}
        onSave={handleUpdatePrivilegios}
      />
      )}
    </div>
  );
};
