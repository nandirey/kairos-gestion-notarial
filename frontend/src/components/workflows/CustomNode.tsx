import React from 'react';
import { Handle, Position } from '@xyflow/react';
import { User, Bot, GitBranch, FormInput, AlertCircle } from 'lucide-react';

const ICON_MAP: Record<string, any> = {
  human: User,
  auto: Bot,
  decision: GitBranch,
  form: FormInput,
};

const COLOR_MAP: Record<string, string> = {
  human: '#3b82f6',
  auto: '#10b981',
  decision: '#f59e0b',
  form: '#8b5cf6',
};

const TYPE_LABELS: Record<string, string> = {
  human: 'Humano',
  auto: 'Auto',
  decision: 'Decisión',
  form: 'Formulario',
};

interface CustomNodeProps {
  data: {
    label: string;
    tipo: string;
    descripcion?: string;
    selected?: boolean;
    hasIssues?: boolean;
    onSelect?: () => void;
  };
}

export const CustomNode: React.FC<CustomNodeProps> = ({ data }) => {
  const Icon = ICON_MAP[data.tipo] || User;
  const color = COLOR_MAP[data.tipo] || '#6b7280';

  return (
    <div
      className={`custom-node ${data.selected ? 'selected' : ''}`}
      onClick={data.onSelect}
      style={{ 
        borderColor: data.selected ? color : '#334155',
        borderWidth: '2px',
        borderStyle: 'solid',
        borderRadius: '8px',
        background: '#1e293b',
        minWidth: '200px',
        boxShadow: data.selected ? `0 0 0 2px ${color}40` : '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
        overflow: 'hidden'
      }}
    >
      <div className="custom-node-header" style={{ 
        background: `${color}15`,
        padding: '10px 12px',
        display: 'flex',
        alignItems: 'center',
        gap: '8px',
        borderBottom: '1px solid #334155'
      }}>
        <div className="node-icon" style={{ color, display: 'flex' }}>
          <Icon size={16} />
        </div>
        <span className="node-label" style={{ 
          color: '#f8fafc',
          fontWeight: '500',
          fontSize: '14px',
          flex: 1
        }}>
          {data.label || 'Sin nombre'}
        </span>
        {data.hasIssues && (
          <AlertCircle size={14} style={{ color: '#ef4444' }} />
        )}
      </div>
      {data.descripcion && (
        <div className="custom-node-body" style={{ padding: '10px 12px' }}>
          <span className="node-desc" style={{
            color: '#94a3b8',
            fontSize: '12px',
            lineHeight: '1.4',
            display: 'block'
          }}>
            {data.descripcion}
          </span>
        </div>
      )}
      <div className="custom-node-footer" style={{
        padding: '6px 12px',
        borderTop: '1px solid #334155',
        background: 'rgba(0,0,0,0.2)'
      }}>
        <span className="node-type" style={{ 
          color,
          fontSize: '11px',
          textTransform: 'uppercase',
          letterSpacing: '0.05em',
          fontWeight: '600'
        }}>
          {TYPE_LABELS[data.tipo] || data.tipo}
        </span>
      </div>

      <Handle
        type="target"
        position={Position.Top}
        style={{ width: '10px', height: '10px', background: color, border: '2px solid #1e293b' }}
      />
      <Handle
        type="source"
        position={Position.Bottom}
        style={{ width: '10px', height: '10px', background: color, border: '2px solid #1e293b' }}
      />
    </div>
  );
};
