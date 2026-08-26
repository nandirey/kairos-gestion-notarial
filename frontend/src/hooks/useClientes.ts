import { useState, useEffect } from 'react';
import { clientesApi } from '../api/clientes';
import type { Cliente } from '../api/clientes';
import toast from 'react-hot-toast';

export const useClientes = () => {
  const [clientes, setClientes] = useState<Cliente[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchClientes = async (search?: string, activos_solo: boolean = true) => {
    try {
      setLoading(true);
      const data = await clientesApi.getAll(search, activos_solo);
      setClientes(data);
    } catch (error: any) {
      toast.error('Error al cargar clientes');
      console.error("Error getAll:", error.response?.data || error.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClientes();
  }, []);

  const obtenerCliente = async (id: string) => {
    try {
      return await clientesApi.getById(id);
    } catch (error: any) {
      console.error("Error al obtener cliente:", error.response?.data || error.message);
      throw error;
    }
  };

  const crearCliente = async (data: Partial<Cliente>) => {
    try {
      const response = await clientesApi.create(data);
      toast.success('Cliente creado correctamente');
      await fetchClientes(); // Refresh list
      return response;
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Error al crear cliente');
      throw error;
    }
  };

  const actualizarCliente = async (id: string, data: Partial<Cliente>) => {
    try {
      const response = await clientesApi.update(id, data);
      toast.success('Cliente actualizado correctamente');
      await fetchClientes(); // Refresh list
      return response;
    } catch (error: any) {
      toast.error('Error al actualizar cliente');
      throw error;
    }
  };

  const eliminarCliente = async (id: string) => {
    try {
      await clientesApi.delete(id);
      toast.success('Cliente eliminado correctamente');
      await fetchClientes(); // Refresh list
    } catch (error: any) {
      toast.error('Error al eliminar cliente');
      throw error;
    }
  };

  return {
    clientes,
    loading,
    refetch: fetchClientes,
    obtenerCliente,
    crearCliente,
    actualizarCliente,
    eliminarCliente
  };
};
