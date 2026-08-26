import { apiClient } from "./client";

export interface Notificacion {
  id: string;
  usuario_id: string;
  titulo: string;
  mensaje: string;
  tipo: string;
  leido: boolean;
  leido_en?: string;
  referencia_id?: string;
  referencia_tipo?: string;
  accion_url?: string;
  fecha_creacion: string;
}

export interface NotificacionesResponse {
  items: Notificacion[];
  total: number;
  limit: number;
  offset: number;
}

export const notificacionesApi = {
  listar: async (params?: { limit?: number; offset?: number; solo_no_leidas?: boolean }) => {
    const response = await apiClient.get<NotificacionesResponse>('/notificaciones/', { params });
    return response.data;
  },
  
  marcarLeida: async (id: string) => {
    const response = await apiClient.put(`/notificaciones/${id}/leer`);
    return response.data;
  },
  
  marcarTodasLeidas: async () => {
    const response = await apiClient.put('/notificaciones/accion/leer-todas');
    return response.data;
  },
  
  contar: async () => {
    const response = await apiClient.get<{ no_leidas: number }>('/notificaciones/contador');
    return response.data;
  }
};
