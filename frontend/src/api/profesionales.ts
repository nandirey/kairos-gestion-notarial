import { apiClient } from './client';

export interface ProfesionalBase {
    matricula: string;
    especialidad?: string;
    años_experiencia?: number;
    ruc?: string;
    telefono_profesional?: string;
    email_profesional?: string;
    direccion_profesional?: string;
    estudio_nombre?: string;
    estudio_direccion?: string;
    estudio_telefono?: string;
    estudio_email?: string;
    carga_maxima?: number;
    estado?: string;
    notificaciones?: Record<string, boolean>;
    horario?: Record<string, any>;
}

export interface ProfesionalCreate extends ProfesionalBase {
    id_usuario: string;
}

export interface UsuarioBaseResponse {
    id_usuario: string;
    nombre: string;
    apellido?: string;
    email: string;
}

export interface ProfesionalResponse extends ProfesionalBase {
    id_profesional: string;
    id_usuario: string;
    usuario?: UsuarioBaseResponse;
}

export interface ProfesionalListResponse {
    items: ProfesionalResponse[];
    total: number;
    limit: number;
    offset: number;
}

export interface CargaTrabajoResponse {
    profesional_id: string;
    expedientes_activos: number;
    carga_maxima: number;
    disponible: number;
    porcentaje_carga: number;
}

export const profesionalesAPI = {
    listar: async (
        params?: { estado?: string; especialidad?: string; search?: string; limit?: number; offset?: number }
    ): Promise<ProfesionalListResponse> => {
        const response = await apiClient.get('/profesionales/', { params });
        return response.data;
    },

    obtenerDisponibles: async (limit: number = 10): Promise<ProfesionalResponse[]> => {
        const response = await apiClient.get('/profesionales/disponibles', { params: { limit } });
        return response.data;
    },

    obtener: async (id: string): Promise<ProfesionalResponse> => {
        const response = await apiClient.get(`/profesionales/${id}`);
        return response.data;
    },

    obtenerCarga: async (id: string): Promise<CargaTrabajoResponse> => {
        const response = await apiClient.get(`/profesionales/${id}/carga`);
        return response.data;
    },

    crear: async (data: ProfesionalCreate): Promise<ProfesionalResponse> => {
        const response = await apiClient.post('/profesionales/', data);
        return response.data;
    },

    actualizar: async (id: string, data: Partial<ProfesionalBase>): Promise<ProfesionalResponse> => {
        const response = await apiClient.patch(`/profesionales/${id}`, data);
        return response.data;
    },

    desactivar: async (id: string): Promise<void> => {
        await apiClient.delete(`/profesionales/${id}`);
    }
};
