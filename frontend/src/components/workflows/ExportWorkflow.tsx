import React from 'react';
import { Download } from 'lucide-react';
import './ExportWorkflow.css';

interface ExportWorkflowProps {
  workflow: any;
}

export const ExportWorkflow: React.FC<ExportWorkflowProps> = ({ workflow }) => {
  const handleExport = () => {
    // 🔥 Exportar solo la "receta", sin IDs de BD
    const exportData = {
      nombre: workflow.nombre || 'Workflow sin nombre',
      descripcion: workflow.descripcion || '',
      pasos: workflow.pasos.map((p: any) => ({
        id: p.id,
        nombre: p.nombre,
        descripcion: p.descripcion,
        tipo: p.tipo,
        configuracion: p.configuracion || {},
        siguiente: p.siguiente || []
      }))
    };

    const json = JSON.stringify(exportData, null, 2);
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${workflow.nombre?.replace(/\s+/g, '_') || 'workflow'}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <button className="btn-export-workflow btn-secondary" onClick={handleExport} title="Exportar Workflow a JSON">
      <Download size={16} />
      Exportar JSON
    </button>
  );
};
