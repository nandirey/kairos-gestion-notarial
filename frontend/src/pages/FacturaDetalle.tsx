import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { 
  ArrowLeft, FileText, Download, Send, 
  Ban, Mail, Building, User, FileClock 
} from 'lucide-react';
import { financeApi } from '../api/finance';
import type { FacturaDetalle } from '../api/finance';
import './FacturaDetalle.css';

const FacturaDetallePage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [factura, setFactura] = useState<FacturaDetalle | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);

  useEffect(() => {
    const fetchDetalle = async () => {
      if (!id) return;
      try {
        setLoading(true);
        const data = await financeApi.obtenerFactura(id);
        setFactura(data);
      } catch (error) {
        console.error('Error fetching factura', error);
      } finally {
        setLoading(false);
      }
    };
    fetchDetalle();
  }, [id]);

  const handleDescargarPDF = async () => {
    if (!id) return;
    try {
      setActionLoading(true);
      await financeApi.descargarPDF(id);
    } catch (error) {
      console.error('Error al descargar PDF', error);
      alert('Error al descargar PDF');
    } finally {
      setActionLoading(false);
    }
  };

  const handleReenviarCFE = async () => {
    if (!id) return;
    try {
      setActionLoading(true);
      const res = await financeApi.reenviarCFE(id);
      alert(res.message);
    } catch (error) {
      console.error('Error al reenviar CFE', error);
      alert('Error al reenviar CFE');
    } finally {
      setActionLoading(false);
    }
  };

  const handleAnular = async () => {
    if (!id) return;
    if (!window.confirm('¿Está seguro de anular esta factura? Esta acción no se puede deshacer.')) return;
    
    try {
      setActionLoading(true);
      const res = await financeApi.anularFactura(id);
      alert(res.message);
      // Reload data
      const data = await financeApi.obtenerFactura(id);
      setFactura(data);
    } catch (error) {
      console.error('Error al anular factura', error);
      alert('Error al anular factura');
    } finally {
      setActionLoading(false);
    }
  };

  const handleEnviarEmail = async () => {
    if (!id) return;
    try {
      setActionLoading(true);
      const res = await financeApi.enviarFacturaEmail(id);
      alert(res.message);
    } catch (error) {
      console.error('Error enviando email', error);
      alert('Error al enviar email');
    } finally {
      setActionLoading(false);
    }
  };

  if (loading || !factura) {
    return (
      <div className="loading-container">
        <div className="spinner"></div>
      </div>
    );
  }

  return (
    <div className="factura-detalle-page">
      <div className="factura-header">
        <div className="factura-title">
          <button 
            className="btn-action" 
            onClick={() => navigate('/facturas')} 
            style={{ marginBottom: '1rem', border: 'none', background: 'transparent', padding: '0' }}
          >
            <ArrowLeft size={20} /> Volver a Facturas
          </button>
          <h1>
            <FileText size={24} className="text-primary-500" />
            FACTURA - {factura.numero_factura}
          </h1>
          <span className={`estado-badge estado-${factura.estado.toLowerCase()}`}>
            {factura.estado}
          </span>
          {factura.numero_cfe && (
            <span style={{ marginLeft: '1rem', color: 'var(--text-secondary)' }}>
              CFE: {factura.numero_cfe}
            </span>
          )}
        </div>
        <div className="factura-actions">
          <button className="btn-action" onClick={handleDescargarPDF} disabled={actionLoading}>
            <Download size={18} /> PDF
          </button>
          <button className="btn-action" onClick={handleReenviarCFE} disabled={actionLoading}>
            <Send size={18} /> CFE
          </button>
          <button className="btn-action" onClick={handleEnviarEmail} disabled={actionLoading}>
            <Mail size={18} /> Email
          </button>
          {factura.estado !== 'anulada' && (
            <button className="btn-action danger" onClick={handleAnular} disabled={actionLoading}>
              <Ban size={18} /> Anular
            </button>
          )}
        </div>
      </div>

      <div className="factura-grid">
        <div className="factura-card">
          <h3><Building size={20} /> EMISOR</h3>
          <div className="detail-row">
            <span className="detail-label">Nombre</span>
            <span className="detail-value">{factura.emisor_nombre}</span>
          </div>
          <div className="detail-row">
            <span className="detail-label">RUC</span>
            <span className="detail-value">{factura.emisor_ruc}</span>
          </div>
          <div className="detail-row">
            <span className="detail-label">Dirección</span>
            <span className="detail-value">{factura.emisor_direccion}</span>
          </div>
        </div>

        <div className="factura-card">
          <h3><User size={20} /> RECEPTOR</h3>
          <div className="detail-row">
            <span className="detail-label">Nombre</span>
            <span className="detail-value">{factura.cliente_nombre}</span>
          </div>
          <div className="detail-row">
            <span className="detail-label">RUT/CI</span>
            <span className="detail-value">{factura.cliente_documento}</span>
          </div>
          <div className="detail-row">
            <span className="detail-label">Dirección</span>
            <span className="detail-value">{factura.cliente_direccion || 'No especificada'}</span>
          </div>
        </div>

        <div className="factura-items">
          <h3>DESGLOSE</h3>
          <table className="items-table">
            <thead>
              <tr>
                <th>Concepto</th>
                <th className="right">Cant.</th>
                <th className="right">Precio Unit. (UI)</th>
                <th className="right">Subtotal (UI)</th>
              </tr>
            </thead>
            <tbody>
              {factura.detalles.map((item, idx) => (
                <tr key={idx}>
                  <td>{item.concepto}</td>
                  <td className="right">{item.cantidad}</td>
                  <td className="right">{item.precio_unitario_ui.toFixed(2)}</td>
                  <td className="right">{item.subtotal_ui.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="factura-totales">
          <div className="totales-box">
            <div className="detail-row">
              <span className="detail-label">Subtotal UI</span>
              <span className="detail-value">{factura.subtotal_ui.toFixed(2)}</span>
            </div>
            <div className="detail-row">
              <span className="detail-label">IVA (22%) UI</span>
              <span className="detail-value">{factura.iva_ui.toFixed(2)}</span>
            </div>
            <div className="detail-row total">
              <span className="detail-label">Total UI</span>
              <span className="detail-value">{factura.total_ui.toFixed(2)}</span>
            </div>
            <div className="detail-row" style={{ marginTop: '1rem' }}>
              <span className="detail-label">Total en Pesos ($UY)</span>
              <span className="detail-value">$ {factura.total_pesos.toLocaleString('es-UY')}</span>
            </div>
          </div>
        </div>

        {factura.historial_cfe && factura.historial_cfe.length > 0 && (
          <div className="factura-card historial-cfe">
            <h3><FileClock size={20} /> HISTORIAL CFE (DGI)</h3>
            <div className="timeline">
              {factura.historial_cfe.map((evento, idx) => (
                <div key={idx} className="timeline-item">
                  <div className="timeline-icon">
                    <FileClock size={20} />
                  </div>
                  <div className="timeline-content">
                    <h4>{evento.estado}</h4>
                    <p>{new Date(evento.fecha).toLocaleString()}</p>
                    {evento.mensaje && <p>{evento.mensaje}</p>}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default FacturaDetallePage;
