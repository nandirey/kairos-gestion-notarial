import React, { useState, useEffect } from 'react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  Legend, 
  ResponsiveContainer,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell
} from 'recharts';
import { reportesApi } from '../api/reportes';
import type { ReporteFilter } from '../api/reportes';
import { Download, TrendingUp, DollarSign, Users, Clock } from 'lucide-react';
import { DateRangePicker } from '../components/reportes/DateRangePicker';
import './Reportes.css';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899'];

const KpiCard: React.FC<{ label: string; value: string | number; icon: any; color: string }> = ({
  label,
  value,
  icon: Icon,
  color
}) => (
  <div className="kpi-card glass-effect">
    <div className="kpi-icon" style={{ background: `${color}20`, color }}>
      <Icon size={24} />
    </div>
    <div className="kpi-info">
      <span className="kpi-value">{value}</span>
      <span className="kpi-label">{label}</span>
    </div>
  </div>
);

export const Reportes: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [errorState, setErrorState] = useState<string | null>(null);
  const [filtros, setFiltros] = useState<ReporteFilter>({
    fecha_inicio: new Date(new Date().setDate(1)).toISOString().split('T')[0],
    fecha_fin: new Date().toISOString().split('T')[0],
  });
  const [data, setData] = useState<any>(null);
  const [tipoReporte, setTipoReporte] = useState<'productividad' | 'financiero' | 'tiempos'>('productividad');

  useEffect(() => {
    cargarReporte();
  }, [filtros, tipoReporte]);

  const cargarReporte = async () => {
    setLoading(true);
    setErrorState(null);
    try {
      let result;
      if (tipoReporte === 'productividad') {
        result = await reportesApi.getProductividad(filtros);
      } else if (tipoReporte === 'financiero') {
        result = await reportesApi.getFinanciero(filtros);
      } else {
        result = await reportesApi.getTiempos(filtros);
      }
      setData(result);
    } catch (err) {
      setErrorState('Error al cargar el reporte');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleExportar = async (formato: 'excel' | 'csv') => {
    try {
      const blob = await reportesApi.exportar(tipoReporte, formato, filtros);
      const url = window.URL.createObjectURL(new Blob([blob]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `${tipoReporte}_reporte.${formato === 'excel' ? 'xlsx' : 'csv'}`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error('Error al exportar:', err);
    }
  };

  if (errorState) {
    return (
      <div className="reportes-error">
        <p>{errorState}</p>
        <button className="btn-secondary" onClick={cargarReporte}>Reintentar</button>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="reportes-loading">
        <div className="spinner"></div>
        <span>Cargando reportes...</span>
      </div>
    );
  }

  return (
    <div className="reportes-page">
      {/* Header */}
      <div className="page-header">
        <div>
          <h1>📊 Reportes y Analytics</h1>
          <p className="subtitle">Análisis de datos y métricas de la notaría</p>
        </div>
        <div className="header-actions">
          <button className="btn-secondary" onClick={() => handleExportar('excel')}>
            <Download size={18} />
            Excel
          </button>
          <button className="btn-secondary" onClick={() => handleExportar('csv')}>
            <Download size={18} />
            CSV
          </button>
        </div>
      </div>

      {/* Filtros */}
      <div className="filters-section glass-effect">
        <div className="filter-group">
          <label>Tipo de Reporte</label>
          <select 
            value={tipoReporte} 
            onChange={(e) => setTipoReporte(e.target.value as any)}
          >
            <option value="productividad">📈 Productividad</option>
            <option value="financiero">💰 Financiero</option>
            <option value="tiempos">⏱️ Tiempos de Workflow</option>
          </select>
        </div>
        <div className="filter-group">
          <label>Rango de Fechas</label>
          <DateRangePicker
            startDate={filtros.fecha_inicio}
            endDate={filtros.fecha_fin}
            onChange={(start, end) => setFiltros({ ...filtros, fecha_inicio: start, fecha_fin: end })}
          />
        </div>
      </div>

      {/* Reporte */}
      {data && (
        <div className="reporte-content">
          {/* KPIs */}
          <div className="kpi-grid">
            <KpiCard 
              label="Total Expedientes" 
              value={data.total_expedientes || data.resumen?.cantidad_facturas || 0}
              icon={Users}
              color="#3b82f6"
            />
            <KpiCard 
              label="Tasa de Completado" 
              value={`${data.total_expedientes ? Math.round((data.por_estado?.COMPLETADO || 0) / data.total_expedientes * 100) : 0}%`}
              icon={TrendingUp}
              color="#10b981"
            />
            <KpiCard 
              label={tipoReporte === 'financiero' ? 'Total Facturado' : 'Tareas Completadas'}
              value={tipoReporte === 'financiero' ? `$${data.resumen?.total_facturado.toLocaleString()}` : data.total_tareas || 0}
              icon={DollarSign}
              color="#f59e0b"
            />
            <KpiCard 
              label="Promedio (días)" 
              value={data.promedio_total_dias?.toFixed(1) || 'N/A'}
              icon={Clock}
              color="#8b5cf6"
            />
          </div>

          {/* Gráficos */}
          <div className="charts-grid">
            {tipoReporte === 'productividad' && (
              <>
                <div className="chart-card glass-effect">
                  <h3>📊 Distribución por Estado</h3>
                  <ResponsiveContainer width="100%" height={300}>
                    <PieChart>
                      <Pie
                        data={Object.entries(data.por_estado || {}).map(([name, value]) => ({ name, value }))}
                        cx="50%"
                        cy="50%"
                        labelLine={false}
                        label={({ name, percent }: any) => `${name}: ${(percent * 100).toFixed(1)}%`}
                        outerRadius={100}
                        dataKey="value"
                      >
                        {Object.entries(data.por_estado || {}).map((_, index) => (
                          <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                </div>

                <div className="chart-card glass-effect">
                  <h3>👥 Productividad por Usuario</h3>
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={data.por_usuario || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis dataKey="nombre" stroke="rgba(255,255,255,0.3)" />
                      <YAxis stroke="rgba(255,255,255,0.3)" />
                      <Tooltip
                        contentStyle={{
                          background: 'rgba(15, 23, 42, 0.9)',
                          border: '1px solid rgba(255,255,255,0.1)',
                          borderRadius: '8px'
                        }}
                      />
                      <Legend />
                      <Bar dataKey="expedientes_creados" fill="#3b82f6" name="Creados" />
                      <Bar dataKey="expedientes_completados" fill="#10b981" name="Completados" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </>
            )}

            {tipoReporte === 'financiero' && data.tendencia_mensual && (
              <>
                <div className="chart-card glass-effect full-width">
                  <h3>📈 Tendencia Financiera Mensual</h3>
                  <ResponsiveContainer width="100%" height={300}>
                    <LineChart data={data.tendencia_mensual || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis dataKey="periodo" stroke="rgba(255,255,255,0.3)" />
                      <YAxis stroke="rgba(255,255,255,0.3)" />
                      <Tooltip
                        contentStyle={{
                          background: 'rgba(15, 23, 42, 0.9)',
                          border: '1px solid rgba(255,255,255,0.1)',
                          borderRadius: '8px'
                        }}
                        formatter={(value: any) => `$${Number(value).toLocaleString()}`}
                      />
                      <Legend />
                      <Line type="monotone" dataKey="total_facturado" stroke="#10b981" name="Facturado" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>

                <div className="chart-card glass-effect">
                  <h3>💰 Resumen Financiero</h3>
                  <div className="financiero-resumen">
                    <div className="resumen-item">
                      <span className="label">Total Facturado</span>
                      <span className="value">${data.resumen?.total_facturado.toLocaleString()}</span>
                    </div>
                    <div className="resumen-item">
                      <span className="label">Cobrado</span>
                      <span className="value success">${data.resumen?.total_cobrado.toLocaleString()}</span>
                    </div>
                    <div className="resumen-item">
                      <span className="label">Pendiente</span>
                      <span className="value warning">${data.resumen?.total_pendiente.toLocaleString()}</span>
                    </div>
                    <div className="resumen-item">
                      <span className="label">Vencidas</span>
                      <span className="value danger">{data.resumen?.cantidad_vencidas}</span>
                    </div>
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default Reportes;
