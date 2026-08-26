import { useState, useEffect } from 'react';
import { expedientesApi } from '../api/expedientes';
import type { Expediente } from '../api/expedientes';
import toast from 'react-hot-toast';

export const useExpedientes = () => {
  const [expedientes, setExpedientes] = useState<Expediente[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchExpedientes = async (incluir_cancelados: boolean = false) => {
    try {
      setLoading(true);

      // Intentar obtener de la API real
      try {
        const data = await expedientesApi.getAll(incluir_cancelados);
        setExpedientes(data);
      } catch (e: any) {
        toast.error('Error al cargar expedientes desde la API');
        console.error("Error completo getAll:", e.response?.data || e.message);
        throw e;
      }
    } catch (error) {
      toast.error('Error al cargar expedientes');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchExpedientes();
  }, []);

  const obtenerExpediente = async (id: string) => {
    try {
      return await expedientesApi.getById(id);
    } catch (error: any) {
      console.error("Error al obtener expediente:", error.response?.data || error.message);
      throw error;
    }
  };

  const crearExpediente = async (data: any) => {
    try {
      const response = await expedientesApi.create(data);
      toast.success('Expediente creado correctamente');
      return response;
    } catch (error) {
      toast.error('Error al crear expediente');
      throw error;
    }
  };

  return { expedientes, loading, refetch: fetchExpedientes, obtenerExpediente, crearExpediente };
};
