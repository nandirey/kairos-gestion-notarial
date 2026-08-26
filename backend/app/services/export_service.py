import io
from datetime import datetime
from typing import Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
import pandas as pd

from app.services.dashboard_service import DashboardService
from app.models.core import Usuario
from app.models.finance import Factura

class ExportService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def exportar_dashboard(
        self,
        usuario: Usuario,
        periodo: str,
        formato: str
    ) -> bytes:
        """
        Exporta los datos del dashboard en Excel o CSV.
        """
        # Obtener datos
        dashboard_service = DashboardService(self.db)
        metrics = await dashboard_service.obtener_metricas(usuario, periodo)
        
        # Preparar dataframes
        df_resumen = self._crear_df_resumen(metrics)
        df_expedientes = self._crear_df_expedientes(metrics)
        df_tareas = self._crear_df_tareas(metrics)
        df_financiero = self._crear_df_financiero(metrics)
        
        if formato == "excel":
            return self._exportar_excel(df_resumen, df_expedientes, df_tareas, df_financiero)
        else:
            return self._exportar_csv(df_resumen, df_expedientes, df_tareas, df_financiero)
            
    async def exportar_facturas(self, facturas: List[Factura], formato: str) -> bytes:
        """
        Exporta lista de facturas a CSV/Excel (usado por finance router).
        """
        data = {
            "ID Factura": [str(f.id_factura) for f in facturas],
            "Fecha": [f.fecha_emision.isoformat() for f in facturas],
            "Total": [float(f.total_pesos or 0) for f in facturas],
            "Estado": [f.estado for f in facturas],
            "Expediente": [str(f.id_expediente) if f.id_expediente else "" for f in facturas]
        }
        df = pd.DataFrame(data)
        
        if formato == "excel":
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Facturas', index=False)
            return output.getvalue()
        else:
            return df.to_csv(index=False).encode()
    
    def _crear_df_resumen(self, metrics: Dict[str, Any]) -> pd.DataFrame:
        """Crea el dataframe de resumen."""
        data = {
            "Métrica": [
                "Total Expedientes",
                "Expedientes Activos",
                "Expedientes Completados",
                "Tareas Pendientes",
                "Tareas Completadas",
                "Total Facturado",
                "Ingresos Cobrados",
                "Ingresos Pendientes"
            ],
            "Valor": [
                metrics.get("expedientes", {}).get("total", 0),
                metrics.get("expedientes", {}).get("activos", 0),
                metrics.get("expedientes", {}).get("completados", 0),
                metrics.get("tareas", {}).get("pendientes", 0),
                metrics.get("tareas", {}).get("completadas", 0),
                metrics.get("financiero", {}).get("total_ingresos", 0),
                metrics.get("financiero", {}).get("ingresos_cobrados", 0),
                metrics.get("financiero", {}).get("ingresos_pendientes", 0)
            ]
        }
        return pd.DataFrame(data)
    
    def _crear_df_expedientes(self, metrics: Dict[str, Any]) -> pd.DataFrame:
        """Crea el dataframe de expedientes."""
        por_estado = metrics.get("expedientes", {}).get("por_estado", {})
        data = {
            "Estado": list(por_estado.keys()),
            "Cantidad": list(por_estado.values())
        }
        return pd.DataFrame(data)
    
    def _crear_df_tareas(self, metrics: Dict[str, Any]) -> pd.DataFrame:
        """Crea el dataframe de tareas."""
        por_prioridad = metrics.get("tareas", {}).get("por_prioridad", {})
        data = {
            "Prioridad": list(por_prioridad.keys()),
            "Cantidad": list(por_prioridad.values())
        }
        return pd.DataFrame(data)
    
    def _crear_df_financiero(self, metrics: Dict[str, Any]) -> pd.DataFrame:
        """Crea el dataframe de finanzas."""
        tendencia = metrics.get("financiero", {}).get("tendencia", [])
        if not tendencia:
            return pd.DataFrame({"Mes": [], "Ingresos": []})
        
        data = {
            "Mes": [item["mes"] for item in tendencia],
            "Ingresos": [item["ingresos"] for item in tendencia]
        }
        return pd.DataFrame(data)
    
    def _exportar_excel(self, *dataframes) -> bytes:
        """Exporta a Excel con múltiples hojas."""
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            dataframes[0].to_excel(writer, sheet_name='Resumen', index=False)
            dataframes[1].to_excel(writer, sheet_name='Expedientes', index=False)
            dataframes[2].to_excel(writer, sheet_name='Tareas', index=False)
            dataframes[3].to_excel(writer, sheet_name='Financiero', index=False)
        return output.getvalue()
    
    def _exportar_csv(self, *dataframes) -> bytes:
        """Exporta a CSV combinado."""
        # Combinar todos los dataframes en uno solo para CSV
        combined = pd.concat(dataframes, ignore_index=True)
        return combined.to_csv(index=False).encode()
