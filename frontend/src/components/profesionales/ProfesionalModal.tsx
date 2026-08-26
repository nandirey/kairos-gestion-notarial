import React, { useState, useEffect } from 'react';
import './ProfesionalModal.css';
import { profesionalesAPI } from '../../api/profesionales';
import type { ProfesionalCreate } from '../../api/profesionales';
import { usuariosApi } from '../../api/usuarios';
import type { Usuario } from '../../api/usuarios';

interface ProfesionalModalProps {
    isOpen: boolean;
    onClose: () => void;
    onSave: () => void;
    profesionalId?: string; // Si se provee, es edición
}

const ProfesionalModal: React.FC<ProfesionalModalProps> = ({ isOpen, onClose, onSave, profesionalId }) => {
    const [usuarios, setUsuarios] = useState<Usuario[]>([]);
    const [loading, setLoading] = useState(false);
    const [formData, setFormData] = useState<Partial<ProfesionalCreate>>({
        id_usuario: '',
        matricula: '',
        especialidad: 'general',
        ruc: '',
        estado: 'activo',
        carga_maxima: 15
    });

    useEffect(() => {
        if (isOpen) {
            cargarUsuarios();
            if (profesionalId) {
                cargarProfesional();
            } else {
                setFormData({
                    id_usuario: '',
                    matricula: '',
                    especialidad: 'general',
                    ruc: '',
                    estado: 'activo',
                    carga_maxima: 15
                });
            }
        }
    }, [isOpen, profesionalId]);

    const cargarUsuarios = async () => {
        try {
            const data = await usuariosApi.listar();
            // Filtrar para obtener usuarios que idealmente no son profesionales aún
            setUsuarios(data);
        } catch (error) {
            console.error("Error cargando usuarios", error);
        }
    };

    const cargarProfesional = async () => {
        if (!profesionalId) return;
        try {
            setLoading(true);
            const data = await profesionalesAPI.obtener(profesionalId);
            setFormData({
                id_usuario: data.id_usuario,
                matricula: data.matricula,
                especialidad: data.especialidad,
                ruc: data.ruc || '',
                estado: data.estado || 'activo',
                carga_maxima: data.carga_maxima || 15
            });
        } catch (error) {
            console.error("Error cargando profesional", error);
        } finally {
            setLoading(false);
        }
    };

    const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
        const { name, value } = e.target;
        setFormData(prev => ({
            ...prev,
            [name]: name === 'carga_maxima' ? parseInt(value) || 0 : value
        }));
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            if (profesionalId) {
                await profesionalesAPI.actualizar(profesionalId, formData);
            } else {
                await profesionalesAPI.crear(formData as ProfesionalCreate);
            }
            onSave();
            onClose();
        } catch (error) {
            console.error("Error guardando profesional", error);
            alert("Error al guardar el profesional. Verifique que la matrícula y usuario no estén duplicados.");
        }
    };

    if (!isOpen) return null;

    return (
        <div className="profesional-modal-overlay">
            <div className="profesional-modal">
                <div className="profesional-modal-header">
                    <h2>{profesionalId ? 'Editar Profesional' : 'Nuevo Profesional'}</h2>
                    <button className="close-button" onClick={onClose}>&times;</button>
                </div>
                <form onSubmit={handleSubmit}>
                    <div className="profesional-modal-body">
                        {loading ? (
                            <p>Cargando datos...</p>
                        ) : (
                            <>
                                {!profesionalId && (
                                    <div className="form-group">
                                        <label>Usuario Asociado</label>
                                        <select
                                            name="id_usuario"
                                            value={formData.id_usuario}
                                            onChange={handleChange}
                                            required
                                        >
                                            <option value="">Seleccione un usuario...</option>
                                            {usuarios.map(u => (
                                                <option key={u.id_usuario} value={u.id_usuario}>
                                                    {u.nombre} ({u.email})
                                                </option>
                                            ))}
                                        </select>
                                    </div>
                                )}
                                <div className="form-group">
                                    <label>Matrícula</label>
                                    <input
                                        type="text"
                                        name="matricula"
                                        value={formData.matricula}
                                        onChange={handleChange}
                                        required
                                    />
                                </div>
                                <div className="form-group">
                                    <label>Especialidad</label>
                                    <select
                                        name="especialidad"
                                        value={formData.especialidad}
                                        onChange={handleChange}
                                    >
                                        <option value="general">General</option>
                                        <option value="civil">Civil</option>
                                        <option value="comercial">Comercial</option>
                                        <option value="familia">Familia</option>
                                        <option value="sucesiones">Sucesiones</option>
                                        <option value="inmobiliario">Inmobiliario</option>
                                        <option value="societario">Societario</option>
                                    </select>
                                </div>
                                <div className="form-group">
                                    <label>RUC (Facturación DGI)</label>
                                    <input
                                        type="text"
                                        name="ruc"
                                        value={formData.ruc}
                                        onChange={handleChange}
                                    />
                                </div>
                                <div className="form-group">
                                    <label>Carga Máxima de Expedientes</label>
                                    <input
                                        type="number"
                                        name="carga_maxima"
                                        value={formData.carga_maxima}
                                        onChange={handleChange}
                                        min="1"
                                    />
                                </div>
                                <div className="form-group">
                                    <label>Estado</label>
                                    <select
                                        name="estado"
                                        value={formData.estado}
                                        onChange={handleChange}
                                    >
                                        <option value="activo">Activo</option>
                                        <option value="inactivo">Inactivo</option>
                                        <option value="vacaciones">Vacaciones</option>
                                        <option value="licencia">Licencia</option>
                                    </select>
                                </div>
                            </>
                        )}
                    </div>
                    <div className="profesional-modal-footer">
                        <button type="button" className="btn-secondary" onClick={onClose}>Cancelar</button>
                        <button type="submit" className="btn-primary" disabled={loading}>
                            Guardar
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
};

export default ProfesionalModal;
