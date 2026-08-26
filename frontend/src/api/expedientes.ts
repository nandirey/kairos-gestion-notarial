import { apiClient } from './client';

export interface Expediente {
  id_expediente: string;
  codigo_exp: string;
  caratula: string;
  estado_actual: string;
  fecha_creacion: string;
  cliente: string;
  progreso: number;
  id_protocolo?: string;
  paso_actual_orden?: number;
}

export const expedientesApi = {
  getAll: async (incluir_cancelados: boolean = false) => {
    try {
      const response = await apiClient.get('/expedientes/', {
        params: { incluir_cancelados }
      });
      const items = response.data.items || [];
      return items.map((item: any) => ({
        id_expediente: item.id_expediente,
        codigo_exp: item.codigo_exp,
        caratula: item.datos_especificos?.caratula || item.codigo_exp,
        estado_actual: 'En Curso', // TODO: Map real state if possible
        fecha_creacion: new Date(item.fecha_apertura).toLocaleDateString(),
        cliente: item.datos_especificos?.cliente_nombre || 'Cliente Asignado',
        progreso: 10
      }));
    } catch (error) {
      console.error('Error fetching expedientes:', error);
      throw error;
    }
  },
  
  getById: async (id: string) => {
    const response = await apiClient.get(`/expedientes/${id}`);
    const item = response.data;
    return {
      id_expediente: item.id_expediente,
      codigo_exp: item.codigo_exp,
      caratula: item.datos_especificos?.caratula || item.codigo_exp,
      estado_actual: 'En Curso', // TODO: Cargar el nombre del estado real cuando la API lo soporte
      estado: item.estado,
      motivo_cancelacion: item.motivo_cancelacion,
      fecha_cierre: item.fecha_cierre,
      id_usuario_cancelador: item.id_usuario_cancelador,
      fecha_creacion: new Date(item.fecha_apertura).toLocaleDateString(),
      cliente: item.datos_especificos?.cliente_nombre || 'Cliente no especificado',
      tipo: item.datos_especificos?.tipo_tramite || 'Trámite General',
      asignado_a: item.id_responsable || 'Sin asignar', // TODO: Cargar el nombre del responsable cuando la API lo soporte
      progreso: 10, // TODO: Calcular progreso real en base al workflow
      id_protocolo: item.id_protocolo,
      paso_actual_orden: item.paso_actual_orden
    };
  },

  create: async (data: any) => {
    const response = await apiClient.post('/expedientes/', data);
    return response.data;
  },

  asignar: async (id: string, payload: any) => {
    const response = await apiClient.patch(`/expedientes/${id}/asignar`, payload);
    return response.data;
  },

  obtenerEstadoWorkflow: async (id: string) => {
    const response = await apiClient.get(`/expedientes/${id}/workflow-status`);
    return response.data;
  },

  completarPaso: async (id: string, variables: any = {}) => {
    const response = await apiClient.post(`/expedientes/${id}/completar-paso`, { variables });
    return response.data;
  },

  cancelar: async (id: string, payload: { motivo: string }) => {
    const response = await apiClient.post(`/expedientes/${id}/cancelar`, payload);
    return response.data;
  }
};
