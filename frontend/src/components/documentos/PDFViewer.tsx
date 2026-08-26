import React, { useState } from 'react';
import { Document, Page, pdfjs } from 'react-pdf';
import { ChevronLeft, ChevronRight, Download, X, Loader2 } from 'lucide-react';
import 'react-pdf/dist/Page/AnnotationLayer.css';
import 'react-pdf/dist/Page/TextLayer.css';
import './PDFViewer.css';

// 🔥 Configuración VITAL para Vite
pdfjs.GlobalWorkerOptions.workerSrc = new URL(
  'pdfjs-dist/build/pdf.worker.min.mjs',
  import.meta.url,
).toString();

interface PDFViewerProps {
  url: string;
  filename: string;
  onClose: () => void;
  onDownload?: () => void;
}

export const PDFViewer: React.FC<PDFViewerProps> = ({
  url,
  filename,
  onClose,
  onDownload
}) => {
  const [numPages, setNumPages] = useState<number>(0);
  const [pageNumber, setPageNumber] = useState<number>(1);
  const [loading, setLoading] = useState(true);

  const onDocumentLoadSuccess = ({ numPages }: { numPages: number }) => {
    setNumPages(numPages);
    setLoading(false);
  };

  const handleDownload = () => {
    if (onDownload) {
      onDownload();
    } else {
      window.open(url, '_blank');
    }
  };

  return (
    <div className="pdf-viewer-overlay" onClick={onClose}>
      <div className="pdf-viewer-modal" onClick={(e) => e.stopPropagation()}>
        {/* Header */}
        <div className="pdf-viewer-header">
          <div className="pdf-info">
            <span className="pdf-title">{filename}</span>
            {numPages > 0 && (
              <span className="pdf-pages">
                Página {pageNumber} de {numPages}
              </span>
            )}
          </div>
          <div className="pdf-actions">
            <button className="pdf-btn" onClick={handleDownload}>
              <Download size={18} />
              Descargar
            </button>
            <button className="pdf-btn-close" onClick={onClose}>
              <X size={24} />
            </button>
          </div>
        </div>

        {/* Document */}
        <div className="pdf-viewer-content">
          {loading && (
            <div className="pdf-loading">
              <Loader2 size={40} className="animate-spin" />
              <span>Cargando documento...</span>
            </div>
          )}
          
          <Document
            file={url}
            onLoadSuccess={onDocumentLoadSuccess}
            loading={<div className="pdf-loading-text">Cargando PDF...</div>}
            error={<div className="pdf-error">Error al cargar el PDF. Verifica que el archivo exista.</div>}
          >
            <Page 
              pageNumber={pageNumber}
              renderTextLayer={true}
              renderAnnotationLayer={true}
            />
          </Document>
        </div>

        {/* Footer */}
        {numPages > 1 && (
          <div className="pdf-viewer-footer">
            <button
              className="nav-btn"
              disabled={pageNumber <= 1}
              onClick={() => setPageNumber(prev => prev - 1)}
            >
              <ChevronLeft size={20} />
            </button>
            <span className="page-indicator">
              {pageNumber} / {numPages}
            </span>
            <button
              className="nav-btn"
              disabled={pageNumber >= numPages}
              onClick={() => setPageNumber(prev => prev + 1)}
            >
              <ChevronRight size={20} />
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
