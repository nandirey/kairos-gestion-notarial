import React, { useState } from 'react';
import { X, DollarSign, RefreshCw } from 'lucide-react';
import { financeApi } from '../../api/finance';
import toast from 'react-hot-toast';

interface FacturaModalProps {
  expedienteId: string;
  onClose: () => void;
  onSuccess: () => void;
}

export const FacturaModal: React.FC<FacturaModalProps> = ({ expedienteId, onClose, onSuccess }) => {
  const [loading, setLoading] = useState(false);
  const [valorInmueble, setValorInmueble] = useState<number | ''>('');
  const [ajusteUi, setAjusteUi] = useState<number | ''>('');
  const [razon, setRazon] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      await financeApi.generarFactura({
        id_expediente: expedienteId,
        valor_inmueble: valorInmueble !== '' ? Number(valorInmueble) : undefined,
        ajuste_manual_ui: ajusteUi !== '' ? Number(ajusteUi) : undefined,
        razon_ajuste: razon !== '' ? razon : undefined
      });
      
      toast.success('Factura generada exitosamente');
      onSuccess();
      onClose();
    } catch (error: any) {
      console.error('Error al generar factura:', error);
      toast.error(error.response?.data?.detail || 'Error al generar la factura manual');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-overlay">
      <div className="modal-content glass-panel" style={{ maxWidth: '500px' }}>
        <div className="modal-header">
          <h2><DollarSign size={24} /> Emitir Factura Manual</h2>
          <button className="btn-close" onClick={onClose}>
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="modal-body">
          <p style={{ marginBottom: '1rem', color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            Esta opción generará una factura inmediatamente para el cliente de este expediente, permitiendo ajustes excepcionales.
          </p>

          <div className="form-group">
            <label>Valor Inmueble ($UY) (Opcional)</label>
            <input
              type="number"
              value={valorInmueble}
              onChange={(e) => setValorInmueble(e.target.value !== '' ? Number(e.target.value) : '')}
              placeholder="Ej. 1500000"
              min="0"
            />
            <span className="help-text">Solo requerido si el trámite calcula porcentajes sobre este valor.</span>
          </div>

          <div className="form-group">
            <label>Ajuste Manual en UI (Opcional)</label>
            <input
              type="number"
              value={ajusteUi}
              onChange={(e) => setAjusteUi(e.target.value !== '' ? Number(e.target.value) : '')}
              placeholder="Ej. 50 o -20"
              step="0.01"
            />
          </div>

          <div className="form-group">
            <label>Concepto / Razón del Ajuste</label>
            <input
              type="text"
              value={razon}
              onChange={(e) => setRazon(e.target.value)}
              placeholder="Ej. Adelanto de honorarios / Descuento comercial"
            />
          </div>

          <div className="modal-actions" style={{ marginTop: '1.5rem', display: 'flex', justifyContent: 'flex-end', gap: '1rem' }}>
            <button type="button" className="btn-secondary" onClick={onClose} disabled={loading}>
              Cancelar
            </button>
            <button type="submit" className="btn-primary" disabled={loading}>
              {loading ? <RefreshCw className="animate-spin" size={16} /> : <DollarSign size={16} />}
              Generar Factura
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
