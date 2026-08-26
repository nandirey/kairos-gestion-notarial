import React, { useState, useEffect } from 'react';
import { 
  UserPlus, 
  Users, 
  CheckCircle, 
  Clock, 
  AlertCircle,
  Check
} from 'lucide-react';
import { expedientesApi } from '../../api/expedientes';
import { profesionalesAPI } from '../../api/profesionales';
import { useAuth } from '../../hooks/useAuth';
import './AsignacionProfesional.css';

interface AsignacionProfesionalProps {
  expedienteId: string;
  responsableActual?: string | null;
  onAsignado?: () => void;
}

export const AsignacionProfesional: React.FC<AsignacionProfesionalProps> = ({
  expedienteId,
  responsableActual,
  onAsignado
}) => {
  const { user } = useAuth();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [showProfesionales, setShowProfesionales] = useState(false);
  const [profesionales, setProfesionales] = useState<any[]>([]);

  const rol = user?.rol?.toLowerCase() || '';
  const esProfesional = rol === 'notario' || rol === 'administrador';
  const esAdmin = rol === 'administrador' || rol === 'gerente';

  useEffect(() => {
    if (showProfesionales) {
      cargarProfesionalesDisponibles();
    }
  }, [showProfesionales]);

  const cargarProfesionalesDisponibles = async () => {
    try {
      const data = await profesionalesAPI.obtenerDisponibles();
      // data: ProfesionalResponse[]
      // Fetch carga for each if needed, but 'obtenerDisponibles' might not return `expedientes_activos` directly unless we added it or we fetch `/carga`.
      // Actually, wait, let's just fetch them and map what we need. For now:
      setProfesionales(data);
    } catch (err) {
      console.error('Error cargando profesionales', err);
    }
  };

  const handleAsignar = async (responsableId?: string) => {
    setLoading(true);
    setError(null);
    setSuccess(false);
    
    try {
      const payload: any = {};
      if (responsableId) {
        payload.responsable_id = responsableId;
      }
      
      await expedientesApi.asignar(expedienteId, payload);
      setSuccess(true);
      if (onAsignado) onAsignado();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Error al asignar el profesional');
      console.error('Error al asignar:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleAutoAsignar = () => {
    if (esProfesional && user?.id_usuario) {
      handleAsignar(user.id_usuario);
    }
  };

  // Si tiene responsable asignado
  if (responsableActual && responsableActual !== 'Sin asignar') {
    return (
      <div className="asignacion-card glass-effect">
        <div className="asignacion-header">
          <div className="header-left">
            <CheckCircle size={20} className="icon-success" />
            <span className="asignacion-title">Profesional a Cargo</span>
          </div>
          <span className="status-badge status-asignado">Asignado</span>
        </div>
        <div className="asignacion-content">
          <div className="profesional-card">
            <div className="profesional-avatar">
              {responsableActual.charAt(0)}
            </div>
            <div className="profesional-info">
              <span className="profesional-nombre">{responsableActual}</span>
              <span className="profesional-rol">Notario</span>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Sin responsable asignado
  return (
    <div className="asignacion-card glass-effect">
      <div className="asignacion-header">
        <div className="header-left">
          <Clock size={20} className="icon-pending" />
          <span className="asignacion-title">Sin Profesional Asignado</span>
        </div>
        <span className="status-badge status-pendiente">Pendiente</span>
      </div>

      <div className="asignacion-content">
        <p className="asignacion-message">
          Este expediente no tiene un profesional a cargo.
          {esProfesional && ' Puedes asignártelo a ti mismo.'}
        </p>

        {error && (
          <div className="asignacion-error">
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        )}

        {success && (
          <div className="asignacion-success">
            <Check size={16} />
            <span>¡Profesional asignado exitosamente!</span>
          </div>
        )}

        <div className="asignacion-actions">
          {esProfesional && (
            <button 
              className="btn-auto-asignar"
              onClick={handleAutoAsignar}
              disabled={loading}
            >
              <UserPlus size={18} />
              {loading ? 'Asignando...' : 'Asignarme a mí'}
            </button>
          )}

          {esAdmin && (
            <button 
              className="btn-select-profesional"
              onClick={() => setShowProfesionales(!showProfesionales)}
              disabled={loading}
            >
              <Users size={18} />
              Asignar otro profesional
            </button>
          )}
        </div>

        {showProfesionales && (
          <div className="profesionales-lista">
            <h4>Seleccionar Profesional</h4>
            <div className="profesionales-grid">
              {profesionales.length === 0 ? (
                <span className="option-carga">Cargando profesionales...</span>
              ) : (
                profesionales.map((prof: any) => (
                  <div 
                    key={prof.id_usuario}
                    className="profesional-option"
                    onClick={() => handleAsignar(prof.id_usuario)}
                  >
                    <div className="option-avatar">
                      {prof.usuario?.nombre?.charAt(0) || 'P'}
                    </div>
                    <div className="option-info">
                      <span className="option-nombre">{prof.usuario?.nombre} {prof.usuario?.apellido}</span>
                      <span className="option-carga">
                        Matrícula: {prof.matricula}
                      </span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
