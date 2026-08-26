// frontend/src/api/auditoria.ts
import { apiClient } from './client';

export interface AuditoriaLog {
  id: string;
  fecha: string;
  usuario_id?: string;
  usuario_nombre?: string;
  accion: string;
  modulo: string;
  detalles: any;
}

export const auditoriaApi = {
  listar: async (params?: any): Promise<{ items: AuditoriaLog[], total: number }> => {
    const response = await apiClient.get('/auditoria/logs', { params });
    // Assuming the backend returns standard paginated response { items: [], pagination: { total_items: ... } }
    if (response.data.pagination) {
        return {
            items: response.data.items,
            total: response.data.pagination.total_items
        };
    }
    return {
        items: response.data.items || response.data,
        total: response.data.total || (response.data.items || response.data).length
    };
  }
};
