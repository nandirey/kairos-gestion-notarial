// frontend/src/api/parametros.ts
import { apiClient } from './client';

export interface Parametro {
  clave: string;
  valor: string;
  tipo_dato: string; // 'string', 'int', 'float', 'bool'
  descripcion: string;
  fecha_actualizacion: string;
}

export const parametrosApi = {
  listar: async (): Promise<Parametro[]> => {
    const response = await apiClient.get('/parametros/all');
    return response.data.items || response.data;
  },
  actualizar: async (clave: string, data: { valor: string }): Promise<Parametro> => {
    const response = await apiClient.patch(`/parametros/${clave}`, data);
    return response.data;
  }
};
