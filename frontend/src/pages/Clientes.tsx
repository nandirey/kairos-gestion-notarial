import React, { useState } from 'react';
import { Search, Plus, X, ChevronLeft, ChevronRight, Archive } from 'lucide-react';
import { useClientes } from '../hooks/useClientes';
import type { Cliente } from '../api/clientes';
import './Expedientes.css'; // Reusing expedientes css for layout

export const Clientes = () => {
  const { clientes, loading, refetch, crearCliente, actualizarCliente } = useClientes();
  const [showModal, setShowModal] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filtroTipo, setFiltroTipo] = useState<'Todos' | 'Fisicos' | 'Juridicos'>('Todos');
  const [activosSolo, setActivosSolo] = useState(true);
  const [page, setPage] = useState(1);
  const limit = 10;
  
  const [errors, setErrors] = useState<Record<string, string>>({});
  
  const initialFormState: Partial<Cliente> = {
    tipo_persona: 'fisica',
    tipo_documento: 'DNI',
    numero_documento: '',
    nombre: '',
    apellido: '',
    email: '',
    telefono: '',
  };
  const [formData, setFormData] = useState<Partial<Cliente>>(initialFormState);

  const filteredClientes = clientes.filter(c => {
    const matchesSearch = c.nombre_completo?.toLowerCase().includes(searchTerm.toLowerCase()) || 
                          c.numero_documento.includes(searchTerm) ||
                          c.email?.toLowerCase().includes(searchTerm.toLowerCase());
    
    if (!matchesSearch) return false;
    if (filtroTipo === 'Fisicos' && c.tipo_persona !== 'fisica') return false;
    if (filtroTipo === 'Juridicos' && c.tipo_persona !== 'juridica') return false;
    
    return true;
  });

  const totalPages = Math.ceil(filteredClientes.length / limit);
  const paginatedClientes = filteredClientes.slice((page - 1) * limit, page * limit);

  // Reset page when filters change
  React.useEffect(() => {
    setPage(1);
  }, [searchTerm, filtroTipo]);

  // Refetch when activosSolo changes
  React.useEffect(() => {
    refetch(undefined, activosSolo);
  }, [activosSolo]);

  const validateForm = () => {
    const newErrors: Record<string, string> = {};
    if (formData.numero_documento && formData.numero_documento.length < 7) {
      newErrors.numero_documento = 'El documento debe tener al menos 7 dígitos';
    }
    // Add more validation if needed
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validateForm()) return;

    try {
      if (editingId) {
        await actualizarCliente(editingId, formData);
      } else {
        await crearCliente(formData);
      }
      setShowModal(false);
      setEditingId(null);
      setFormData(initialFormState);
    } catch (e) {
      // Error handled by hook
    }
  };

  const openNewModal = () => {
    setEditingId(null);
    setFormData(initialFormState);
    setShowModal(true);
  };

  const openEditModal = (cliente: Cliente) => {
    setEditingId(cliente.id_cliente);
    setFormData({
      tipo_persona: cliente.tipo_persona,
      tipo_documento: cliente.tipo_documento,
      numero_documento: cliente.numero_documento,
      nombre: cliente.nombre || '',
      apellido: cliente.apellido || '',
      razon_social: cliente.razon_social || '',
      email: cliente.email || '',
      telefono: cliente.telefono || '',
    });
    setShowModal(true);
  };

  return (
    <div className="expedientes-container">
      <div className="page-header">
        <div>
          <h1>Directorio de Clientes</h1>
          <p className="text-muted">Gestiona las personas físicas y jurídicas del estudio</p>
        </div>
        <button className="btn-primary" onClick={openNewModal}>
          <Plus size={20} />
          <span>Nuevo Cliente</span>
        </button>
      </div>

      <div className="filters-bar glass-panel" style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
        <div style={{display: 'flex', gap: '0.5rem'}}>
          <button 
            className={`btn-secondary ${filtroTipo === 'Todos' ? 'btn-primary' : ''}`} 
            onClick={() => setFiltroTipo('Todos')}
            style={filtroTipo === 'Todos' ? {backgroundColor: 'var(--primary-color)', color: 'white'} : {}}
          >
            Todos
          </button>
          <button 
            className={`btn-secondary ${filtroTipo === 'Fisicos' ? 'btn-primary' : ''}`} 
            onClick={() => setFiltroTipo('Fisicos')}
            style={filtroTipo === 'Fisicos' ? {backgroundColor: 'var(--primary-color)', color: 'white'} : {}}
          >
            Físicos
          </button>
          <button 
            className={`btn-secondary ${filtroTipo === 'Juridicos' ? 'btn-primary' : ''}`} 
            onClick={() => setFiltroTipo('Juridicos')}
            style={filtroTipo === 'Juridicos' ? {backgroundColor: 'var(--primary-color)', color: 'white'} : {}}
          >
            Jurídicos
          </button>
          <button 
            className={`btn-secondary ${!activosSolo ? 'active' : ''}`}
            onClick={() => setActivosSolo(!activosSolo)}
            style={!activosSolo ? { backgroundColor: '#f3f4f6', borderColor: '#d1d5db' } : {}}
          >
            <Archive size={20} />
            <span>{!activosSolo ? 'Ocultar Inactivos' : 'Histórico'}</span>
          </button>
        </div>
        <div className="search-input">
          <Search size={20} className="text-muted" />
          <input 
            type="text" 
            placeholder="Buscar por nombre, DNI o email..." 
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>
      </div>

      <div className="table-container glass-panel">
        {loading ? (
          <div className="loading-state">
            <div className="spinner"></div>
            <p>Cargando clientes...</p>
          </div>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Documento</th>
                <th>Nombre / Razón Social</th>
                <th>Email</th>
                <th>Teléfono</th>
                <th>Tipo</th>
              </tr>
            </thead>
            <tbody>
              {paginatedClientes.map(cliente => (
                <tr 
                  key={cliente.id_cliente} 
                  onClick={() => openEditModal(cliente)}
                  style={{cursor: 'pointer'}}
                  className="table-row"
                >
                  <td>{cliente.tipo_documento} {cliente.numero_documento}</td>
                  <td className="font-medium">
                    {cliente.nombre_completo || `${cliente.nombre} ${cliente.apellido}`}
                    {!cliente.activo && <span className="badge" style={{marginLeft: '8px', backgroundColor: '#e5e7eb', color: '#374151'}}>Inactivo</span>}
                  </td>
                  <td>
                    {cliente.email ? (
                      <a href={`mailto:${cliente.email}`} onClick={e => e.stopPropagation()} style={{color: 'inherit', textDecoration: 'none'}}>
                        {cliente.email}
                      </a>
                    ) : '-'}
                  </td>
                  <td>
                    {cliente.telefono ? (
                      <a href={`tel:${cliente.telefono.replace(/\s+/g, '')}`} onClick={e => e.stopPropagation()} style={{color: 'inherit', textDecoration: 'none'}}>
                        {cliente.telefono}
                      </a>
                    ) : '-'}
                  </td>
                  <td><span className="badge">{cliente.tipo_persona}</span></td>
                </tr>
              ))}
              {paginatedClientes.length === 0 && (
                <tr>
                  <td colSpan={5} className="text-center py-8 text-muted">
                    No se encontraron clientes.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        )}

        {!loading && totalPages > 1 && (
          <div style={{display: 'flex', justifyContent: 'center', gap: '1rem', marginTop: '1.5rem', alignItems: 'center'}}>
            <button 
              className="btn-secondary" 
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page === 1}
            >
              <ChevronLeft size={18} />
            </button>
            <span className="text-sm">Página {page} de {totalPages}</span>
            <button 
              className="btn-secondary" 
              onClick={() => setPage(p => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
            >
              <ChevronRight size={18} />
            </button>
          </div>
        )}
      </div>

      {showModal && (
        <div className="modal-overlay" style={modalOverlayStyle}>
          <div className="modal-content glass-panel" style={modalContentStyle}>
            <div className="modal-header" style={{display: 'flex', justifyContent: 'space-between', marginBottom: '1.5rem'}}>
              <h2>{editingId ? 'Editar Cliente' : 'Crear Nuevo Cliente'}</h2>
              <button className="btn-icon" onClick={() => setShowModal(false)}><X size={24} /></button>
            </div>
            
            <form onSubmit={handleSubmit} style={{display: 'flex', flexDirection: 'column', gap: '1rem'}}>
              <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem'}}>
                <div className="form-group">
                  <label>Tipo de Persona</label>
                  <select 
                    className="form-input"
                    value={formData.tipo_persona} 
                    onChange={e => setFormData({...formData, tipo_persona: e.target.value as any})}
                  >
                    <option value="fisica">Física</option>
                    <option value="juridica">Jurídica</option>
                  </select>
                </div>
              </div>

              {formData.tipo_persona === 'fisica' ? (
                <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem'}}>
                  <div className="form-group">
                    <label>Nombre</label>
                    <input className="form-input" required value={formData.nombre} onChange={e => setFormData({...formData, nombre: e.target.value})} />
                  </div>
                  <div className="form-group">
                    <label>Apellido</label>
                    <input className="form-input" required value={formData.apellido} onChange={e => setFormData({...formData, apellido: e.target.value})} />
                  </div>
                </div>
              ) : (
                <div className="form-group">
                  <label>Razón Social</label>
                  <input className="form-input" required value={formData.razon_social} onChange={e => setFormData({...formData, razon_social: e.target.value})} />
                </div>
              )}

              <div style={{display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '1rem'}}>
                <div className="form-group">
                  <label>Tipo Doc.</label>
                  <select className="form-input" value={formData.tipo_documento} onChange={e => setFormData({...formData, tipo_documento: e.target.value})}>
                    <option value="DNI">DNI</option>
                    <option value="CUIT">CUIT</option>
                    <option value="CUIL">CUIL</option>
                    <option value="PASAPORTE">Pasaporte</option>
                  </select>
                </div>
                <div className="form-group">
                  <label>Número de Documento</label>
                  <input 
                    className={`form-input ${errors.numero_documento ? 'border-error' : ''}`} 
                    required 
                    value={formData.numero_documento} 
                    onChange={e => {
                      setFormData({...formData, numero_documento: e.target.value});
                      if (errors.numero_documento) setErrors({...errors, numero_documento: ''});
                    }} 
                  />
                  {errors.numero_documento && <span className="text-sm text-error" style={{color: 'var(--error-color)'}}>{errors.numero_documento}</span>}
                </div>
              </div>

              <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem'}}>
                <div className="form-group">
                  <label>Email</label>
                  <input type="email" className="form-input" value={formData.email} onChange={e => setFormData({...formData, email: e.target.value})} />
                </div>
                <div className="form-group">
                  <label>Teléfono</label>
                  <input className="form-input" value={formData.telefono} onChange={e => setFormData({...formData, telefono: e.target.value})} />
                </div>
              </div>

              <div style={{display: 'flex', justifyContent: 'flex-end', gap: '1rem', marginTop: '1rem'}}>
                <button type="button" className="btn-secondary" onClick={() => setShowModal(false)}>Cancelar</button>
                <button type="submit" className="btn-primary">{editingId ? 'Guardar Cambios' : 'Guardar Cliente'}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

const modalOverlayStyle: React.CSSProperties = {
  position: 'fixed',
  top: 0, left: 0, right: 0, bottom: 0,
  backgroundColor: 'rgba(0,0,0,0.5)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  zIndex: 1000
};

const modalContentStyle: React.CSSProperties = {
  width: '100%',
  maxWidth: '600px',
  padding: '2rem',
  maxHeight: '90vh',
  overflowY: 'auto'
};
