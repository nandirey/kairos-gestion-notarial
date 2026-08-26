import { apiClient } from './client';

export interface Cliente {
  id_cliente: string;
  tipo_persona: 'fisica' | 'juridica';
  tipo_documento: string;
  numero_documento: string;
  nombre: string;
  apellido: string;
  razon_social?: string;
  email?: string;
  telefono?: string;
  telefono_alternativo?: string;
  direccion?: string;
  localidad?: string;
  departamento?: string;
  codigo_postal?: string;
  pais?: string;
  fecha_nacimiento?: string;
  nacionalidad?: string;
  estado_civil?: string;
  profesion?: string;
  banco?: string;
  cbu?: string;
  activo: boolean;
  nombre_completo?: string; // from backend @property
}

export const clientesApi = {
  getAll: (search?: string, activos_solo: boolean = true) => 
    apiClient.get<Cliente[]>('/clientes/', { params: { search, activos_solo } }).then(res => res.data),
    
  getById: (id: string) => 
    apiClient.get<Cliente>(`/clientes/${id}`).then(res => res.data),
    
  create: (data: Partial<Cliente>) => 
    apiClient.post<Cliente>('/clientes/', data).then(res => res.data),
    
  update: (id: string, data: Partial<Cliente>) => 
    apiClient.patch<Cliente>(`/clientes/${id}`, data).then(res => res.data),
    
  delete: (id: string) => 
    apiClient.delete(`/clientes/${id}`).then(res => res.data)
};
