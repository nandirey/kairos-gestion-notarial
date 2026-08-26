import React, { useState, useEffect } from 'react';
import { profesionalesAPI } from '../api/profesionales';
import type { ProfesionalResponse } from '../api/profesionales';
import ProfesionalModal from '../components/profesionales/ProfesionalModal';
import './Profesionales.css';

const Profesionales: React.FC = () => {
    const [profesionales, setProfesionales] = useState<ProfesionalResponse[]>([]);
    const [loading, setLoading] = useState(false);
    const [searchTerm, setSearchTerm] = useState('');
    const [estadoFilter, setEstadoFilter] = useState('activo');
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [selectedProfesionalId, setSelectedProfesionalId] = useState<string | undefined>();

    const cargarProfesionales = async () => {
        setLoading(true);
        try {
            const data = await profesionalesAPI.listar({
                search: searchTerm,
                estado: estadoFilter || undefined
            });
            setProfesionales(data.items);
        } catch (error) {
            console.error('Error cargando profesionales', error);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        cargarProfesionales();
    }, [searchTerm, estadoFilter]);

    const handleOpenModal = (id?: string) => {
        setSelectedProfesionalId(id);
        setIsModalOpen(true);
    };

    const handleCloseModal = () => {
        setIsModalOpen(false);
        setSelectedProfesionalId(undefined);
    };

    const handleSave = () => {
        cargarProfesionales();
    };

    return (
        <div className="profesionales-page">
            <div className="profesionales-header">
                <h1>Gestión de Profesionales</h1>
                <button className="btn-primary" onClick={() => handleOpenModal()}>
                    + Nuevo Profesional
                </button>
            </div>

            <div className="profesionales-filters">
                <input
                    type="text"
                    className="search-input"
                    placeholder="Buscar por nombre, matrícula o RUC..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                />
                <select
                    className="filter-select"
                    value={estadoFilter}
                    onChange={(e) => setEstadoFilter(e.target.value)}
                >
                    <option value="">Todos los estados</option>
                    <option value="activo">Activos</option>
                    <option value="inactivo">Inactivos</option>
                    <option value="vacaciones">Vacaciones</option>
                    <option value="licencia">Licencia</option>
                </select>
            </div>

            {loading ? (
                <p>Cargando profesionales...</p>
            ) : (
                <div className="profesionales-grid">
                    {profesionales.map(profesional => (
                        <div key={profesional.id_profesional} className="profesional-card">
                            <div className="profesional-card-header">
                                <h3>{profesional.usuario?.nombre} {profesional.usuario?.apellido}</h3>
                                <span className={`status-badge ${profesional.estado}`}>
                                    {profesional.estado}
                                </span>
                            </div>
                            <div className="profesional-info">
                                <p><strong>Email:</strong> {profesional.usuario?.email}</p>
                                <p><strong>Matrícula:</strong> {profesional.matricula}</p>
                                <p><strong>Especialidad:</strong> <span style={{textTransform: 'capitalize'}}>{profesional.especialidad}</span></p>
                                <p><strong>RUC:</strong> {profesional.ruc || 'No registrado'}</p>
                            </div>
                            <div className="profesional-card-footer">
                                <button
                                    className="btn-icon"
                                    onClick={() => handleOpenModal(profesional.id_profesional)}
                                    title="Editar profesional"
                                >
                                    ✏️
                                </button>
                            </div>
                        </div>
                    ))}
                    {profesionales.length === 0 && (
                        <p style={{ gridColumn: '1 / -1', textAlign: 'center', color: '#666' }}>
                            No se encontraron profesionales con los filtros actuales.
                        </p>
                    )}
                </div>
            )}

            <ProfesionalModal
                isOpen={isModalOpen}
                onClose={handleCloseModal}
                onSave={handleSave}
                profesionalId={selectedProfesionalId}
            />
        </div>
    );
};

export default Profesionales;
