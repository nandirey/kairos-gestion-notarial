import { apiClient } from './client';

export interface WorkflowVisual {
  id_workflow: string;
  estado_actual: string;
  estados: Array<{
    id: string;
    nombre: string;
    descripcion: string;
    orden: number;
    tipo: string;
    color: string;
    icono?: string;
    completado: boolean;
  }>;
  transiciones: Array<{
    id: string;
    origen: string;
    destino: string;
    nombre: string;
    descripcion: string;
    tipo: string;
    condiciones?: any;
  }>;
}

export const workflowApi = {
  obtenerVisual: async (expedienteId: string): Promise<WorkflowVisual> => {
    const response = await apiClient.get(`/workflows/expedientes/${expedienteId}/visual`);
    return response.data;
  },

  ejecutarReglas: async (expedienteId: string) => {
    const response = await apiClient.post(`/workflows/expedientes/${expedienteId}/ejecutar`);
    return response.data;
  },

  obtenerTransiciones: async (expedienteId: string) => {
    const response = await apiClient.get(`/workflows/expedientes/${expedienteId}/siguientes-acciones`);
    return response.data;
  },
};
