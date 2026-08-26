import type { Expediente } from '../api/expedientes';
import { ChevronRight } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

interface Props {
  expedientes: Expediente[];
}

export const ExpedienteTable = ({ expedientes }: Props) => {
  const navigate = useNavigate();

  if (expedientes.length === 0) {
    return (
      <div className="empty-state">
        <p className="text-muted">No se encontraron expedientes.</p>
      </div>
    );
  }

  const getStatusClass = (estado: string) => {
    switch(estado) {
      case 'Revisión Documental': return 'status-warning';
      case 'Inscripción': return 'status-info';
      case 'Firma': return 'status-success';
      default: return 'status-default';
    }
  };

  return (
    <table className="data-table">
      <thead>
        <tr>
          <th>ID</th>
          <th>Carátula</th>
          <th>Cliente</th>
          <th>Estado Actual</th>
          <th>Progreso</th>
          <th>Fecha</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        {expedientes.map((exp) => (
          <tr 
            key={exp.id_expediente} 
            className="table-row"
            onClick={() => navigate(`/expedientes/${exp.id_expediente}`)}
          >
            <td className="font-mono text-muted">{exp.codigo_exp}</td>
            <td className="font-medium">{exp.caratula}</td>
            <td>{exp.cliente}</td>
            <td>
              <span className={`status-badge ${getStatusClass(exp.estado_actual)}`}>
                {exp.estado_actual}
              </span>
            </td>
            <td>
              <div className="progress-bar-container">
                <div 
                  className="progress-bar-fill" 
                  style={{ width: `${exp.progreso}%`, background: 'var(--primary-500)' }}
                />
              </div>
              <span className="text-xs text-muted mt-1 inline-block">{exp.progreso}%</span>
            </td>
            <td className="text-muted">{exp.fecha_creacion}</td>
            <td className="actions-cell">
              <button className="icon-btn-small">
                <ChevronRight size={18} />
              </button>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
};
