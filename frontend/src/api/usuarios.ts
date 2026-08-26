// src/api/usuarios.ts
import { apiClient } from './client';

export interface Usuario {
    id_usuario: string;
    nombre: string;
    apellido: string;
    email: string;
    rol: string;
    activo: boolean;
    verificado: boolean;
    fecha_creacion: string;
    fecha_ultimo_acceso?: string;
    telefono?: string;
    cargo?: string;
    especialidad?: string;
    foto_perfil?: string;
    permisos?: Record<string, string[]>;
}

export interface UsuarioCreate {
    nombre: string;
    apellido: string;
    email: string;
    password?: string;
    rol: string;
    telefono?: string;
    cargo?: string;
    especialidad?: string;
}

export const usuariosApi = {
    listar: async (params?: any): Promise<Usuario[]> => {
        const response = await apiClient.get('/usuarios', { params });
        return response.data.items || response.data;
    },
    crear: async (data: UsuarioCreate): Promise<Usuario> => {
        const response = await apiClient.post('/usuarios', data);
        return response.data;
    },
    actualizar: async (id: string, data: any): Promise<Usuario> => {
        const response = await apiClient.patch(`/usuarios/${id}`, data);
        return response.data;
    },
    obtenerPreferencias: async (): Promise<{ preferencias: PreferenciasNotificacion }> => {
        const response = await apiClient.get('/usuarios/me/preferencias');
        return response.data;
    },
    actualizarPreferencias: async (data: PreferenciasNotificacion): Promise<any> => {
        const response = await apiClient.patch('/usuarios/me/preferencias', data);
        return response.data;
    }
};

export interface PreferenciasNotificacion {
    email: boolean;
    push: boolean;
    eventos?: Record<string, boolean>;
}
