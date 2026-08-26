import React, { useState, useEffect } from 'react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer,
  PieChart, Pie, Cell, LineChart, Line, AreaChart, Area
} from 'recharts';
import { 
  FileText, CheckSquare, Clock, Download, Loader2, AlertCircle
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { getDashboardMetrics } from '../api/dashboard';
import type { DashboardMetrics } from '../api/dashboard';
import { MetricCard } from '../components/dashboard/MetricCard';
import { ActivityTimeline } from '../components/dashboard/ActivityTimeline';
import { DateFilter } from '../components/dashboard/DateFilter';
import { TareasWidget } from '../components/dashboard/TareasWidget';
import { WidgetConfigurator } from '../components/dashboard/WidgetConfigurator';
import type { WidgetConfig } from '../components/dashboard/WidgetConfigurator';
import './Dashboard.css';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899'];

export const Dashboard: React.FC = () => {
  const { user } = useAuth();
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [periodo, setPeriodo] = useState<string>('30d');
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const [widgetConfig, setWidgetConfig] = useState<WidgetConfig[]>(() => {
    const saved = localStorage.getItem('dashboard_widgets');
    if (saved) {
      try {
        return JSON.parse(saved);
      } catch (e) {
        console.error("Error parsing widget config", e);
      }
    }
    return [
      { id: 'kpis', label: 'KPIs Principales', visible: true },
      { id: 'expedientes_estado', label: 'Expedientes por Estado', visible: true },
      { id: 'tareas_prioridad', label: 'Tareas por Prioridad', visible: true },
      { id: 'ingresos_tendencia', label: 'Tendencia de Ingresos', visible: true },
      { id: 'actividad_reciente', label: 'Actividad Reciente', visible: true },
      { id: 'tendencia_apertura', label: 'Apertura de Expedientes (Tendencia)', visible: true },
      { id: 'workflow_metrics', label: 'Rendimiento de Workflows (Analytics)', visible: true },
    ];
  });

  const saveWidgetConfig = (newConfig: WidgetConfig[]) => {
    setWidgetConfig(newConfig);
    localStorage.setItem('dashboard_widgets', JSON.stringify(newConfig));
  };

  const visibleWidgets = widgetConfig.filter(w => w.visible);

  useEffect(() => {
    fetchMetrics();
  }, [periodo]);

  const fetchMetrics = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await getDashboardMetrics(periodo);
      setMetrics(data);
    } catch (err) {
      console.error("Error fetching metrics:", err);
      setError("No se pudieron cargar las métricas del dashboard.");
    } finally {
      setLoading(false);
    }
  };

  const handleExportCSV = async () => {
    try {
      const token = localStorage.getItem('token');
      // Forzar formato excel si es requerido, o csv
      const formato = "excel"; 
      
      const response = await fetch(`${import.meta.env.VITE_API_URL}/api/v1/dashboard/export?periodo=${periodo}&formato=${formato}`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      if (!response.ok) throw new Error('Error al exportar');
      
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `dashboard_export_${periodo}_${new Date().toISOString().split('T')[0]}.${formato === 'excel' ? 'xlsx' : 'csv'}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error("Error al exportar:", err);
      alert("Hubo un error al exportar los datos.");
    }
  };

  // Convert objects to array for Recharts
  const formatPieData = (dataObj: Record<string, number>) => {
    return Object.entries(dataObj).map(([name, value]) => ({ name, value }));
  };

  if (loading && !metrics) {
    return (
      <div className="dashboard-loading">
        <Loader2 className="spinner" size={48} />
        <p>Cargando métricas del sistema...</p>
      </div>
    );
  }

  if (error && !metrics) {
    return (
      <div className="dashboard-error">
        <AlertCircle size={48} />
        <h2>Error al cargar el Dashboard</h2>
        <p>{error}</p>
        <button onClick={fetchMetrics} className="btn-primary">Reintentar</button>
      </div>
    );
  }

  if (!metrics) return null;

  const expedientesPorTipo = formatPieData(metrics.expedientes.por_tipo);
  const tareasPorPrioridad = formatPieData(metrics.tareas.por_prioridad);

  return (
    <div className="dashboard-container">
      <div className="dashboard-header">
        <div>
          <h1 className="dashboard-title">KAIROS Executive Dashboard</h1>
          <p className="dashboard-subtitle">
            Hola, {user?.nombre || user?.email}. Aquí tienes un resumen de la actividad reciente.
          </p>
        </div>
        
        <div className="dashboard-actions" style={{display: 'flex', gap: '0.75rem', alignItems: 'center'}}>
          <DateFilter currentFilter={periodo} onFilterChange={setPeriodo} />
          <WidgetConfigurator widgets={widgetConfig} onSave={saveWidgetConfig} />
          <button className="btn-secondary export-btn" onClick={handleExportCSV}>
            <Download size={18} />
            <span>Exportar</span>
          </button>
        </div>
      </div>

      {loading && <div className="dashboard-updating"><Loader2 className="spinner" size={16} /> Actualizando datos...</div>}

      {visibleWidgets.some(w => w.id === 'kpis') && (
        <div className="metrics-grid">
          <MetricCard
            title="Expedientes Activos"
            value={metrics.expedientes.activos}
            icon={<FileText size={24} />}
            description={`De un total de ${metrics.expedientes.total} expedientes`}
          />
          <MetricCard
            title="Tasa de Finalización"
            value={`${metrics.expedientes.tasa_completado}%`}
            icon={<CheckSquare size={24} />}
            description={`${metrics.expedientes.completados} expedientes completados`}
          />
          <MetricCard
            title="Tareas Pendientes"
            value={metrics.tareas.pendientes}
            icon={<Clock size={24} />}
            description={`Total de tareas: ${metrics.tareas.total}`}
          />
          {metrics.financiero && metrics.financiero.total_ingresos !== undefined && (
            <MetricCard
              title="Ingresos Totales"
              value={`$${metrics.financiero.total_ingresos.toLocaleString()}`}
              icon={<CheckSquare size={24} className="text-success" />}
              description={`De ${metrics.financiero.total_facturas || 0} facturas emitidas`}
            />
          )}
        </div>
      )}

      <div className="charts-container">
        {visibleWidgets.some(w => w.id === 'tendencia_apertura') && (
          <div className="chart-card wide">
            <h3 className="chart-title">Apertura de Expedientes (Tendencia)</h3>
            <div className="chart-wrapper">
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={metrics.expedientes.tendencia} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="fecha" tick={{fontSize: 12}} tickFormatter={(tick: any) => {
                    const d = new Date(String(tick));
                    return `${d.getDate()}/${d.getMonth()+1}`;
                  }}/>
                  <YAxis allowDecimals={false} />
                  <RechartsTooltip 
                    labelFormatter={(label: any) => new Date(String(label)).toLocaleDateString()}
                    formatter={(value) => [value, 'Expedientes']}
                  />
                  <Line type="monotone" dataKey="cantidad" stroke="#3b82f6" strokeWidth={3} activeDot={{ r: 8 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {visibleWidgets.some(w => w.id === 'workflow_metrics') && metrics.workflow_metrics && metrics.workflow_metrics.length > 0 && (
          <div className="chart-card wide glass-effect">
            <h3 className="chart-title">Rendimiento de Workflows (Tiempos Promedio)</h3>
            <div className="chart-wrapper">
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={metrics.workflow_metrics} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="workflow_type" />
                  <YAxis 
                    allowDecimals={false} 
                    tickFormatter={(v) => `${(v/3600).toFixed(1)}h`} 
                    label={{ value: 'Horas', angle: -90, position: 'insideLeft', style: { textAnchor: 'middle' } }}
                  />
                  <RechartsTooltip 
                    formatter={(value: any, name: string) => {
                      if (name === 'avg_duration_seconds') {
                        const hours = Math.floor(value / 3600);
                        const mins = Math.floor((value % 3600) / 60);
                        return [`${hours}h ${mins}m`, 'Tiempo Promedio'];
                      }
                      return [value, name];
                    }}
                  />
                  <Bar dataKey="avg_duration_seconds" name="avg_duration_seconds" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}


        {visibleWidgets.some(w => w.id === 'ingresos_tendencia') && metrics.financiero?.tendencia && (
          <div className="chart-card wide glass-effect">
            <h3 className="chart-title">Tendencia de Ingresos</h3>
            <div className="chart-wrapper">
              <ResponsiveContainer width="100%" height={300}>
                <AreaChart data={metrics.financiero.tendencia} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,0,0,0.05)" vertical={false} />
                  <XAxis dataKey="mes" stroke="#888" tick={{fontSize: 12}} />
                  <YAxis stroke="#888" tickFormatter={(v) => `$${v/1000}k`} />
                  <RechartsTooltip
                    formatter={(value: any) => [`$${Number(value).toLocaleString()}`, 'Ingresos']}
                    labelStyle={{ color: '#333' }}
                  />
                  <defs>
                    <linearGradient id="colorIngresos" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#10b981" stopOpacity={0.8}/>
                      <stop offset="95%" stopColor="#10b981" stopOpacity={0.1}/>
                    </linearGradient>
                  </defs>
                  <Area
                    type="monotone"
                    dataKey="ingresos"
                    stroke="#10b981"
                    fill="url(#colorIngresos)"
                    strokeWidth={2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {visibleWidgets.some(w => w.id === 'expedientes_estado') && (
          <div className="chart-card">
            <h3 className="chart-title">Expedientes por Tipo</h3>
            <div className="chart-wrapper">
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={expedientesPorTipo}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    fill="#8884d8"
                    paddingAngle={5}
                    dataKey="value"
                    label={({name, percent}) => `${name} ${((percent || 0) * 100).toFixed(0)}%`}
                  >
                    {expedientesPorTipo.map((_entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <RechartsTooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {visibleWidgets.some(w => w.id === 'tareas_prioridad') && (
          <div className="chart-card">
            <h3 className="chart-title">Tareas por Prioridad</h3>
            <div className="chart-wrapper">
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={tareasPorPrioridad} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="name" />
                  <YAxis allowDecimals={false} />
                  <RechartsTooltip />
                  <Bar dataKey="value" name="Cantidad" radius={[4, 4, 0, 0]}>
                    {tareasPorPrioridad.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={
                        entry.name.toLowerCase() === 'alta' || entry.name.toLowerCase() === 'urgente' ? '#ef4444' : 
                        entry.name.toLowerCase() === 'media' ? '#f59e0b' : '#10b981'
                      } />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </div>

      <div className="dashboard-bottom-grid" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(350px, 1fr))', gap: '1.5rem', marginTop: '1.5rem' }}>
        {visibleWidgets.some(w => w.id === 'actividad_reciente') && (
          <div className="activity-section">
            <h3 className="section-title">Actividad Reciente</h3>
            <ActivityTimeline activities={metrics.actividad_reciente} />
          </div>
        )}
        
        {visibleWidgets.some(w => w.id === 'tareas_prioridad') && (
          <div className="widget-section">
            <TareasWidget />
          </div>
        )}
      </div>
    </div>
  );
};


