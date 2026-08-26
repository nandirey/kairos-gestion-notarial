import React, { useState, useEffect } from 'react';
// import { useAuth } from '../hooks/useAuth'; // Assumed to exist
import { financeApi } from '../api/finance';
import type { MetricasFinancieras } from '../api/finance';
import {
  DollarSign,
  TrendingUp,
  Clock,
  CheckCircle,
  AlertCircle,
  Download,
  RefreshCw,
  Shield
} from 'lucide-react';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell
} from 'recharts';
import './FinanceDashboard.css';

export const FinanceDashboard: React.FC = () => {
  // const { user } = useAuth();
  const [metrics, setMetrics] = useState<MetricasFinancieras | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [periodo] = useState('month');

  useEffect(() => {
    cargarMetricas();
  }, [periodo]);

  const cargarMetricas = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await financeApi.obtenerMetricas(periodo);
      setMetrics(data);
    } catch (err) {
      setError('Error al cargar métricas financieras');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const formatPesos = (value: number) => {
    return new Intl.NumberFormat('es-UY', {
      style: 'currency',
      currency: 'UYU',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(value);
  };

  if (loading) {
    return (
      <div className="finance-loading">
        <div className="spinner"></div>
        <span>Cargando métricas financieras...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="finance-error">
        <AlertCircle size={32} />
        <p>{error}</p>
        <button onClick={cargarMetricas}>Reintentar</button>
      </div>
    );
  }

  if (!metrics) return null;

  const tendenciaData = metrics.ingresos.tendencia || [];

  return (
    <div className="finance-dashboard">
      <div className="finance-header">
        <div>
          <h1>💰 Dashboard Financiero</h1>
          <p className="subtitle">
            Resumen de ingresos y facturación - Uruguay
          </p>
          <div className="ui-indicator">
            <Shield size={14} />
            <span>Valor UI: {metrics.valor_ui} $UY</span>
            <span className="ui-update">{new Date().toLocaleDateString('es-UY')}</span>
          </div>
        </div>
        <div className="header-actions">
          <button className="btn-refresh" onClick={cargarMetricas}>
            <RefreshCw size={18} />
          </button>
          <button className="btn-export" onClick={() => {}}>
            <Download size={18} />
            Exportar
          </button>
        </div>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card glass-effect">
          <div className="kpi-header">
            <span className="kpi-title">Ingresos Totales</span>
            <DollarSign size={24} className="kpi-icon" />
          </div>
          <div className="kpi-value">{formatPesos(metrics.ingresos.total_pesos)}</div>
          <div className="kpi-change positive">
            <TrendingUp size={16} />
            <span>+12% vs período anterior</span>
          </div>
          <div className="kpi-sub">{metrics.ingresos.total_ui.toFixed(2)} UI</div>
        </div>

        <div className="kpi-card glass-effect">
          <div className="kpi-header">
            <span className="kpi-title">Facturas Emitidas</span>
            <CheckCircle size={24} className="kpi-icon" />
          </div>
          <div className="kpi-value">{metrics.facturas.emitidas}</div>
          <div className="kpi-change">
            <span>{metrics.facturas.pagadas} pagadas</span>
          </div>
        </div>

        <div className="kpi-card glass-effect">
          <div className="kpi-header">
            <span className="kpi-title">Cuentas por Cobrar</span>
            <Clock size={24} className="kpi-icon" />
          </div>
          <div className="kpi-value">{formatPesos(metrics.cuentas_cobrar.total_pesos)}</div>
          <div className="kpi-change warning">
            <span>{metrics.cuentas_cobrar.vencidas} vencidas</span>
          </div>
          <div className="kpi-sub">{metrics.cuentas_cobrar.total_ui.toFixed(2)} UI</div>
        </div>

        <div className="kpi-card glass-effect">
          <div className="kpi-header">
            <span className="kpi-title">Total Facturado</span>
            <TrendingUp size={24} className="kpi-icon" />
          </div>
          <div className="kpi-value">{formatPesos(metrics.total_facturado_pesos)}</div>
          <div className="kpi-change positive">
            <span>{metrics.total_facturado_ui.toFixed(2)} UI</span>
          </div>
        </div>
      </div>

      <div className="normativa-card glass-effect">
        <div className="normativa-header">
          <h4>📋 Información Normativa (Uruguay)</h4>
        </div>

        <div className="normativa-grid">
          <div className="normativa-item">
            <span className="label">IVA</span>
            <span className="value">22%</span>
            <span className="detail">Impuesto al Valor Agregado</span>
          </div>
          <div className="normativa-item">
            <span className="label">Unidad Indexada</span>
            <span className="value">{metrics.valor_ui} $UY</span>
            <span className="detail">Valor al {new Date().toLocaleDateString('es-UY')}</span>
          </div>
          <div className="normativa-item">
            <span className="label">CFE</span>
            <span className="value">Factura Electrónica</span>
            <span className="detail">Resolución DGI N° 1825/014</span>
          </div>
        </div>
      </div>

      <div className="charts-grid">
        {/* Tendencia de Ingresos */}
        <div className="chart-card glass-effect">
          <h3>📈 Evolución de Ingresos ($UY)</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={tendenciaData}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="periodo" stroke="rgba(255,255,255,0.3)" />
              <YAxis stroke="rgba(255,255,255,0.3)" />
              <Tooltip
                contentStyle={{
                  background: 'rgba(15, 23, 42, 0.9)',
                  border: '1px solid rgba(255,255,255,0.1)',
                  borderRadius: '8px'
                }}
                formatter={(value) => formatPesos(value as number)}
              />
              <Line
                type="monotone"
                dataKey="ingresos"
                stroke="#10b981"
                strokeWidth={2}
                dot={{ fill: '#10b981' }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card glass-effect">
          <h3>📊 Ingresos por Tipo de Trámite</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={Object.entries(metrics.ingresos.por_tipo || {}).map(([name, value]) => ({
              name,
              value
            }))}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="name" stroke="rgba(255,255,255,0.3)" />
              <YAxis stroke="rgba(255,255,255,0.3)" />
              <Tooltip
                contentStyle={{
                  background: 'rgba(15, 23, 42, 0.9)',
                  border: '1px solid rgba(255,255,255,0.1)',
                  borderRadius: '8px'
                }}
                formatter={(value) => formatPesos(value as number)}
              />
              <Bar dataKey="value" fill="#3b82f6">
                {Object.entries(metrics.ingresos.por_tipo || {}).map((_, index) => (
                  <Cell key={`cell-${index}`} fill={['#3b82f6', '#10b981', '#f59e0b', '#8b5cf6'][index % 4]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};
