// frontend/src/pages/ParametrosConfig.tsx
import React, { useState, useEffect } from 'react';
import { parametrosApi } from '../api/parametros';
import type { Parametro } from '../api/parametros';
import { Save, Edit, RefreshCw, AlertCircle, ArrowLeft } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import './ParametrosConfig.css';

export const ParametrosConfig: React.FC = () => {
  const [parametros, setParametros] = useState<Parametro[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editando, setEditando] = useState<string | null>(null);
  const [editValue, setEditValue] = useState<string>('');
  const navigate = useNavigate();

  useEffect(() => {
    cargarParametros();
  }, []);

  const cargarParametros = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await parametrosApi.listar();
      setParametros(data);
    } catch (err) {
      setError('Error al cargar parámetros');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleGuardar = async (clave: string) => {
    try {
      await parametrosApi.actualizar(clave, { valor: editValue });
      setEditando(null);
      await cargarParametros();
    } catch (err) {
      setError('Error al guardar el parámetro');
      console.error(err);
    }
  };

  const getTipoColor = (tipo: string) => {
    const colors: Record<string, string> = {
      string: '#3b82f6',
      int: '#10b981',
      float: '#f59e0b',
      bool: '#8b5cf6',
    };
    return colors[tipo] || '#6b7280';
  };

  if (loading) {
    return (
      <div className="parametros-loading">
        <div className="spinner"></div>
        <span>Cargando parámetros...</span>
      </div>
    );
  }

  return (
    <div className="parametros-page">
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
          <h1>📋 Parámetros del Sistema</h1>
          <p className="subtitle">Configuración global de valores y plazos</p>
        </div>
        <button className="btn-refresh" onClick={cargarParametros}>
          <RefreshCw size={18} />
          Actualizar
        </button>
      </div>

      {error && (
        <div className="error-banner">
          <AlertCircle size={18} />
          <span>{error}</span>
          <button onClick={() => setError(null)}>✕</button>
        </div>
      )}

      <div className="parametros-table-container glass-effect">
        <table className="parametros-table">
          <thead>
            <tr>
              <th>Clave</th>
              <th>Valor</th>
              <th>Tipo</th>
              <th>Descripción</th>
              <th>Última Actualización</th>
              <th>Acciones</th>
            </tr>
          </thead>
          <tbody>
            {parametros.length === 0 ? (
              <tr>
                <td colSpan={6} className="empty-state">
                  No hay parámetros configurados
                </td>
              </tr>
            ) : (
              parametros.map((param) => (
                <tr key={param.clave}>
                  <td className="clave-cell">{param.clave}</td>
                  <td className="valor-cell">
                    {editando === param.clave ? (
                      <input
                        type="text"
                        value={editValue}
                        onChange={(e) => setEditValue(e.target.value)}
                        className="edit-input"
                        autoFocus
                      />
                    ) : (
                      <span className={`valor-${param.tipo_dato}`}>
                        {param.valor}
                      </span>
                    )}
                  </td>
                  <td>
                    <span 
                      className="tipo-badge"
                      style={{ background: `${getTipoColor(param.tipo_dato)}20`, color: getTipoColor(param.tipo_dato) }}
                    >
                      {param.tipo_dato}
                    </span>
                  </td>
                  <td className="descripcion-cell">{param.descripcion || '-'}</td>
                  <td className="fecha-cell">
                    {param.fecha_actualizacion 
                      ? new Date(param.fecha_actualizacion).toLocaleString('es-UY')
                      : '-'
                    }
                  </td>
                  <td>
                    {editando === param.clave ? (
                      <div className="acciones-edit">
                        <button 
                          className="btn-guardar"
                          onClick={() => handleGuardar(param.clave)}
                          title="Guardar"
                        >
                          <Save size={16} />
                        </button>
                        <button 
                          className="btn-cancelar"
                          onClick={() => setEditando(null)}
                          title="Cancelar"
                        >
                          ✕
                        </button>
                      </div>
                    ) : (
                      <button 
                        className="btn-editar"
                        onClick={() => {
                          setEditando(param.clave);
                          setEditValue(param.valor);
                        }}
                        title="Editar"
                      >
                        <Edit size={16} />
                      </button>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="info-note glass-effect">
        <div className="note-content">
          <AlertCircle size={18} />
          <div>
            <p><strong>💡 ¿Cómo usar los parámetros?</strong></p>
            <p>Los parámetros se usan en el sistema para configurar valores globales como el valor de la UI, plazos por defecto, etc.</p>
            <p className="note-detail">• <strong>valor_ui:</strong> Se usa para calcular honorarios en UI</p>
            <p className="note-detail">• <strong>plazo_defecto_dias:</strong> Plazo por defecto para trámites</p>
          </div>
        </div>
      </div>
    </div>
  );
};
