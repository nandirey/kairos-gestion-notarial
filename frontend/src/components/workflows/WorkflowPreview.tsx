import React from 'react';
import { Code, CheckCircle, AlertCircle, X } from 'lucide-react';
import type { WorkflowDefinition } from '../../api/workflowDefinitions';
import './WorkflowPreview.css';

interface WorkflowPreviewProps {
  workflow: WorkflowDefinition;
  compilationResult: any;
  onToggle: () => void;
  isVisible: boolean;
}

export const WorkflowPreview: React.FC<WorkflowPreviewProps> = ({
  workflow,
  compilationResult,
  onToggle,
  isVisible
}) => {
  if (!isVisible) {
    return (
      <button className="btn-toggle-preview" onClick={onToggle}>
        <Code size={18} />
        Ver JSON
      </button>
    );
  }

  return (
    <div className="preview-panel">
      <div className="panel-header">
        <h4>📊 Preview JSON</h4>
        <button className="btn-close-panel" onClick={onToggle}>
          <X size={18} />
        </button>
      </div>

      <div className="panel-body">
        {compilationResult && (
          <div className={`compilation-status ${compilationResult.success ? 'success' : 'error'}`}>
            {compilationResult.success ? (
              <>
                <CheckCircle size={16} />
                <span>Compilación Exitosa (ID: {compilationResult.compiled_id})</span>
              </>
            ) : (
              <>
                <AlertCircle size={16} />
                <div className="error-details">
                  <span>Errores de compilación:</span>
                  <ul>
                    {compilationResult.errors?.map((err: string, idx: number) => (
                      <li key={idx}>{err}</li>
                    ))}
                  </ul>
                </div>
              </>
            )}
          </div>
        )}

        <div className="json-container">
          <pre>
            {JSON.stringify(workflow, null, 2)}
          </pre>
        </div>
      </div>
    </div>
  );
};
