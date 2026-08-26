import React, { useState, useEffect } from 'react';
import { expedientesApi } from '../../api/expedientes';
import { 
  CheckCircle, 
  Circle, 
  Loader2, 
  AlertCircle,
  GitBranch,
  User,
  Bot,
  FormInput,
  ArrowRight
} from 'lucide-react';
import './WorkflowVisualizer.css';

interface WorkflowVisualizerProps {
  expedienteId: string;
  onStepCompleted?: () => void;
}

const STEP_ICONS: Record<string, any> = {
  human: User,
  auto: Bot,
  decision: GitBranch,
  form: FormInput
};

const STEP_COLORS: Record<string, string> = {
  human: '#3b82f6',
  auto: '#10b981',
  decision: '#f59e0b',
  form: '#8b5cf6'
};

export const WorkflowVisualizer: React.FC<WorkflowVisualizerProps> = ({
  expedienteId,
  onStepCompleted
}) => {
  const [status, setStatus] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [completando, setCompletando] = useState(false);

  useEffect(() => {
    cargarEstado();
  }, [expedienteId]);

  const cargarEstado = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await expedientesApi.obtenerEstadoWorkflow(expedienteId);
      setStatus(data);
    } catch (err) {
      setError('No se pudo cargar el estado del workflow');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleCompletarPaso = async () => {
    setCompletando(true);
    try {
      await expedientesApi.completarPaso(expedienteId);
      await cargarEstado();
      if (onStepCompleted) onStepCompleted();
    } catch (err) {
      console.error('Error al completar paso:', err);
    } finally {
      setCompletando(false);
    }
  };

  if (loading) {
    return (
      <div className="workflow-loading">
        <Loader2 size={24} className="animate-spin" />
        <span>Cargando workflow...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="workflow-error">
        <AlertCircle size={20} />
        <span>{error}</span>
      </div>
    );
  }

  if (!status) {
    return (
      <div className="workflow-legacy">
        <p>📋 Estado del workflow no disponible</p>
      </div>
    );
  }

  const { timeline = [] } = status;
  const isLegacy = status.status === 'LEGACY';

  return (
    <div className="workflow-visualizer">
      {isLegacy && (
        <div className="legacy-banner" style={{ backgroundColor: '#f3f4f6', padding: '8px 12px', borderRadius: '6px', marginBottom: '16px', fontSize: '0.85rem', color: '#4b5563', borderLeft: '4px solid #9ca3af' }}>
          📋 <strong>Modo Clásico:</strong> Este expediente fue creado antes de la implementación del nuevo motor de workflows. Se muestra un progreso aproximado.
        </div>
      )}
      {/* Header con estado */}
      <div className="workflow-header">
        <span className="workflow-status">
          {status.status === 'WAITING' && (
            <span className="status-waiting">⏳ Esperando acción</span>
          )}
          {status.status === 'RUNNING' && (
            <span className="status-running">🔄 En ejecución</span>
          )}
          {status.status === 'COMPLETED' && (
            <span className="status-completed">✅ Completado</span>
          )}
          {status.status === 'FAILED' && (
            <span className="status-failed">❌ Fallido</span>
          )}
        </span>
        <span className="workflow-progress">
          Paso {timeline.filter((s: any) => s.es_completado).length + 1} de {timeline.length}
        </span>
      </div>

      {/* Timeline */}
      <div className="timeline-container">
        {timeline.map((step: any, index: number) => {
          const Icon = STEP_ICONS[step.tipo] || Circle;
          const color = STEP_COLORS[step.tipo] || '#6b7280';
          const isLast = index === timeline.length - 1;

          return (
            <div key={step.id} className="timeline-step-wrapper">
              {/* Nodo */}
              <div 
                className={`timeline-step 
                  ${step.es_actual ? 'step-current' : ''} 
                  ${step.es_completado ? 'step-completed' : ''}
                  ${!step.es_actual && !step.es_completado ? 'step-future' : ''}
                `}
              >
                <div 
                  className="step-marker"
                  style={{ borderColor: step.es_completado ? '#10b981' : color }}
                >
                  {step.es_completado ? (
                    <CheckCircle size={20} className="icon-completed" />
                  ) : step.es_actual ? (
                    <div className="neon-pulse">
                      <div className="pulse-ring"></div>
                      <Icon size={20} style={{ color }} />
                    </div>
                  ) : (
                    <Circle size={20} className="icon-future" />
                  )}
                </div>

                <div className="step-content">
                  <div className="step-info">
                    <span className="step-name">{step.nombre}</span>
                    <span className="step-type" style={{ color }}>
                      {step.tipo}
                    </span>
                    {step.es_completado && (
                      <span className="badge-completado">✓</span>
                    )}
                    {step.es_actual && (
                      <span className="badge-actual neon-text">● Actual</span>
                    )}
                  </div>
                  {step.descripcion && (
                    <p className="step-description">{step.descripcion}</p>
                  )}

                  {/* Ramificaciones para pasos de decisión */}
                  {step.tipo === 'decision' && step.configuracion?.condiciones && (
                    <div className="step-branches">
                      <GitBranch size={14} className="branch-icon" />
                      <div className="branch-list">
                        {step.configuracion.condiciones.map((cond: any, idx: number) => (
                          <span key={idx} className="branch-item">
                            {cond.label || `Rama ${idx + 1}`}
                            <ArrowRight size={12} />
                            {cond.siguiente}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* Conector */}
              {!isLast && (
                <div className={`timeline-connector ${step.es_completado ? 'connector-completed' : ''}`}>
                  <div className="connector-line"></div>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Acción - Solo si está en WAITING */}
      {status.status === 'WAITING' && (
        <div className="workflow-action">
          <button
            className="btn-completar-paso"
            onClick={handleCompletarPaso}
            disabled={completando}
          >
            {completando ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                Completando...
              </>
            ) : (
              '✅ Completar Acción'
            )}
          </button>
        </div>
      )}
    </div>
  );
};
