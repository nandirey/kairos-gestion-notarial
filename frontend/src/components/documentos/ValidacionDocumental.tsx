import React, { useState, useEffect } from 'react';
import { CheckCircle, XCircle, AlertCircle, Loader2 } from 'lucide-react';
import { apiClient } from '../../api/client';
import './ValidacionDocumental.css';

interface RequisitoDocumento {
  tipo: string;
  requerido: boolean;
  cumplido: boolean;
}

interface ValidacionResultado {
  cumple: boolean;
  requisitos: RequisitoDocumento[];
  faltantes: string[];
  pendientes: Array<{ tipo: string; estado: string }>;
}

interface ValidacionDocumentalProps {
  expedienteId: string;
  onValidar: () => void;
  refreshTrigger?: number;
}

export const ValidacionDocumental: React.FC<ValidacionDocumentalProps> = ({
  expedienteId,
  onValidar,
  refreshTrigger = 0
}) => {
  const [validacion, setValidacion] = useState<ValidacionResultado | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    cargarValidacion();
  }, [expedienteId, refreshTrigger]);

  const cargarValidacion = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await apiClient.get(`/expedientes/${expedienteId}/validacion`);
      setValidacion(response.data);
    } catch (err) {
      setError('Error al validar documentos');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="validacion-loading">
        <Loader2 size={24} className="animate-spin" />
        <span>Validando documentos...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="validacion-error">
        <AlertCircle size={20} />
        <span>{error}</span>
        <button onClick={cargarValidacion}>Reintentar</button>
      </div>
    );
  }

  if (!validacion) return null;

  return (
    <div className={`validacion-documental ${validacion.cumple ? 'cumple' : 'incompleto'}`}>
      <div className="validacion-header">
        <h4>📋 Validación Documental</h4>
        <span className={`estado-validacion ${validacion.cumple ? 'ok' : 'pending'}`}>
          {validacion.cumple ? (
            <>
              <CheckCircle size={18} />
              Requisitos cumplidos
            </>
          ) : (
            <>
              <AlertCircle size={18} />
              Documentos pendientes
            </>
          )}
        </span>
      </div>

      <div className="requisitos-list">
        {validacion.requisitos.map((req, index) => (
          <div key={index} className="requisito-item">
            <div className="requisito-info">
              <span className="requisito-tipo">{req.tipo}</span>
              <span className="requisito-estado">
                {req.cumplido ? (
                  <CheckCircle size={16} className="icon-success" />
                ) : req.requerido ? (
                  <XCircle size={16} className="icon-error" />
                ) : (
                  <AlertCircle size={16} className="icon-warning" />
                )}
                {req.cumplido ? 'Cumplido' : req.requerido ? 'Requerido' : 'Opcional'}
              </span>
            </div>
          </div>
        ))}
      </div>

      {validacion.faltantes.length > 0 && (
        <div className="faltantes">
          <span className="faltantes-title">📄 Documentos faltantes:</span>
          <ul>
            {validacion.faltantes.map((tipo, index) => (
              <li key={index}>{tipo}</li>
            ))}
          </ul>
        </div>
      )}

      {validacion.pendientes.length > 0 && (
        <div className="pendientes">
          <span className="pendientes-title">⏳ Documentos en revisión:</span>
          <ul>
            {validacion.pendientes.map((item, index) => (
              <li key={index}>{item.tipo} - {item.estado}</li>
            ))}
          </ul>
        </div>
      )}

      {!validacion.cumple && (
        <button 
          className="btn-validar-documentos"
          onClick={onValidar}
        >
          Subir documentos faltantes
        </button>
      )}
    </div>
  );
};
