import React, { useState, useEffect } from 'react';
import toast from 'react-hot-toast';
import { X } from 'lucide-react';
import { serviciosTercerosApi } from '../../api/serviciosTerceros';
import type { ServicioTerceroCreate } from '../../api/serviciosTerceros';
import './ServicioModal.css';

interface ServicioModalProps {
    isOpen: boolean;
    onClose: () => void;
    onSave: () => void;
    servicioId?: string;
}

const initialFormState: ServicioTerceroCreate = {
    nombre: '',
    descripcion: '',
    tipo: 'gestion_documental',
    id_cliente: '',
    id_responsable: '',
    presupuesto_ui: 0,
    presupuesto_pesos: 0
};

export const ServicioModal: React.FC<ServicioModalProps> = ({ isOpen, onClose, onSave, servicioId }) => {
    const [formData, setFormData] = useState<ServicioTerceroCreate>(initialFormState);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [isLoading, setIsLoading] = useState(false);

    useEffect(() => {
        if (isOpen && servicioId) {
            cargarServicio(servicioId);
        } else if (isOpen && !servicioId) {
            setFormData(initialFormState);
        }
    }, [isOpen, servicioId]);

    const cargarServicio = async (id: string) => {
        setIsLoading(true);
        try {
            const response = await serviciosTercerosApi.obtenerPorId(id);
            const servicio = response.data;
            setFormData({
                nombre: servicio.nombre,
                descripcion: servicio.descripcion,
                tipo: servicio.tipo,
                id_cliente: servicio.id_cliente,
                id_responsable: servicio.id_responsable,
                presupuesto_ui: servicio.presupuesto_ui,
                presupuesto_pesos: servicio.presupuesto_pesos
            });
        } catch (error) {
            toast.error('Error al cargar el servicio');
            onClose();
        } finally {
            setIsLoading(false);
        }
    };

    const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
        const { name, value, type } = e.target;
        setFormData(prev => ({
            ...prev,
            [name]: type === 'number' ? parseFloat(value) || 0 : value
        }));
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setIsSubmitting(true);

        try {
            if (servicioId) {
                // await serviciosTercerosApi.actualizar(servicioId, formData); // Si hubiese actualizar
                toast.error('Edición no implementada aún');
            } else {
                await serviciosTercerosApi.crear(formData);
                toast.success('Servicio creado correctamente');
            }
            onSave();
            onClose();
        } catch (error) {
            toast.error('Error al guardar el servicio');
            console.error(error);
        } finally {
            setIsSubmitting(false);
        }
    };

    if (!isOpen) return null;

    return (
        <div className="modal-overlay">
            <div className="modal-content glass-panel" style={{ maxWidth: '600px', width: '100%' }}>
                <div className="modal-header">
                    <h2>{servicioId ? 'Editar Servicio' : 'Nuevo Servicio a Terceros'}</h2>
                    <button className="btn-close" onClick={onClose}><X size={20} /></button>
                </div>
                
                {isLoading ? (
                    <div className="modal-body" style={{ textAlign: 'center', padding: '40px' }}>
                        <p>Cargando datos...</p>
                    </div>
                ) : (
                    <form onSubmit={handleSubmit} className="modal-body">
                        <div className="form-group">
                            <label>Nombre del Servicio *</label>
                            <input
                                type="text"
                                name="nombre"
                                value={formData.nombre}
                                onChange={handleChange}
                                required
                                className="form-control"
                            />
                        </div>
                        
                        <div className="form-row">
                            <div className="form-group">
                                <label>Tipo de Servicio *</label>
                                <select 
                                    name="tipo" 
                                    value={formData.tipo} 
                                    onChange={handleChange}
                                    className="form-control"
                                >
                                    <option value="gestion_documental">Gestión Documental</option>
                                    <option value="asesoria_legal">Asesoría Legal</option>
                                    <option value="representacion">Representación</option>
                                    <option value="diligencias">Diligencias</option>
                                </select>
                            </div>
                            <div className="form-group">
                                <label>ID Cliente (UUID) *</label>
                                <input
                                    type="text"
                                    name="id_cliente"
                                    value={formData.id_cliente}
                                    onChange={handleChange}
                                    required
                                    className="form-control"
                                    placeholder="UUID del cliente"
                                />
                            </div>
                        </div>

                        <div className="form-group">
                            <label>Descripción</label>
                            <textarea
                                name="descripcion"
                                value={formData.descripcion || ''}
                                onChange={handleChange}
                                className="form-control"
                                rows={3}
                            />
                        </div>

                        <div className="form-row">
                            <div className="form-group">
                                <label>Presupuesto (UI)</label>
                                <input
                                    type="number"
                                    name="presupuesto_ui"
                                    value={formData.presupuesto_ui}
                                    onChange={handleChange}
                                    className="form-control"
                                    min="0"
                                    step="0.1"
                                />
                            </div>
                            <div className="form-group">
                                <label>Presupuesto (Pesos)</label>
                                <input
                                    type="number"
                                    name="presupuesto_pesos"
                                    value={formData.presupuesto_pesos}
                                    onChange={handleChange}
                                    className="form-control"
                                    min="0"
                                />
                            </div>
                        </div>

                        <div className="form-actions">
                            <button type="button" className="btn-secondary" onClick={onClose} disabled={isSubmitting}>
                                Cancelar
                            </button>
                            <button type="submit" className="btn-primary" disabled={isSubmitting}>
                                {isSubmitting ? 'Guardando...' : 'Guardar Servicio'}
                            </button>
                        </div>
                    </form>
                )}
            </div>
        </div>
    );
};
