import React, { useState } from 'react';
import { X, FileJson, Check } from 'lucide-react';
import { WORKFLOW_TEMPLATES } from './workflowTemplates';
import type { WorkflowTemplate } from './workflowTemplates';
import './TemplateSelector.css';

interface TemplateSelectorProps {
  isOpen: boolean;
  onClose: () => void;
  onSelect: (template: WorkflowTemplate) => void;
}

export const TemplateSelector: React.FC<TemplateSelectorProps> = ({
  isOpen,
  onClose,
  onSelect,
}) => {
  const [selectedId, setSelectedId] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSelect = () => {
    const template = WORKFLOW_TEMPLATES.find(t => t.id === selectedId);
    if (template) {
      onSelect(template);
      onClose();
    }
  };

  return (
    <div className="template-selector-overlay" onClick={onClose}>
      <div className="template-selector-modal glass-effect" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>📋 Templates de Workflow</h3>
          <button className="btn-close" onClick={onClose}>
            <X size={20} />
          </button>
        </div>

        <div className="modal-body">
          <p className="template-hint">
            Selecciona un template predefinido para comenzar tu workflow.
            Puedes modificarlo después de cargarlo.
          </p>

          <div className="template-grid">
            {WORKFLOW_TEMPLATES.map((template) => (
              <div
                key={template.id}
                className={`template-card ${selectedId === template.id ? 'selected' : ''}`}
                onClick={() => setSelectedId(template.id)}
              >
                <div className="template-icon">{template.icon}</div>
                <h4>{template.nombre}</h4>
                <p>{template.descripcion}</p>
                <span className="template-steps">
                  {template.pasos.length} pasos
                </span>
                {selectedId === template.id && (
                  <div className="template-check">
                    <Check size={16} />
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="modal-footer">
          <button className="btn-cancel" onClick={onClose}>
            Cancelar
          </button>
          <button
            className="btn-select-template btn-primary"
            onClick={handleSelect}
            disabled={!selectedId}
          >
            <FileJson size={16} />
            Cargar Template
          </button>
        </div>
      </div>
    </div>
  );
};
