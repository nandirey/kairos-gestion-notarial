import { useState, useEffect } from 'react';
import { Search, Filter, Plus, Archive } from 'lucide-react';
import { useExpedientes } from '../hooks/useExpedientes';
import { ExpedienteTable } from './ExpedienteTable';
import { useNavigate } from 'react-router-dom';
import './Expedientes.css';

export const Expedientes = () => {
  const { expedientes, loading, refetch } = useExpedientes();
  const [incluirCancelados, setIncluirCancelados] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    refetch(incluirCancelados);
  }, [incluirCancelados]);

  return (
    <div className="expedientes-container">
      <div className="page-header">
        <div>
          <h1>Expedientes</h1>
          <p className="text-muted">Gestiona los expedientes y su estado en los workflows</p>
        </div>
        <button className="btn-primary" onClick={() => navigate('/expedientes/nuevo')}>
          <Plus size={20} />
          <span>Nuevo Expediente</span>
        </button>
      </div>

      <div className="filters-bar glass-panel">
        <div className="search-input">
          <Search size={20} className="text-muted" />
          <input type="text" placeholder="Buscar por carátula, cliente o ID..." />
        </div>
        
        <button 
          className={`btn-secondary ${incluirCancelados ? 'active' : ''}`}
          onClick={() => setIncluirCancelados(!incluirCancelados)}
          style={incluirCancelados ? { backgroundColor: '#f3f4f6', borderColor: '#d1d5db' } : {}}
        >
          <Archive size={20} />
          <span>{incluirCancelados ? 'Ocultar Cancelados' : 'Histórico'}</span>
        </button>
        <button className="btn-secondary">
          <Filter size={20} />
          <span>Filtros</span>
        </button>
      </div>

      <div className="table-container glass-panel">
        {loading ? (
          <div className="loading-state">
            <div className="spinner"></div>
            <p>Cargando expedientes...</p>
          </div>
        ) : (
          <ExpedienteTable expedientes={expedientes} />
        )}
      </div>
    </div>
  );
};
