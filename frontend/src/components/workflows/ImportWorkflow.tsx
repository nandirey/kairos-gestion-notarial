import React, { useState, useRef } from 'react';
import { Upload, AlertCircle, X } from 'lucide-react';
import './ImportWorkflow.css';

interface ImportWorkflowProps {
  isOpen: boolean;
  onClose: () => void;
  onImport: (data: any) => void;
}

export const ImportWorkflow: React.FC<ImportWorkflowProps> = ({
  isOpen,
  onClose,
  onImport
}) => {
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [preview, setPreview] = useState<any>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selected = e.target.files?.[0];
    if (!selected) return;

    setFile(selected);
    setError(null);

    const reader = new FileReader();
    reader.onload = (event) => {
      try {
        const json = JSON.parse(event.target?.result as string);
        
        // Validación básica
        if (!json.pasos || !Array.isArray(json.pasos)) {
          setError('El JSON debe contener un array "pasos"');
          return;
        }
        
        setPreview(json);
      } catch (err) {
        setError('El archivo no es un JSON válido');
      }
    };
    reader.readAsText(selected);
  };

  const handleImport = () => {
    if (!preview) return;
    onImport(preview);
    setFile(null);
    setPreview(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="import-modal-overlay" onClick={onClose}>
      <div className="import-modal glass-effect" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>📂 Importar Workflow</h3>
          <button className="btn-close" onClick={onClose}>
            <X size={20} />
          </button>
        </div>

        <div className="modal-body">
          <p className="import-description">
            Selecciona un archivo JSON con la definición del workflow.
            Podrás revisarlo visualmente antes de guardar.
          </p>

          <div className="import-area">
            <input
              ref={fileInputRef}
              type="file"
              accept=".json"
              onChange={handleFileSelect}
              style={{ display: 'none' }}
            />
            <button 
              className="btn-select-file"
              onClick={() => fileInputRef.current?.click()}
            >
              <Upload size={20} />
              {file ? 'Cambiar archivo' : 'Seleccionar archivo JSON'}
            </button>

            {file && (
              <div className="file-info">
                <span className="file-name">📄 {file.name}</span>
                <span className="file-size">({(file.size / 1024).toFixed(1)} KB)</span>
              </div>
            )}
          </div>

          {error && (
            <div className="import-error">
              <AlertCircle size={16} />
              <span>{error}</span>
            </div>
          )}

          {preview && (
            <div className="preview-section">
              <h4>📋 Vista Previa</h4>
              <div className="preview-info">
                <span><strong>Nombre:</strong> {preview.nombre || '(sin nombre)'}</span>
                <span><strong>Descripción:</strong> {preview.descripcion || '(sin descripción)'}</span>
                <span><strong>Pasos:</strong> {preview.pasos?.length || 0}</span>
              </div>
              <div className="preview-pasos">
                {preview.pasos?.map((paso: any, index: number) => (
                  <span key={index} className="preview-paso">
                    {index + 1}. {paso.nombre || paso.id} ({paso.tipo || 'unknown'})
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="modal-footer">
          <button className="btn-cancel" onClick={onClose}>
            Cancelar
          </button>
          <button
            className="btn-import"
            onClick={handleImport}
            disabled={!preview}
          >
            Cargar en el Editor
          </button>
        </div>
      </div>
    </div>
  );
};
