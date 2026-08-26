import { apiClient } from './client';

export interface ServicioTercero {
    id_servicio: string;
    nombre: string;
    descripcion?: string;
    tipo: string;
    estado: string;
    id_cliente: string;
    id_expediente?: string;
    id_responsable?: string;
    fecha_solicitud: string;
    fecha_inicio?: string;
    fecha_compromiso?: string;
    fecha_completado?: string;
    presupuesto_ui?: number;
    presupuesto_pesos?: number;
    moneda: string;
    facturado: boolean;
    dias_transcurridos: number;
    esta_vencido: boolean;
}

export interface ServicioTerceroCreate {
    nombre: string;
    descripcion?: string;
    tipo: string;
    id_cliente: string;
    id_responsable?: string;
    fecha_compromiso?: string;
    presupuesto_ui?: number;
    presupuesto_pesos?: number;
}

export interface MetricasServicios {
    total_servicios: number;
    por_estado: Record<string, number>;
    por_tipo: Record<string, number>;
    servicios_vencidos: number;
    ingresos_pendientes_ui: number;
    ingresos_facturados_ui: number;
}

export interface PaginatedServicios {
    items: ServicioTercero[];
    total: number;
    page: number;
    size: number;
}

export const serviciosTercerosApi = {
    listar: (params?: { skip?: number; limit?: number; cliente_id?: string }) =>
        apiClient.get<PaginatedServicios>('/servicios-terceros/', { params }),
    
    obtenerMetricas: () =>
        apiClient.get<MetricasServicios>('/servicios-terceros/metricas'),
    
    crear: (data: ServicioTerceroCreate) =>
        apiClient.post<ServicioTercero>('/servicios-terceros/', data),
    
    obtenerPorId: (id: string) =>
        apiClient.get<ServicioTercero>(`/servicios-terceros/${id}`),
        
    actualizarEstado: (id: string, estado: string) =>
        apiClient.patch<ServicioTercero>(`/servicios-terceros/${id}/estado`, null, { params: { estado } })
};
