import { apiClient } from './client';

export interface Tarea {
  id_tarea: string;
  id_expediente: string;
  titulo: string;
  descripcion: string;
  estado_tarea: 'Pendiente' | 'En_Progreso' | 'Completada' | 'Bloqueada';
  prioridad: 'Baja' | 'Media' | 'Alta' | 'Urgente';
  fecha_creacion: string;
  fecha_limite?: string;
  fecha_completada?: string;
  id_responsable?: string;
  expediente?: { titulo: string; codigo: string; id_expediente: string };
  responsable?: { nombre: string; email: string; id_usuario: string };
}

export const tareasApi = {
  listarPorExpediente: async (expedienteId: string) => {
    const response = await apiClient.get(`/expedientes/${expedienteId}/tareas`);
    return response.data;
  },

  obtener: async (id: string) => {
    const response = await apiClient.get(`/tareas/${id}`);
    return response.data;
  },

  actualizarEstado: async (id: string, estado: string) => {
    const response = await apiClient.patch(`/tareas/${id}`, { estado_tarea: estado });
    return response.data;
  },

  completar: async (id: string) => {
    const response = await apiClient.patch(`/tareas/${id}`, { 
      estado_tarea: 'Completada' 
    });
    return response.data;
  },

  listarMisTareas: async (params?: { estado?: string; prioridad?: string; vencidas?: boolean; limit?: number }) => {
    const response = await apiClient.get('/tareas/me', { params });
    return response.data;
  },

  obtenerEstadisticas: async () => {
    const response = await apiClient.get('/tareas/me/stats');
    return response.data;
  },
};
