import { apiClient as api } from './client';

export interface Arancel {
  id_arancel: string;
  tipo_tramite: string;
  descripcion?: string;
  monto_base_ui: number;
  monto_minimo_ui?: number;
  monto_maximo_ui?: number;
  tipo_calculo: string;
  porcentaje_aplicado?: number;
  valor_referencia?: string;
  iva_aplica: boolean;
  iva_porcentaje: number;
  impuestos_adicionales?: Record<string, any>;
  version: number;
  activo: boolean;
  fecha_creacion: string;
  fecha_actualizacion?: string;
}

export const arancelesApi = {
  listar: async (activo?: boolean, tipo_calculo?: string): Promise<Arancel[]> => {
    const params = new URLSearchParams();
    if (activo !== undefined) params.append('activo', String(activo));
    if (tipo_calculo) params.append('tipo_calculo', tipo_calculo);
    
    const response = await api.get(`/aranceles/?${params.toString()}`);
    return response.data;
  },

  obtener: async (id: string): Promise<Arancel> => {
    const response = await api.get(`/aranceles/${id}`);
    return response.data;
  },

  crear: async (data: Partial<Arancel>): Promise<Arancel> => {
    const response = await api.post('/aranceles/', data);
    return response.data;
  },

  actualizar: async (id: string, data: Partial<Arancel>): Promise<Arancel> => {
    const response = await api.put(`/aranceles/${id}`, data);
    return response.data;
  },

  obtenerTiposTramite: async (): Promise<string[]> => {
    const response = await api.get<string[]>('/aranceles/tipos-tramite');
    return response.data;
  },

  eliminar: async (id: string): Promise<void> => {
    await api.delete(`/aranceles/${id}`);
  }
};
