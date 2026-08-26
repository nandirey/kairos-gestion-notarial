import React from 'react';
import { Clock, CheckCircle, AlertCircle, Play, TrendingUp } from 'lucide-react';
import './TareaStats.css';

interface TareaStatsProps {
  stats: {
    total: number;
    pendientes: number;
    en_progreso: number;
    completadas: number;
    vencidas: number;
    por_prioridad: Record<string, number>;
    tasa_completado: number;
  };
}

export const TareaStats: React.FC<TareaStatsProps> = ({ stats }) => {
  const items = [
    { label: 'Pendientes', value: stats.pendientes, icon: Clock, color: '#f59e0b' },
    { label: 'En Progreso', value: stats.en_progreso, icon: Play, color: '#3b82f6' },
    { label: 'Vencidas', value: stats.vencidas, icon: AlertCircle, color: '#ef4444' },
    { label: 'Completadas', value: stats.completadas, icon: CheckCircle, color: '#10b981' },
  ];

  return (
    <div className="tarea-stats-grid">
      {items.map((item) => (
        <div key={item.label} className="stat-card glass-effect">
          <div className="stat-header">
            <span className="stat-label">{item.label}</span>
            <item.icon size={20} style={{ color: item.color }} />
          </div>
          <div className="stat-value">{item.value}</div>
        </div>
      ))}
      <div className="stat-card glass-effect stat-tasa">
        <div className="stat-header">
          <span className="stat-label">Tasa de Completado</span>
          <TrendingUp size={20} className="icon-success" />
        </div>
        <div className="stat-value">{stats.tasa_completado}%</div>
        <div className="stat-progress">
          <div 
            className="progress-fill" 
            style={{ width: `${stats.tasa_completado}%` }}
          />
        </div>
      </div>
    </div>
  );
};
