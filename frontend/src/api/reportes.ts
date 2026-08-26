import { apiClient } from './client';

export interface ReporteFilter {
    fecha_inicio: string; // YYYY-MM-DD
    fecha_fin: string;    // YYYY-MM-DD
    tipo_tramite?: string;
    profesional_id?: string;
    estado?: string;
}

export const reportesApi = {
    getProductividad: async (filtros: ReporteFilter) => {
        const response = await apiClient.get('/reportes/productividad', { params: filtros });
        return response.data;
    },

    getTiempos: async (filtros: ReporteFilter) => {
        const response = await apiClient.get('/reportes/tiempos', { params: filtros });
        return response.data;
    },

    getFinanciero: async (filtros: ReporteFilter) => {
        const response = await apiClient.get('/reportes/financiero', { params: filtros });
        return response.data;
    },

    exportar: async (tipo: 'productividad' | 'financiero' | 'tiempos', formato: 'excel' | 'csv', filtros: ReporteFilter) => {
        const response = await apiClient.get('/reportes/exportar', {
            params: {
                tipo,
                formato,
                ...filtros
            },
            responseType: 'blob' // Important for downloading files
        });
        return response.data;
    }
};
