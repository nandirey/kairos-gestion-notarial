import { apiClient } from './client';

export interface MetricasFinancieras {
  periodo: string;
  valor_ui: number;
  ingresos: {
    total_pesos: number;
    total_ui: number;
    por_tipo: Record<string, number>;
    tendencia: { periodo: string; ingresos: number }[];
  };
  facturas: {
    emitidas: number;
    pagadas: number;
    vencidas: number;
  };
  cuentas_cobrar: {
    total_pesos: number;
    total_ui: number;
    vencidas: number;
  };
  total_facturado_pesos: number;
  total_facturado_ui: number;
}

export interface CatalogoArancel {
  id_arancel: string;
  tipo_tramite: string;
  descripcion?: string;
  monto_base_ui: number;
  monto_minimo_ui?: number;
  monto_maximo_ui?: number;
  porcentaje_honorarios?: number;
  porcentaje_sobre_ui?: number;
  activo: boolean;
  fecha_actualizacion: string;
}

export interface Factura {
  id_factura: string;
  id_expediente: string;
  id_cliente: string;
  numero_factura: string;
  numero_cfe?: string;
  cliente_nombre: string;
  estado: string;
  fecha_emision: string;
  subtotal_ui: number;
  iva_ui: number;
  total_ui: number;
  subtotal_pesos: number;
  iva_pesos: number;
  total_pesos: number;
  valor_ui: number;
}

export interface FacturaDetalleItem {
  concepto: string;
  cantidad: number;
  precio_unitario_ui: number;
  precio_unitario_pesos: number;
  subtotal_ui: number;
  subtotal_pesos: number;
}

export interface HistorialCFE {
  fecha: string;
  estado: string;
  codigo?: string;
  mensaje?: string;
}

export interface FacturaDetalle extends Factura {
  fecha_vencimiento?: string;
  cliente_documento?: string;
  cliente_direccion?: string;
  emisor_nombre?: string;
  emisor_ruc?: string;
  emisor_direccion?: string;
  detalles: FacturaDetalleItem[];
  historial_cfe: HistorialCFE[];
}

export const financeApi = {
  obtenerMetricas: async (periodo: string = 'month'): Promise<MetricasFinancieras> => {
    const response = await apiClient.get(`/finance/metricas?periodo=${periodo}`);
    return response.data;
  },
  obtenerAranceles: async (): Promise<CatalogoArancel[]> => {
    const response = await apiClient.get('/finance/aranceles');
    return response.data;
  },
  actualizarArancel: async (tipoTramite: string, datos: Partial<CatalogoArancel>): Promise<CatalogoArancel> => {
    const response = await apiClient.put(`/finance/aranceles/${tipoTramite}`, datos);
    return response.data;
  },
  listarFacturas: async (): Promise<Factura[]> => {
    const response = await apiClient.get('/finance/facturas');
    return response.data;
  },
  generarFactura: async (datos: {
    id_expediente: string;
    valor_inmueble?: number;
    ajuste_manual_ui?: number;
    razon_ajuste?: string;
  }): Promise<Factura> => {
    const response = await apiClient.post('/finance/facturas', datos);
    return response.data;
  },
  exportarFacturasCSV: async (): Promise<void> => {
    const response = await apiClient.get('/finance/facturas/exportar?formato=csv', {
      responseType: 'blob'
    });
    
    // Crear enlace temporal para descargar
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `facturas_export_${new Date().getTime()}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  },
  obtenerFactura: async (id: string): Promise<FacturaDetalle> => {
    const response = await apiClient.get(`/finance/facturas/${id}`);
    return response.data;
  },
  descargarPDF: async (id: string): Promise<void> => {
    const response = await apiClient.get(`/finance/facturas/${id}/pdf`, {
      responseType: 'blob'
    });
    
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `factura-${id}.pdf`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  },
  reenviarCFE: async (id: string): Promise<{ status: string; message: string }> => {
    const response = await apiClient.post(`/finance/facturas/${id}/reenviar`);
    return response.data;
  },
  anularFactura: async (id: string): Promise<{ status: string; message: string }> => {
    const response = await apiClient.post(`/finance/facturas/${id}/anular`);
    return response.data;
  },
  enviarFacturaEmail: async (id: string, email?: string): Promise<{ status: string; message: string }> => {
    const response = await apiClient.post(`/finance/facturas/${id}/email`, { email });
    return response.data;
  }
};
