import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, ArrowRight, FileText, CheckCircle, Home, Users, Building, ShieldCheck, Search, Plus, AlertCircle, Loader2 } from 'lucide-react';
import { useExpedientes } from '../hooks/useExpedientes';
import { useClientes } from '../hooks/useClientes';
import { arancelesApi } from '../api/aranceles';
import './ExpedienteCreate.css';

// Mapa de iconos - Si no encuentra, usa FileText por defecto
const ICONOS_POR_TIPO: Record<string, any> = {
  'Compraventa Inmueble': Home,
  'Compraventa': Home,
  'Sucesión': Users,
  'Poder Notarial': FileText,
  'Poder': FileText,
  'Constitución S.A. / S.R.L.': Building,
  'Constitución': Building,
  'Certificación de Firmas': ShieldCheck,
  'Certificación': ShieldCheck,
};

// Descripciones por defecto
const DESCRIPCIONES_POR_TIPO: Record<string, string> = {
  'Compraventa Inmueble': 'Transferencia de dominio de un inmueble.',
  'Compraventa': 'Transferencia de dominio de un inmueble.',
  'Sucesión': 'Trámite sucesorio y declaratoria de herederos.',
  'Poder Notarial': 'Otorgamiento de poder especial o general.',
  'Poder': 'Otorgamiento de poder especial o general.',
  'Constitución S.A. / S.R.L.': 'Creación de nueva sociedad comercial.',
  'Constitución': 'Creación de nueva sociedad comercial.',
  'Certificación de Firmas': 'Certificación notarial de firmas.',
  'Certificación': 'Certificación notarial de firmas.',
};

