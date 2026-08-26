import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Clock, FileText } from 'lucide-react';
import toast from 'react-hot-toast';
import { serviciosTercerosApi } from '../api/serviciosTerceros';
import type { ServicioTercero } from '../api/serviciosTerceros';

export const ServicioDetail: React.FC = () => {
    const { id } = useParams<{ id: string }>();
    const navigate = useNavigate();
    const [servicio, setServicio] = useState<ServicioTercero | null>(null);
    const [loading, setLoading] = useState(true);
    const [updating, setUpdating] = useState(false);

    useEffect(() => {
        const fetchServicio = async () => {
            if (!id) return;
            try {
                const response = await serviciosTercerosApi.obtenerPorId(id);
                setServicio(response.data);
            } catch (error) {
                console.error("Error cargando servicio:", error);
                toast.error("No se pudo cargar el servicio a terceros");
                navigate('/servicios-terceros');
            } finally {
                setLoading(false);
            }
        };

        fetchServicio();
    }, [id, navigate]);

    const handleUpdateEstado = async (nuevoEstado: string) => {
        if (!id) return;
        setUpdating(true);
        try {
            const response = await serviciosTercerosApi.actualizarEstado(id, nuevoEstado);
            setServicio(response.data);
            toast.success(`Estado actualizado a ${nuevoEstado.replace('_', ' ')}`);
        } catch (error) {
            toast.error("Error al actualizar el estado");
        } finally {
            setLoading(false);
            setUpdating(false);
        }
    };

    if (loading) return <div className="loading-state" style={{ padding: '40px', textAlign: 'center' }}>Cargando detalles del servicio...</div>;
    if (!servicio) return <div className="error-state" style={{ padding: '40px', textAlign: 'center' }}>Servicio no encontrado</div>;

    const getEstadoClass = (estado: string) => {
        switch (estado) {
            case 'completado': return 'estado-completado';
            case 'en_proceso': return 'estado-proceso';
            case 'solicitado': return 'estado-solicitado';
            default: return 'estado-default';
        }
    };

    return (
        <div className="servicio-detail-container" style={{ padding: '24px', maxWidth: '1000px', margin: '0 auto' }}>
            <button className="btn-icon" onClick={() => navigate('/servicios-terceros')} style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px', background: 'none', border: 'none', color: '#6b7280', cursor: 'pointer' }}>
                <ArrowLeft size={20} /> Volver a Servicios
            </button>

            <div className="glass-panel" style={{ padding: '32px', borderRadius: '12px', display: 'flex', flexDirection: 'column', gap: '24px' }}>
                <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', borderBottom: '1px solid #e5e7eb', paddingBottom: '24px' }}>
                    <div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '8px' }}>
                            <h1 style={{ margin: 0, fontSize: '1.5rem', color: '#111827' }}>{servicio.nombre}</h1>
                            <span className={`estado-badge ${getEstadoClass(servicio.estado)}`}>
                                {servicio.estado.replace('_', ' ').toUpperCase()}
                            </span>
                        </div>
                        <p style={{ margin: 0, color: '#6b7280' }}>ID: {servicio.id_servicio}</p>
                    </div>

                    <div style={{ display: 'flex', gap: '12px' }}>
                        <select 
                            className="form-control" 
                            value={servicio.estado}
                            onChange={(e) => handleUpdateEstado(e.target.value)}
                            disabled={updating}
                        >
                            <option value="solicitado">Solicitado</option>
                            <option value="en_proceso">En Proceso</option>
                            <option value="completado">Completado</option>
                            <option value="cancelado">Cancelado</option>
                        </select>
                    </div>
                </header>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
                    <div className="detail-section">
                        <h3 style={{ fontSize: '1.1rem', color: '#374151', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <FileText size={18} /> Información General
                        </h3>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                            <div>
                                <span style={{ color: '#6b7280', fontSize: '0.875rem' }}>Tipo de Servicio</span>
                                <p style={{ margin: 0, fontWeight: 500 }}>{servicio.tipo.replace('_', ' ').toUpperCase()}</p>
                            </div>
                            <div>
                                <span style={{ color: '#6b7280', fontSize: '0.875rem' }}>Descripción</span>
                                <p style={{ margin: 0, fontWeight: 500 }}>{servicio.descripcion || 'Sin descripción'}</p>
                            </div>
                            <div>
                                <span style={{ color: '#6b7280', fontSize: '0.875rem' }}>Cliente (ID)</span>
                                <p style={{ margin: 0, fontWeight: 500 }}>{servicio.id_cliente}</p>
                            </div>
                            <div>
                                <span style={{ color: '#6b7280', fontSize: '0.875rem' }}>Responsable (ID)</span>
                                <p style={{ margin: 0, fontWeight: 500 }}>{servicio.id_responsable || 'No asignado'}</p>
                            </div>
                        </div>
                    </div>

                    <div className="detail-section">
                        <h3 style={{ fontSize: '1.1rem', color: '#374151', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <Clock size={18} /> Tiempos y Estado
                        </h3>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                            <div>
                                <span style={{ color: '#6b7280', fontSize: '0.875rem' }}>Fecha de Solicitud</span>
                                <p style={{ margin: 0, fontWeight: 500 }}>{new Date(servicio.fecha_solicitud).toLocaleDateString()}</p>
                            </div>
                            <div>
                                <span style={{ color: '#6b7280', fontSize: '0.875rem' }}>Fecha Compromiso</span>
                                <p style={{ margin: 0, fontWeight: 500, color: servicio.esta_vencido ? '#ef4444' : 'inherit' }}>
                                    {servicio.fecha_compromiso ? new Date(servicio.fecha_compromiso).toLocaleDateString() : 'No definida'}
                                    {servicio.esta_vencido && ' (Vencido)'}
                                </p>
                            </div>
                            <div>
                                <span style={{ color: '#6b7280', fontSize: '0.875rem' }}>Días Transcurridos</span>
                                <p style={{ margin: 0, fontWeight: 500 }}>{servicio.dias_transcurridos} días</p>
                            </div>
                            
                            <div style={{ marginTop: '16px', padding: '16px', backgroundColor: '#f9fafb', borderRadius: '8px' }}>
                                <h4 style={{ margin: '0 0 12px 0', fontSize: '0.95rem', color: '#374151' }}>Presupuesto</h4>
                                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                                    <div>
                                        <span style={{ color: '#6b7280', fontSize: '0.875rem' }}>Unidades Indexadas</span>
                                        <p style={{ margin: 0, fontWeight: 600 }}>{servicio.presupuesto_ui}</p>
                                    </div>
                                    <div>
                                        <span style={{ color: '#6b7280', fontSize: '0.875rem' }}>Pesos</span>
                                        <p style={{ margin: 0, fontWeight: 600 }}>UYU {servicio.presupuesto_pesos}</p>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};
