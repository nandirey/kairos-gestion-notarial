import React, { useState, useEffect } from 'react';
import { arancelesApi } from '../api/aranceles';
import type { Arancel } from '../api/aranceles';
import { protocolosApi } from '../api/protocolos';
import { useNavigate } from 'react-router-dom';
import { Settings, Plus, Edit2, Trash2, Search, Workflow, Archive, ArrowLeft } from 'lucide-react';
import './ArancelesConfig.css';

const ArancelesConfig: React.FC = () => {
  const [aranceles, setAranceles] = useState<Arancel[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [activosSolo, setActivosSolo] = useState(true);
  const navigate = useNavigate();
  
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [currentArancel, setCurrentArancel] = useState<Partial<Arancel> | null>(null);

  useEffect(() => {
    fetchAranceles();
  }, [activosSolo]);

  const fetchAranceles = async () => {
    try {
      // Pasamos activosSolo o undefined si es falso (para traer todos)
      const data = await arancelesApi.listar(activosSolo ? true : undefined);
      setAranceles(data);
    } catch (error) {
      console.error('Error al cargar aranceles:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleOpenModal = (arancel: Partial<Arancel> | null = null) => {
    if (arancel) {
      setCurrentArancel(arancel);
    } else {
      setCurrentArancel({
        tipo_tramite: '',
        monto_base_ui: 0,
        tipo_calculo: 'fijo',
        iva_aplica: true,
        iva_porcentaje: 22,
        activo: true
      });
    }
    setIsModalOpen(true);
  };

  const handleCloseModal = () => {
    setIsModalOpen(false);
    setCurrentArancel(null);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!currentArancel) return;
    
    try {
      if (currentArancel.id_arancel) {
        await arancelesApi.actualizar(currentArancel.id_arancel, currentArancel);
      } else {
        const nuevoArancel = await arancelesApi.crear(currentArancel);
        // Crear protocolo por defecto para el nuevo trámite
        try {
          await protocolosApi.crear({
            id_arancel: nuevoArancel.id_arancel,
            nombre: `Protocolo - ${nuevoArancel.tipo_tramite}`,
            descripcion: 'Protocolo predeterminado generado automáticamente',
            activo: true,
            version: 1,
            es_ultima_version: true,
            pasos: [
              { orden: 1, nombre: 'Ingreso de Trámite', descripcion: 'Recepción de documentación' },
              { orden: 2, nombre: 'Revisión Notarial', descripcion: 'Análisis y revisión del escribano' },
              { orden: 3, nombre: 'Finalizado', descripcion: 'Trámite concluido exitosamente', es_final: true }
            ]
          });
        } catch (e) {
          console.error('Error al crear protocolo por defecto:', e);
        }
      }
      fetchAranceles();
      handleCloseModal();
    } catch (error) {
      console.error('Error al guardar arancel:', error);
    }
  };

  const handleDelete = async (id: string) => {
    if (window.confirm('¿Está seguro que desea eliminar este arancel?')) {
      try {
        await arancelesApi.eliminar(id);
        fetchAranceles();
      } catch (error) {
        console.error('Error al eliminar arancel:', error);
      }
    }
  };

  const filteredAranceles = aranceles.filter(a => 
    a.tipo_tramite.toLowerCase().includes(searchTerm.toLowerCase()) || 
    a.descripcion?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="aranceles-config-page">
      <div className="page-header">
        <div className="header-title" style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <button 
            className="btn btn-secondary" 
            onClick={() => navigate('/configuracion')}
            title="Volver a Configuración"
            style={{ padding: '8px', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}
          >
            <ArrowLeft size={20} />
          </button>
          <Settings size={28} className="text-primary" />
          <h1>Configuración de Aranceles Notariales</h1>
        </div>
        <button className="btn btn-primary" onClick={() => handleOpenModal()}>
          <Plus size={18} />
          <span>Nuevo Arancel</span>
        </button>
      </div>

      <div className="search-bar-container">
        <div className="search-input-wrapper">
          <Search size={18} className="search-icon" />
          <input 
            type="text" 
            placeholder="Buscar por tipo de trámite..." 
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>
        <button 
          className={`btn btn-secondary ${!activosSolo ? 'active' : ''}`}
          onClick={() => setActivosSolo(!activosSolo)}
          style={!activosSolo ? { backgroundColor: '#f3f4f6', borderColor: '#d1d5db' } : {}}
        >
          <Archive size={18} />
          <span style={{marginLeft: '0.5rem'}}>{!activosSolo ? 'Ocultar Inactivos' : 'Histórico'}</span>
        </button>
      </div>

      {loading ? (
        <div className="loading-state">Cargando aranceles...</div>
      ) : (
        <div className="aranceles-table-container">
          <table className="aranceles-table">
            <thead>
              <tr>
                <th>Tipo Trámite</th>
                <th>Cálculo</th>
                <th>Monto Base (UI)</th>
                <th>IVA</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {filteredAranceles.length === 0 ? (
                <tr>
                  <td colSpan={6} className="text-center py-4">No hay aranceles configurados.</td>
                </tr>
              ) : (
                filteredAranceles.map((arancel) => (
                  <tr key={arancel.id_arancel}>
                    <td>
                      <div className="fw-bold">{arancel.tipo_tramite}</div>
                      <div className="text-muted small">{arancel.descripcion}</div>
                    </td>
                    <td>
                      <span className={`badge calculation-${arancel.tipo_calculo}`}>
                        {arancel.tipo_calculo.toUpperCase()}
                      </span>
                      {arancel.tipo_calculo === 'porcentaje' && (
                        <div className="small mt-1">{arancel.porcentaje_aplicado}% de {arancel.valor_referencia}</div>
                      )}
                    </td>
                    <td>{arancel.monto_base_ui} UI</td>
                    <td>{arancel.iva_aplica ? `${arancel.iva_porcentaje}%` : 'No'}</td>
                    <td>
                      <span className={`status-badge ${arancel.activo ? 'active' : 'inactive'}`}>
                        {arancel.activo ? 'Activo' : 'Inactivo'}
                      </span>
                    </td>
                    <td className="actions-cell">
                      <button className="btn-icon configure" onClick={() => navigate(`/protocolos/${arancel.id_arancel}/editor`)} title="Configurar Workflow">
                        <Workflow size={16} />
                      </button>
                      <button className="btn-icon edit" onClick={() => handleOpenModal(arancel)} title="Editar">
                        <Edit2 size={16} />
                      </button>
                      <button className="btn-icon delete" onClick={() => handleDelete(arancel.id_arancel)} title="Eliminar">
                        <Trash2 size={16} />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {isModalOpen && currentArancel && (
        <div className="modal-overlay">
          <div className="modal-content glass-panel">
            <div className="modal-header">
              <h2>{currentArancel.id_arancel ? 'Editar Arancel' : 'Nuevo Arancel'}</h2>
              <button className="close-btn" onClick={handleCloseModal}>&times;</button>
            </div>
            <form onSubmit={handleSave} className="arancel-form">
              <div className="form-group">
                <label>Tipo de Trámite</label>
                <input 
                  type="text" 
                  value={currentArancel.tipo_tramite || ''} 
                  onChange={(e) => setCurrentArancel({...currentArancel, tipo_tramite: e.target.value})}
                  required 
                />
              </div>
              
              <div className="form-group">
                <label>Descripción</label>
                <input 
                  type="text" 
                  value={currentArancel.descripcion || ''} 
                  onChange={(e) => setCurrentArancel({...currentArancel, descripcion: e.target.value})}
                />
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label>Tipo de Cálculo</label>
                  <select 
                    value={currentArancel.tipo_calculo || 'fijo'} 
                    onChange={(e) => setCurrentArancel({...currentArancel, tipo_calculo: e.target.value})}
                  >
                    <option value="fijo">Monto Fijo</option>
                    <option value="porcentaje">Porcentaje</option>
                    <option value="rango">Rango (Mín/Máx)</option>
                  </select>
                </div>
                
                <div className="form-group">
                  <label>Monto Base (UI)</label>
                  <input 
                    type="number" 
                    step="0.01"
                    value={currentArancel.monto_base_ui || 0} 
                    onChange={(e) => setCurrentArancel({...currentArancel, monto_base_ui: parseFloat(e.target.value)})}
                    required 
                  />
                </div>
              </div>

              {currentArancel.tipo_calculo === 'rango' && (
                <div className="form-row">
                  <div className="form-group">
                    <label>Monto Mínimo (UI)</label>
                    <input 
                      type="number" 
                      step="0.01"
                      value={currentArancel.monto_minimo_ui || ''} 
                      onChange={(e) => setCurrentArancel({...currentArancel, monto_minimo_ui: parseFloat(e.target.value)})}
                    />
                  </div>
                  <div className="form-group">
                    <label>Monto Máximo (UI)</label>
                    <input 
                      type="number" 
                      step="0.01"
                      value={currentArancel.monto_maximo_ui || ''} 
                      onChange={(e) => setCurrentArancel({...currentArancel, monto_maximo_ui: parseFloat(e.target.value)})}
                    />
                  </div>
                </div>
              )}

              {currentArancel.tipo_calculo === 'porcentaje' && (
                <div className="form-row">
                  <div className="form-group">
                    <label>Porcentaje Aplicado (%)</label>
                    <input 
                      type="number" 
                      step="0.01"
                      value={currentArancel.porcentaje_aplicado || 0} 
                      onChange={(e) => setCurrentArancel({...currentArancel, porcentaje_aplicado: parseFloat(e.target.value)})}
                    />
                  </div>
                  <div className="form-group">
                    <label>Valor de Referencia</label>
                    <input 
                      type="text" 
                      placeholder="Ej: valor_inmueble"
                      value={currentArancel.valor_referencia || ''} 
                      onChange={(e) => setCurrentArancel({...currentArancel, valor_referencia: e.target.value})}
                    />
                  </div>
                </div>
              )}

              <div className="form-row">
                <div className="form-group checkbox-group">
                  <label>
                    <input 
                      type="checkbox" 
                      checked={currentArancel.iva_aplica || false} 
                      onChange={(e) => setCurrentArancel({...currentArancel, iva_aplica: e.target.checked})}
                    />
                    Aplica IVA
                  </label>
                </div>
                {currentArancel.iva_aplica && (
                  <div className="form-group">
                    <label>Porcentaje IVA (%)</label>
                    <input 
                      type="number" 
                      step="0.1"
                      value={currentArancel.iva_porcentaje || 22} 
                      onChange={(e) => setCurrentArancel({...currentArancel, iva_porcentaje: parseFloat(e.target.value)})}
                    />
                  </div>
                )}
              </div>

              <div className="form-row">
                <div className="form-group checkbox-group">
                  <label>
                    <input 
                      type="checkbox" 
                      checked={currentArancel.activo ?? true} 
                      onChange={(e) => setCurrentArancel({...currentArancel, activo: e.target.checked})}
                    />
                    Estado Activo
                  </label>
                </div>
              </div>

              <div className="form-actions">
                <button type="button" className="btn btn-secondary" onClick={handleCloseModal}>Cancelar</button>
                <button type="submit" className="btn btn-primary">Guardar</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default ArancelesConfig;