export const ExpedienteCreate = () => {
  const navigate = useNavigate();
  const { crearExpediente } = useExpedientes();
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  
  const [tiposTramite, setTiposTramite] = useState<string[]>([]);
  const [loadingTipos, setLoadingTipos] = useState(true);

  useEffect(() => {
    cargarTiposTramite();
  }, []);

  const cargarTiposTramite = async () => {
    setLoadingTipos(true);
    try {
      const data = await arancelesApi.obtenerTiposTramite();
      setTiposTramite(data);
    } catch (err) {
      console.error('Error al cargar tipos de trámite:', err);
      setTiposTramite([
        'Compraventa Inmueble',
        'Sucesión',
        'Poder Notarial',
        'Constitución S.A. / S.R.L.',
        'Certificación de Firmas'
      ]);
    } finally {
      setLoadingTipos(false);
    }
  };

  const { clientes, loading: loadingClientes } = useClientes();
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCliente, setSelectedCliente] = useState<any>(null);

  const [formData, setFormData] = useState({
    tipo_tramite: '',
    caratula: '',
  });

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async () => {
    setLoading(true);
    try {
      const payload = {
        tipo_tramite: formData.tipo_tramite, // Guardamos exactamente como viene del catálogo
        codigo_exp: `EXP-${new Date().getFullYear()}-${Math.floor(1000 + Math.random() * 9000)}`,
        id_cliente: selectedCliente?.id_cliente,
        datos_especificos: {
          caratula: formData.caratula,
          cliente_email: selectedCliente?.email,
          cliente_nombre: selectedCliente?.nombre_completo || selectedCliente?.nombre,
        },
        partes: [] // Empty for now as per MVP
      };
      
      const newExp = await crearExpediente(payload);
      const id = newExp?.id_expediente;
      if (id) {
        navigate(`/expedientes/${id}`);
      } else {
        navigate('/expedientes');
      }
    } catch (e: any) {
      console.error("Detalle del error:", e.response?.data || e.message);
      // Let the error toast from useExpedientes show up
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="create-container">
      <div className="create-header">
        <button className="btn-back" onClick={() => navigate('/expedientes')}>
          <ArrowLeft size={20} />
          <span>Volver</span>
        </button>
        <h2>Nuevo Expediente</h2>
      </div>

      <div className="wizard-container glass-panel">
        {/* Progress Bar */}
        <div className="wizard-progress">
          <div className={`step-indicator ${step >= 1 ? 'active' : ''}`}>1. Tipo de Trámite</div>
          <div className={`step-indicator ${step >= 2 ? 'active' : ''}`}>2. Datos del Cliente</div>
          <div className={`step-indicator ${step >= 3 ? 'active' : ''}`}>3. Confirmación</div>
        </div>

        <div className="wizard-content">
          {/* STEP 1: Seleccionar Tramite */}
          {step === 1 && (
            <div className="step-panel fade-in">
              <h3>¿Qué tipo de trámite desea iniciar?</h3>
              {loadingTipos ? (
                <div className="loading-container glass-effect">
                  <Loader2 size={40} className="animate-spin text-primary-500" />
                  <p className="mt-4 text-muted">Cargando tipos de trámite...</p>
                </div>
              ) : tiposTramite.length === 0 ? (
                <div className="empty-state">
                  <AlertCircle size={32} />
                  <p>No hay tipos de trámite configurados</p>
                  <span>Contacta al administrador para configurar aranceles</span>
                </div>
              ) : (
                <div className="tramites-grid">
                  {tiposTramite.map((tipo) => {
                    const Icon = ICONOS_POR_TIPO[tipo] || FileText;
                    const desc = DESCRIPCIONES_POR_TIPO[tipo] || 'Trámite notarial.';
                    
                    return (
                      <div 
                        key={tipo}
                        className={`tramite-card ${formData.tipo_tramite === tipo ? 'selected' : ''}`}
                        onClick={() => setFormData({ ...formData, tipo_tramite: tipo })}
                      >
                        <Icon size={32} className="tramite-icon" />
                        <h4>{tipo}</h4>
                        <p>{desc}</p>
                        {formData.tipo_tramite === tipo && <CheckCircle className="check-icon" size={20} />}
                      </div>
                    );
                  })}
                </div>
              )}

              {!loadingTipos && (
                <div className="otros-tipos">
                  <div className="otros-content">
                    <Plus size={18} className="otros-icon" />
                    <span>¿No encuentras el tipo que buscas?</span>
                    <span className="otros-hint">
                      Solicítalo al administrador para que lo configure en el panel de aranceles.
                    </span>
                  </div>
                </div>
              )}

              <div className="wizard-actions right">
                <button 
                  className="btn-primary" 
                  disabled={!formData.tipo_tramite}
                  onClick={() => setStep(2)}
                >
                  Siguiente Paso <ArrowRight size={18} />
                </button>
              </div>
            </div>
          )}

          {/* STEP 2: Datos Generales */}
          {step === 2 && (
            <div className="step-panel fade-in">
              <h3>Datos Generales del Trámite</h3>
              <div className="form-grid">
                <div className="form-group full-width">
                  <label>Carátula / Referencia Interna</label>
                  <input 
                    type="text" 
                    name="caratula" 
                    placeholder="Ej. Compraventa Calle Mitre 123" 
                    value={formData.caratula}
                    onChange={handleChange}
                  />
                </div>
                
                <div className="form-group full-width">
                  <label>Seleccionar Cliente</label>
                  {selectedCliente ? (
                    <div style={{
                      padding: '1rem',
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                      backgroundColor: 'var(--bg-card)',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center'
                    }}>
                      <div>
                        <div className="font-medium" style={{fontSize: '1.1rem'}}>
                          {selectedCliente.nombre_completo || `${selectedCliente.nombre} ${selectedCliente.apellido}`}
                        </div>
                        <div className="text-sm text-muted mt-1">
                          {selectedCliente.tipo_documento}: {selectedCliente.numero_documento}
                          {selectedCliente.email && ` • ${selectedCliente.email}`}
                        </div>
                        <div className="text-sm text-muted">
                          Expedientes activos: {selectedCliente.expedientes_activos || 0}
                        </div>
                      </div>
                      <button 
                        className="btn-secondary" 
                        onClick={() => setSelectedCliente(null)}
                      >
                        Cambiar
                      </button>
                    </div>
                  ) : (
                    <>
                      <div className="search-input" style={{marginBottom: '1rem'}}>
                        <Search size={20} className="text-muted" />
                        <input 
                          type="text" 
                          placeholder="Buscar cliente por nombre o DNI..." 
                          value={searchTerm}
                          onChange={(e) => setSearchTerm(e.target.value)}
                        />
                      </div>
                      
                      {loadingClientes ? (
                         <div className="text-muted">Cargando clientes...</div>
                      ) : (
                        <div className="clientes-list" style={{maxHeight: '200px', overflowY: 'auto', border: '1px solid var(--border-color)', borderRadius: '8px'}}>
                          {clientes.filter(c => 
                            c.nombre_completo?.toLowerCase().includes(searchTerm.toLowerCase()) || 
                            c.numero_documento.includes(searchTerm)
                          ).map(cliente => (
                            <div 
                              key={cliente.id_cliente} 
                              className="cliente-list-item"
                              style={{
                                padding: '0.75rem 1rem', 
                                cursor: 'pointer',
                                borderBottom: '1px solid var(--border-color)',
                                display: 'flex',
                                justifyContent: 'space-between',
                                alignItems: 'center'
                              }}
                              onClick={() => {
                                setSelectedCliente(cliente);
                                setSearchTerm('');
                              }}
                            >
                              <div>
                                <div className="font-medium">{cliente.nombre_completo || `${cliente.nombre} ${cliente.apellido}`}</div>
                                <div className="text-sm text-muted">{cliente.tipo_documento}: {cliente.numero_documento}</div>
                              </div>
                            </div>
                          ))}
                          {clientes.filter(c => 
                            c.nombre_completo?.toLowerCase().includes(searchTerm.toLowerCase()) || 
                            c.numero_documento.includes(searchTerm)
                          ).length === 0 && (
                            <div style={{padding: '1rem', textAlign: 'center'}} className="text-muted text-sm">
                              No se encontraron clientes
                            </div>
                          )}
                        </div>
                      )}
                    </>
                  )}
                  
                  {!selectedCliente && <p className="text-sm text-error mt-2">Debe seleccionar un cliente para continuar.</p>}
                </div>
              </div>
              
              <div className="wizard-actions between">
                <button className="btn-secondary" onClick={() => setStep(1)}>
                  <ArrowLeft size={18} /> Anterior
                </button>
                <button 
                  className="btn-primary" 
                  disabled={!formData.caratula || !selectedCliente}
                  onClick={() => setStep(3)}
                >
                  Siguiente Paso <ArrowRight size={18} />
                </button>
              </div>
            </div>
          )}

          {/* STEP 3: Resumen */}
          {step === 3 && (
            <div className="step-panel fade-in">
              <h3>Resumen y Confirmación</h3>
              
              <div className="summary-card">
                <div className="summary-section">
                  <h4>Trámite Seleccionado</h4>
                  <p className="summary-value">{formData.tipo_tramite}</p>
                </div>
                
                <div className="summary-section">
                  <h4>Carátula</h4>
                  <p className="summary-value">{formData.caratula}</p>
                </div>

                <div className="summary-section">
                  <h4>Cliente Principal</h4>
                  <p className="summary-value">{selectedCliente?.nombre_completo || selectedCliente?.nombre} (DNI: {selectedCliente?.numero_documento || 'N/A'})</p>
                  <p className="summary-subvalue">{selectedCliente?.email}</p>
                </div>
              </div>

              <div className="wizard-actions between mt-4">
                <button className="btn-secondary" onClick={() => setStep(2)}>
                  <ArrowLeft size={18} /> Anterior
                </button>
                <button className="btn-success" onClick={handleSubmit} disabled={loading}>
                  {loading ? 'Creando...' : 'Confirmar e Iniciar Trámite'}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
