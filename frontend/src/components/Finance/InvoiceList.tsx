import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { financeApi } from '../../api/finance';
import type { Factura } from '../../api/finance';
import { FileText, RefreshCw, AlertCircle, Download } from 'lucide-react';
import './InvoiceList.css';

export const InvoiceList: React.FC = () => {
  const [facturas, setFacturas] = useState<Factura[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);

  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const navigate = useNavigate();

  useEffect(() => {
    cargarFacturas();
  }, []);

  const cargarFacturas = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await financeApi.listarFacturas();
      setFacturas(data);
    } catch (err) {
      setError('Error al cargar la lista de facturas');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleExportCSV = async () => {
    setExporting(true);
    try {
      await financeApi.exportarFacturasCSV();
    } catch (err) {
      console.error('Error al exportar CSV', err);
      alert('Error al exportar las facturas.');
    } finally {
      setExporting(false);
    }
  };

  const getStatusBadge = (estado: string) => {
    return <span className={`status-badge status-${estado.toLowerCase()}`}>{estado}</span>;
  };

  const formatCurrency = (amount: number, currency: string) => {
    return new Intl.NumberFormat('es-UY', { style: 'currency', currency: currency }).format(amount);
  };

  const filteredFacturas = facturas.filter(f => {
    const matchesSearch = f.numero_factura.toLowerCase().includes(searchTerm.toLowerCase()) ||
                          f.cliente_nombre.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === 'all' || f.estado.toLowerCase() === statusFilter;
    return matchesSearch && matchesStatus;
  });

  if (loading) {
    return (
      <div className="invoice-list-container" style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '400px' }}>
        <RefreshCw className="animate-spin" size={32} />
      </div>
    );
  }

  if (error) {
    return (
      <div className="invoice-list-container" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1rem', color: '#ef4444' }}>
        <AlertCircle size={32} />
        <p>{error}</p>
        <button className="btn-save" onClick={cargarFacturas}>Reintentar</button>
      </div>
    );
  }

  return (
    <div className="invoice-list-container">
      <div className="invoice-header">
        <div className="invoice-header-title">
          <h1><FileText size={28} /> Historial de Facturas</h1>
          <p className="subtitle">Gestión de CFE, cobros y comprobantes</p>
        </div>
        <div className="invoice-actions">
          <button 
            className="btn-secondary" 
            onClick={handleExportCSV} 
            disabled={exporting || facturas.length === 0}
            style={{ backgroundColor: 'var(--bg-secondary)', color: 'var(--text-primary)', border: '1px solid var(--border-color)' }}
          >
            {exporting ? <RefreshCw size={16} className="animate-spin" /> : <Download size={16} />}
            Exportar CSV
          </button>
          <button onClick={cargarFacturas}>
            <RefreshCw size={16} /> Actualizar
          </button>
        </div>
      </div>

      <div className="filters-section" style={{ display: 'flex', gap: '1rem', marginBottom: '1.5rem', background: 'var(--bg-card)', padding: '1rem', borderRadius: '12px', border: '1px solid var(--border-color)' }}>
        <input 
          type="text" 
          placeholder="Buscar por N° Factura o Cliente..." 
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          style={{ flex: 1, padding: '0.5rem', borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-secondary)', color: 'var(--text-primary)' }}
        />
        <select 
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          style={{ padding: '0.5rem', borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-secondary)', color: 'var(--text-primary)' }}
        >
          <option value="all">Todos los estados</option>
          <option value="emitida">Emitida</option>
          <option value="pagada">Pagada</option>
          <option value="anulada">Anulada</option>
        </select>
      </div>

      <div className="invoice-table-wrapper">
        <table className="invoice-table">
          <thead>
            <tr>
              <th>Nº Factura / CFE</th>
              <th>Cliente</th>
              <th>Fecha</th>
              <th>Total UI</th>
              <th>Total $UY</th>
              <th>Estado</th>
            </tr>
          </thead>
          <tbody>
            {filteredFacturas.map((factura) => (
              <tr 
                key={factura.id_factura} 
                onClick={() => navigate(`/facturas/${factura.id_factura}`)}
                style={{ cursor: 'pointer' }}
                className="hoverable-row"
              >
                <td>
                  <strong>{factura.numero_factura}</strong>
                  {factura.numero_cfe && <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>CFE: {factura.numero_cfe}</div>}
                </td>
                <td>{factura.cliente_nombre}</td>
                <td>{new Date(factura.fecha_emision).toLocaleDateString('es-UY')}</td>
                <td>{factura.total_ui.toLocaleString('es-UY')} UI</td>
                <td>{formatCurrency(factura.total_pesos, 'UYU')}</td>
                <td>{getStatusBadge(factura.estado)}</td>
              </tr>
            ))}
            {filteredFacturas.length === 0 && (
              <tr>
                <td colSpan={6}>
                  <div className="empty-state">
                    <FileText size={48} opacity={0.5} />
                    <p>No se encontraron facturas.</p>
                    <span style={{ fontSize: '0.875rem' }}>Prueba ajustando los filtros de búsqueda.</span>
                  </div>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
