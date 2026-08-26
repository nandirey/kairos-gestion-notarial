import { apiClient } from "./client";

export interface DashboardMetrics {
  periodo: string;
  fecha_inicio: string;
  fecha_actual: string;
  expedientes: {
    total: number;
    activos: number;
    completados: number;
    por_tipo: Record<string, number>;
    por_estado: Record<string, number>;
    tendencia: Array<{ fecha: string; cantidad: number }>;
    tasa_completado: number;
  };
  tareas: {
    total: number;
    pendientes: number;
    completadas: number;
    vencidas: number;
    por_prioridad: Record<string, number>;
    tasa_completado: number;
  };
  documentos: {
    total: number;
    pendientes: number;
    subidos_hoy: number;
  };
  actividad_reciente: Array<{
    id: string;
    tipo: string;
    descripcion: string;
    fecha: string;
    usuario: string;
    expediente: string;
  }>;
  financiero?: {
    total_ingresos: number;
    total_facturas: number;
    ingresos_cobrados: number;
    ingresos_pendientes: number;
    tendencia: Array<{ mes: string; ingresos: number }>;
  };
  workflow_metrics?: Array<{
    workflow_type: string;
    started: number;
    completed: number;
    avg_duration_seconds: number;
    sla_met: number;
    sla_breach: number;
  }>;
}

export const getDashboardMetrics = async (periodo: string = "30d"): Promise<DashboardMetrics> => {
  // Extract number of days from "30d" format
  const days = parseInt(periodo.replace(/\D/g, "")) || 30;
  
  // Call the new Analytics API
  const [kpisResponse, trendResponse, workflowMetricsResponse, dashboardResponse] = await Promise.all([
    apiClient.get(`/analytics/kpis?days=${days}`),
    apiClient.get(`/analytics/trend?metric=expedientes_created&days=${days}`),
    apiClient.get(`/analytics/workflow-metrics?days=${days}`),
    apiClient.get(`/dashboard/metrics?periodo=${periodo}`)
  ]);
  
  const analyticsKpis = kpisResponse.data.kpis;
  const analyticsTrend = trendResponse.data.data;
  const analyticsWorkflowMetrics = workflowMetricsResponse.data.data;
  const legacyData = dashboardResponse.data as DashboardMetrics;
  
  // Merge the new analytics data into the legacy format so the UI works seamlessly
  return {
    ...legacyData,
    expedientes: {
      ...legacyData.expedientes,
      total: analyticsKpis.expedientes_creados,
      completados: analyticsKpis.expedientes_completados,
      tendencia: analyticsTrend.map((t: any) => ({ fecha: t.date, cantidad: t.value }))
    },
    tareas: {
      ...legacyData.tareas,
      completadas: analyticsKpis.tareas_completadas
    },
    financiero: {
      ...legacyData.financiero,
      total_ingresos: analyticsKpis.ingresos_generados
    },
    workflow_metrics: analyticsWorkflowMetrics
  };
};
