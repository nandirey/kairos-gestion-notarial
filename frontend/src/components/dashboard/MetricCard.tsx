import React from 'react';
import './MetricCard.css';

interface MetricCardProps {
  title: string;
  value: string | number;
  icon: React.ReactNode;
  description?: string;
  trend?: {
    value: number;
    isPositive: boolean;
  };
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  icon,
  description,
  trend
}) => {
  return (
    <div className="metric-card">
      <div className="metric-card-header">
        <h3 className="metric-title">{title}</h3>
        <div className="metric-icon">{icon}</div>
      </div>
      
      <div className="metric-content">
        <div className="metric-value">{value}</div>
        
        {trend && (
          <div className={`metric-trend ${trend.isPositive ? 'positive' : 'negative'}`}>
            <span className="trend-icon">{trend.isPositive ? '↑' : '↓'}</span>
            <span className="trend-value">{Math.abs(trend.value)}%</span>
            <span className="trend-label">vs periodo anterior</span>
          </div>
        )}
        
        {description && !trend && (
          <div className="metric-description">{description}</div>
        )}
      </div>
    </div>
  );
};
