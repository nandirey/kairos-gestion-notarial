import { apiClient } from './client';

export interface WorkflowStep {
  id: string;
  nombre: string;
  descripcion?: string;
  tipo: 'human' | 'auto' | 'decision' | 'form';
  configuracion?: Record<string, any>;
  siguiente?: string[];
}

export interface WorkflowDefinition {
  id?: string;
  nombre: string;
  descripcion?: string;
  pasos: WorkflowStep[];
  version?: number;
  activo?: boolean;
}

export const workflowDefinitionsApi = {
  listar: async (): Promise<WorkflowDefinition[]> => {
    const response = await apiClient.get('/workflows/definitions/');
    return response.data;
  },

  obtener: async (id: string): Promise<WorkflowDefinition> => {
    const response = await apiClient.get(`/workflows/definitions/${id}`);
    return response.data;
  },

  crear: async (data: WorkflowDefinition): Promise<WorkflowDefinition> => {
    const response = await apiClient.post('/workflows/definitions/', data);
    return response.data;
  },

  compilar: async (id: string): Promise<any> => {
    const response = await apiClient.post(`/workflows/definitions/${id}/compile`);
    return response.data;
  },

  actualizar: async (id: string, data: WorkflowDefinition): Promise<WorkflowDefinition> => {
    const response = await apiClient.put(`/workflows/definitions/${id}`, data);
    return response.data;
  },
};
