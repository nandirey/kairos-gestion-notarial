import { apiClient } from './client';

export interface Documento {
  id_documento: string;
  id_expediente: string;
  id_tipo_doc: string;
  estado_validacion: 'Pendiente' | 'Validado' | 'Observado' | 'Obsoleto';
  nombre_archivo: string;
  fecha_creacion: string;
  versiones?: any[];
}

export const documentosApi = {
  listarPorExpediente: async (expedienteId: string) => {
    const response = await apiClient.get(`/expedientes/${expedienteId}/documentos`);
    return response.data;
  },

  obtener: async (id: string) => {
    const response = await apiClient.get(`/documentos/${id}`);
    return response.data;
  },

  subir: async (expedienteId: string, data: FormData) => {
    const response = await apiClient.post(
      `/expedientes/${expedienteId}/documentos`,
      data,
      { headers: { 'Content-Type': 'multipart/form-data' } }
    );
    return response.data;
  },

  cambiarEstado: async (id: string, estado: string) => {
    // Para form data
    const formData = new FormData();
    formData.append('estado_validacion', estado);
    const response = await apiClient.patch(`/documentos/${id}/estado`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return response.data;
  },

  descargar: async (id: string) => {
    const response = await apiClient.get(`/documentos/${id}/download`, {
      responseType: 'blob'
    });
    return response.data;
  },
};
