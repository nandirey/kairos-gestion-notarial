import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { useExpedientes } from '../hooks/useExpedientes';
import { tareasApi } from '../api/tareas';
import type { Tarea } from '../components/tareas/TaskList';
import { documentosApi } from '../api/documentos';
import type { Documento } from '../api/documentos';
import { WorkflowVisualizer } from '../components/expedientes/WorkflowVisualizer';
import { TaskList } from '../components/tareas/TaskList';
import { DocumentList } from '../components/documentos/DocumentList';
import { FacturaModal } from '../components/Finance/FacturaModal';
import { ValidacionDocumental } from '../components/documentos/ValidacionDocumental';
import { AsignacionProfesional } from '../components/expedientes/AsignacionProfesional';
import { CancelarExpediente } from '../components/expedientes/CancelarExpediente';
import { AlertCircle } from 'lucide-react';
import './ExpedienteDetail.css';

export const ExpedienteDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { obtenerExpediente } = useExpedientes();
  const [expediente, setExpediente] = useState<any>(null);
  const [tareas, setTareas] = useState<Tarea[]>([]);
  const [documentos, setDocumentos] = useState<Documento[]>([]);
  const [loading, setLoading] = useState(true);
  const [docRefreshTrigger, setDocRefreshTrigger] = useState(0);
  const [showFacturaModal, setShowFacturaModal] = useState(false);

  useEffect(() => {
    if (id) {
      cargarDatos(id);
    }
  }, [id]);

  const cargarDatos = async (expedienteId: string) => {
    setLoading(true);
    try {
      // Cargar expediente
      const expData = await obtenerExpediente(expedienteId);
      setExpediente(expData);

      // Cargar tareas 
      try {
        const tareasData = await tareasApi.listarPorExpediente(expedienteId);
        setTareas(tareasData.items || []);
      } catch (e: any) {
        console.error("Error cargando tareas:", e.response?.data || e.message);
      }

      // Cargar documentos
      try {
        const docsData = await documentosApi.listarPorExpediente(expedienteId);
        setDocumentos(docsData.items || []);
      } catch (e: any) {
        console.error("Error cargando documentos:", e.response?.data || e.message);
      }
    } catch (error) {
      console.error('Error cargando datos:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCompletarTarea = async (tareaId: string) => {
    try {
      await tareasApi.completar(tareaId);
      if (id) {
        const tareasData = await tareasApi.listarPorExpediente(id);
        setTareas(tareasData.items || []);
      }
    } catch (e: any) {
      console.error("Error al completar tarea:", e.response?.data || e.message);
    }
  };

  const handleSubirDocumento = async (file: File) => {
    if (!id) return;
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('id_tipo_doc', '00000000-0000-0000-0000-000000000000'); // Mock uuid temporal
      await documentosApi.subir(id, formData);
      const docsData = await documentosApi.listarPorExpediente(id);
      setDocumentos(docsData.items || []);
      setDocRefreshTrigger(prev => prev + 1);
    } catch (e: any) {
      console.error("Error al subir documento:", e.response?.data || e.message);
    }
  };

  if (loading) return (
      <div className="loading-state">
        <div className="spinner"></div>
        <p>Cargando detalle del expediente...</p>
      </div>
  );

  if (!expediente) return <div>Expediente no encontrado</div>;

  const estaCancelado = expediente?.estado === 'CANCELADO';

  return (
    <div className="detail-container">
      <div className="detail-header">
        <button className="btn-back" onClick={() => navigate('/expedientes')}>
          <ArrowLeft size={20} />
          <span>Volver</span>
        </button>
        <div className="header-actions" style={{ display: 'flex', gap: '0.5rem' }}>
          {!estaCancelado && (
            <CancelarExpediente 
              expedienteId={id!} 
              onCancelado={() => {
                navigate('/expedientes');
              }} 
            />
          )}
          <button className="btn-secondary" onClick={() => setShowFacturaModal(true)}>
            Emitir Factura
          </button>
          <button className="btn-primary">
            Avanzar Estado
          </button>
        </div>
      </div>

      {estaCancelado && (
        <div className="banner-cancelado glass-effect" style={{ marginBottom: '20px' }}>
          <AlertCircle size={24} className="icon-cancelado" />
          <div className="banner-content">
            <h4>⚠️ Expediente Cancelado</h4>
            <p>
              Cancelado el {new Date(expediente.fecha_cierre).toLocaleDateString('es-UY')}
              {expediente.id_usuario_cancelador && ` por un usuario`}
            </p>
            <p className="motivo"><strong>Motivo:</strong> {expediente.motivo_cancelacion}</p>
          </div>
        </div>
      )}

      <div className={`detail-grid ${estaCancelado ? 'bloqueado' : ''}`}>
        {/* Columna Izquierda: Info, Tareas, Docs */}
        <div className="left-panel">
          <div className="info-card glass-panel">
            <div className="card-header">
              <h2>{expediente.caratula}</h2>
              <span className="status-badge status-warning">{expediente.estado_actual}</span>
            </div>
            
            <div className="info-grid">
              <div className="info-item">
                <span className="info-label">ID Expediente</span>
                <span className="info-value font-mono">{expediente.codigo_exp}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Cliente Principal</span>
                <span className="info-value">{expediente.cliente}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Tipo de Trámite</span>
                <span className="info-value">{expediente.tipo}</span>
              </div>
            </div>
          </div>

          <div className="mt-4">
            <AsignacionProfesional 
              expedienteId={id!} 
              responsableActual={expediente.asignado_a} 
              onAsignado={() => cargarDatos(id!)}
            />
          </div>

          <div className="mt-4">
            <ValidacionDocumental 
              expedienteId={id!} 
              refreshTrigger={docRefreshTrigger}
              onValidar={() => {
                // Focus en subir documento
                document.querySelector('.upload-btn')?.scrollIntoView({ behavior: 'smooth' });
              }}
            />
          </div>

          <div className="tasks-card glass-panel mt-4">
            <div className="card-header">
              <h3>Tareas Pendientes</h3>
            </div>
            <TaskList 
              tareas={tareas} 
              onCompletar={handleCompletarTarea}
            />
          </div>

          <div className="tasks-card glass-panel mt-4">
            <div className="card-header">
              <h3>Documentos</h3>
            </div>
            <DocumentList 
              documentos={documentos}
              onSubir={handleSubirDocumento}
            />
          </div>
        </div>

        {/* Columna Derecha: Workflow */}
        <div className="right-panel">
          <div className="workflow-card glass-panel">
            <div className="section-header">
              <h3>Estado del Trámite</h3>
            </div>
            <WorkflowVisualizer expedienteId={id!} onStepCompleted={() => cargarDatos(id!)} />
          </div>
        </div>
      </div>

      {showFacturaModal && (
        <FacturaModal
          expedienteId={id!}
          onClose={() => setShowFacturaModal(false)}
          onSuccess={() => {
            // Refrescar o mostrar algo, por ahora con el toast ya alcanza.
          }}
        />
      )}
    </div>
  );
};
