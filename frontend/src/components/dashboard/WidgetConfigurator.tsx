import React, { useState } from 'react';
import { Settings, X, Check } from 'lucide-react';
import './WidgetConfigurator.css';

export interface WidgetConfig {
  id: string;
  label: string;
  visible: boolean;
}

interface WidgetConfiguratorProps {
  widgets: WidgetConfig[];
  onSave: (config: WidgetConfig[]) => void;
}

export const WidgetConfigurator: React.FC<WidgetConfiguratorProps> = ({
  widgets,
  onSave
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const [config, setConfig] = useState<WidgetConfig[]>(widgets);

  const handleToggle = (id: string) => {
    setConfig(prev =>
      prev.map(w => w.id === id ? { ...w, visible: !w.visible } : w)
    );
  };

  const handleSave = () => {
    onSave(config);
    setIsOpen(false);
  };

  return (
    <>
      <button className="btn-secondary" onClick={() => setIsOpen(true)}>
        <Settings size={18} />
        <span>Personalizar</span>
      </button>

      {isOpen && (
        <div className="modal-overlay" onClick={() => setIsOpen(false)}>
          <div className="modal-content glass-panel" onClick={(e) => e.stopPropagation()} style={{ maxWidth: '400px', padding: '1.5rem' }}>
            <div className="modal-header">
              <h3 style={{ margin: 0, fontSize: '1.1rem', color: 'var(--text-primary)' }}>📊 Personalizar Dashboard</h3>
              <button className="btn-close" onClick={() => setIsOpen(false)}>
                <X size={20} />
              </button>
            </div>

            <div className="modal-body">
              <p className="config-hint" style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '1rem' }}>
                Selecciona qué widgets quieres ver en tu dashboard.
              </p>
              <div className="widget-list">
                {config.map((widget) => (
                  <div
                    key={widget.id}
                    className={`widget-item ${widget.visible ? 'active' : ''}`}
                    onClick={() => handleToggle(widget.id)}
                  >
                    <span className="widget-label">{widget.label}</span>
                    <div className="widget-check">
                      {widget.visible ? (
                        <Check size={18} className="check-active" />
                      ) : (
                        <span className="check-empty">○</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="modal-actions">
              <button className="btn-secondary" onClick={() => setIsOpen(false)}>
                Cancelar
              </button>
              <button className="btn-primary" onClick={handleSave}>
                Guardar cambios
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
