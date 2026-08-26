import { apiClient } from './client';

export interface PasoProtocolo {
  orden: number;
  nombre: string;
  descripcion?: string;
  icono?: string;
  color?: string;
  tareas?: string[];
  documentos_requeridos?: string[];
  es_final?: boolean;
}

export interface Protocolo {
  id_protocolo: string;
  id_arancel: string;
  nombre: string;
  descripcion?: string;
  version: number;
  activo: boolean;
  es_ultima_version: boolean;
  pasos: PasoProtocolo[] | any[];
  configuracion?: Record<string, any>;
  notas_version?: string;
  fecha_creacion: string;
  fecha_actualizacion?: string;
  id_usuario_creador: string;
}

export const protocolosApi = {
  obtenerActivoPorTramite: async (tipo_tramite: string): Promise<Protocolo> => {
    const response = await apiClient.get(`/protocolos/tramite/${tipo_tramite}`);
    return response.data;
  },

  listarVersionesPorArancel: async (id_arancel: string): Promise<Protocolo[]> => {
    const response = await apiClient.get(`/protocolos/arancel/${id_arancel}/versiones`);
    return response.data;
  },

  crear: async (data: Partial<Protocolo>): Promise<Protocolo> => {
    const response = await apiClient.post('/protocolos/', data);
    return response.data;
  },

  actualizar: async (id_protocolo: string, data: Partial<Protocolo>): Promise<Protocolo> => {
    const response = await apiClient.put(`/protocolos/${id_protocolo}`, data);
    return response.data;
  }
};
