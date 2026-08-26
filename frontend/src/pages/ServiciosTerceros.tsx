import React, { useState, useEffect } from 'react';
import { Briefcase, Plus, Filter, Download, CheckCircle, Clock, AlertTriangle, FileText } from 'lucide-react';
import type { ServicioTercero, MetricasServicios } from '../api/serviciosTerceros';
import { serviciosTercerosApi } from '../api/serviciosTerceros';
import { useAuth } from '../hooks/useAuth';
import { ServicioModal } from '../components/servicios/ServicioModal';
import { useNavigate } from 'react-router-dom';
import './ServiciosTerceros.css';

export const ServiciosTerceros: React.FC = () => {
    const { user } = useAuth();
    const navigate = useNavigate();
    const [servicios, setServicios] = useState<ServicioTercero[]>([]);
    const [metricas, setMetricas] = useState<MetricasServicios | null>(null);
    const [loading, setLoading] = useState(true);
    const [isModalOpen, setIsModalOpen] = useState(false);
    
    const fetchData = async () => {
        try {
            const [serviciosRes, metricasRes] = await Promise.all([
                serviciosTercerosApi.listar(),
                serviciosTercerosApi.obtenerMetricas()
            ]);
            
            // Asegurarse de acceder a .items
            setServicios(serviciosRes.data.items || []);
            setMetricas(metricasRes.data);
        } catch (error) {
            console.error("Error cargando servicios a terceros:", error);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchData();
    }, []);

    const getEstadoIcon = (estado: string) => {
        switch (estado) {
            case 'completado': return <CheckCircle size={18} className="text-success" />;
            case 'en_proceso': return <Clock size={18} className="text-warning" />;
            case 'solicitado': return <FileText size={18} className="text-info" />;
            default: return <Briefcase size={18} />;
        }
    };

    const getEstadoClass = (estado: string) => {
        switch (estado) {
            case 'completado': return 'estado-completado';
            case 'en_proceso': return 'estado-proceso';
            case 'solicitado': return 'estado-solicitado';
            default: return 'estado-default';
        }
    };

    if (loading) return <div className="loading-state">Cargando servicios a terceros...</div>;

    return (
        <div className="servicios-terceros-container">
            <header className="page-header">
                <div>
                    <h1>Servicios a Terceros (B2B)</h1>
                    <p>Gestión de servicios prestados a otros profesionales o empresas</p>
                </div>
                
                {user?.rol?.toLowerCase() === 'administrador' || user?.rol?.toLowerCase() === 'gerente' ? (
                    <button className="btn-primary" onClick={() => setIsModalOpen(true)}>
                        <Plus size={20} />
                        Nuevo Servicio
                    </button>
                ) : null}
            </header>

            {/* Panel de Métricas */}
            {metricas && (
                <div className="metrics-grid">
                    <div className="metric-card">
                        <div className="metric-header">
                            <h3>Total Activos</h3>
                            <Briefcase className="metric-icon" />
                        </div>
                        <div className="metric-value">{metricas.total_servicios}</div>
                    </div>
                    <div className="metric-card warning">
                        <div className="metric-header">
                            <h3>Vencidos / Críticos</h3>
                            <AlertTriangle className="metric-icon" />
                        </div>
                        <div className="metric-value">{metricas.servicios_vencidos}</div>
                    </div>
                    <div className="metric-card financial">
                        <div className="metric-header">
                            <h3>Ingresos Pendientes (UI)</h3>
                            <span className="currency-badge">UYU</span>
                        </div>
                        <div className="metric-value">
                            {metricas.ingresos_pendientes_ui.toLocaleString()} UI
                        </div>
                        <div className="metric-subtext">Pendiente de facturación</div>
                    </div>
                </div>
            )}

            {/* Filtros */}
            <div className="filters-bar">
                <div className="search-box">
                    <input type="text" placeholder="Buscar por cliente o expediente..." />
                </div>
                <div className="filter-actions">
                    <button className="btn-outline"><Filter size={18} /> Filtros</button>
                    <button className="btn-outline"><Download size={18} /> Exportar</button>
                </div>
            </div>

            {/* Lista de Servicios */}
            <div className="servicios-grid">
                {servicios.map(servicio => (
                    <div key={servicio.id_servicio} className={`servicio-card ${servicio.esta_vencido ? 'vencido' : ''}`}>
                        <div className="servicio-header">
                            <span className={`estado-badge ${getEstadoClass(servicio.estado)}`}>
                                {getEstadoIcon(servicio.estado)}
                                {servicio.estado.replace('_', ' ').toUpperCase()}
                            </span>
                            <span className="tipo-badge">{servicio.tipo.replace('_', ' ')}</span>
                        </div>
                        
                        <div className="servicio-body">
                            <h3>{servicio.nombre}</h3>
                            <div className="servicio-meta">
                                <p><strong>Cliente ID:</strong> {servicio.id_cliente.substring(0, 8)}...</p>
                                <p><strong>Solicitado:</strong> {new Date(servicio.fecha_solicitud).toLocaleDateString()}</p>
                                {servicio.fecha_compromiso && (
                                    <p className={servicio.esta_vencido ? 'text-danger' : ''}>
                                        <strong>Vencimiento:</strong> {new Date(servicio.fecha_compromiso).toLocaleDateString()}
                                    </p>
                                )}
                            </div>
                        </div>
                        
                        <div className="servicio-footer">
                            <div className="dias-indicador">
                                <Clock size={14} />
                                <span>{servicio.dias_transcurridos} días transcurridos</span>
                            </div>
                            <div className="facturacion-status">
                                {servicio.facturado ? (
                                    <span className="badge-facturado">Facturado</span>
                                ) : (
                                    <span className="badge-pendiente">Pendiente</span>
                                )}
                            </div>
                        </div>
                        <div className="servicio-actions" style={{ padding: '0 16px 16px', display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
                            <button className="btn-outline" onClick={() => navigate(`/servicios-terceros/${servicio.id_servicio}`)}>
                                Ver Detalles
                            </button>
                        </div>
                    </div>
                ))}
            </div>
            
            {servicios.length === 0 && (
                <div className="empty-state">
                    <Briefcase size={48} className="empty-icon" />
                    <h3>No hay servicios registrados</h3>
                    <p>No se encontraron servicios a terceros en este momento.</p>
                </div>
            )}

            <ServicioModal 
                isOpen={isModalOpen}
                onClose={() => setIsModalOpen(false)}
                onSave={fetchData}
            />
        </div>
    );
};
