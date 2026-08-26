import React, { useState } from 'react';
import { XCircle, AlertCircle, Loader2 } from 'lucide-react';
import { expedientesApi } from '../../api/expedientes';
import './CancelarExpediente.css';

interface CancelarExpedienteProps {
  expedienteId: string;
  onCancelado: () => void;
}

export const CancelarExpediente: React.FC<CancelarExpedienteProps> = ({
  expedienteId,
  onCancelado
}) => {
  const [showModal, setShowModal] = useState(false);
  const [motivo, setMotivo] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleCancelar = async () => {
    if (motivo.trim().length < 5) {
      setError('El motivo debe tener al menos 5 caracteres');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      await expedientesApi.cancelar(expedienteId, { motivo: motivo.trim() });
      setShowModal(false);
      onCancelado();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Error al cancelar el expediente');
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <button 
        className="btn-cancelar-expediente"
        onClick={() => setShowModal(true)}
      >
        <XCircle size={18} />
        Cancelar Expediente
      </button>

      {showModal && (
        <div className="cancel-modal-overlay" onClick={() => setShowModal(false)}>
          <div className="cancel-modal glass-effect" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <AlertCircle size={24} className="icon-warning" />
              <h3>Cancelar Expediente</h3>
            </div>

            <div className="modal-body">
              <p className="warning-text">
                Esta acción cancelará el expediente y abortará cualquier workflow en curso.
                <br />
                <strong>⚠️ No se puede deshacer.</strong>
              </p>

              <div className="form-group">
                <label>Motivo de Cancelación *</label>
                <textarea
                  value={motivo}
                  onChange={(e) => setMotivo(e.target.value)}
                  placeholder="Ej: El cliente desistió del trámite..."
                  rows={3}
                  className={error ? 'error' : ''}
                />
                {error && <span className="error-message">{error}</span>}
              </div>
            </div>

            <div className="modal-footer">
              <button 
                className="btn-cancel" 
                onClick={() => setShowModal(false)}
                disabled={loading}
              >
                Volver
              </button>
              <button 
                className="btn-confirmar-cancelacion"
                onClick={handleCancelar}
                disabled={loading || !motivo.trim()}
              >
                {loading ? (
                  <>
                    <Loader2 size={18} className="animate-spin" />
                    Cancelando...
                  </>
                ) : (
                  'Confirmar Cancelación'
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
