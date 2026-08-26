// src/api/auth.ts
import { apiClient } from './client';

export const authApi = {
  login: async (username: string, password: string) => {
    const data = `username=${encodeURIComponent(username)}&password=${encodeURIComponent(password)}`;
    const response = await apiClient.post('/auth/login', data, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded'
      }
    });
    return response.data;
  },

  register: async (data: { nombre: string; email: string; password: string }) => {
    const response = await apiClient.post('/auth/register', data);
    return response.data;
  },

  me: async () => {
    const response = await apiClient.get('/usuarios/me');
    return response.data;
  },
};
