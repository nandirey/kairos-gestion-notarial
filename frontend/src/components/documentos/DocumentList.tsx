import React, { useRef } from 'react';
import { FileText, Download, Upload, CheckCircle, Clock, AlertCircle, Eye } from 'lucide-react';
import type { Documento } from '../../api/documentos';
import { PDFViewer } from './PDFViewer';
import './DocumentList.css';

interface DocumentListProps {
  documentos: Documento[];
  onSubir: (file: File) => void;
}

export const DocumentList: React.FC<DocumentListProps> = ({ documentos, onSubir }) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [selectedDoc, setSelectedDoc] = React.useState<Documento | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      onSubir(e.target.files[0]);
    }
  };

  const getStatusIcon = (estado: string) => {
    switch (estado) {
      case 'Validado': return <CheckCircle size={16} className="status-icon-validado" />;
      case 'Observado': return <AlertCircle size={16} className="status-icon-observado" />;
      default: return <Clock size={16} className="status-icon-pendiente" />;
    }
  };

  return (
    <div className="document-list-container">
      <div className="document-list-header">
        <input 
          type="file" 
          ref={fileInputRef} 
          style={{ display: 'none' }} 
          onChange={handleFileChange}
        />
        <button className="btn-upload" onClick={() => fileInputRef.current?.click()}>
          <Upload size={16} /> Subir Documento
        </button>
      </div>

      <div className="document-list">
        {documentos.length === 0 ? (
          <div className="empty-docs">
            <p>No hay documentos adjuntos</p>
            <span>Sube un archivo para comenzar</span>
          </div>
        ) : (
          documentos.map((doc) => (
            <div key={doc.id_documento} className="doc-item">
              <div className="doc-icon">
                <FileText size={24} />
              </div>
              <div className="doc-content">
                <span className="doc-title">{doc.nombre_archivo}</span>
                <div className="doc-meta">
                  <span className="doc-date">
                    {new Date(doc.fecha_creacion).toLocaleDateString()}
                  </span>
                  <span className={`doc-status status-${doc.estado_validacion.toLowerCase()}`}>
                    {getStatusIcon(doc.estado_validacion)}
                    {doc.estado_validacion}
                  </span>
                </div>
              </div>
              <div className="doc-actions">
                <button 
                  className="btn-view" 
                  title="Ver Documento"
                  onClick={() => setSelectedDoc(doc)}
                >
                  <Eye size={18} />
                </button>
                <button 
                  className="btn-download" 
                  title="Descargar"
                  onClick={() => window.open(`http://localhost:8000${doc.versiones?.[0]?.url_archivo || ''}`, '_blank')}
                >
                  <Download size={18} />
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      {selectedDoc && selectedDoc.versiones && selectedDoc.versiones.length > 0 && (
        <PDFViewer 
          url={`http://localhost:8000${selectedDoc.versiones[0].url_archivo}`}
          filename={selectedDoc.nombre_archivo}
          onClose={() => setSelectedDoc(null)}
          onDownload={() => window.open(`http://localhost:8000${selectedDoc.versiones?.[0]?.url_archivo || ''}`, '_blank')}
        />
      )}
    </div>
  );
};
