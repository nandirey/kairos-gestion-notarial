import React, { useState, useEffect } from 'react';
import { financeApi } from '../../api/finance';
import type { CatalogoArancel } from '../../api/finance';
import { Settings, Save, AlertCircle, RefreshCw } from 'lucide-react';
import './TariffConfig.css';

export const TariffConfig: React.FC = () => {
  const [aranceles, setAranceles] = useState<CatalogoArancel[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    cargarAranceles();
  }, []);

  const cargarAranceles = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await financeApi.obtenerAranceles();
      setAranceles(data);
    } catch (err) {
      setError('Error al cargar catálogo de aranceles');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleUpdate = (index: number, field: keyof CatalogoArancel, value: any) => {
    const nuevosAranceles = [...aranceles];
    nuevosAranceles[index] = {
      ...nuevosAranceles[index],
      [field]: value
    };
    setAranceles(nuevosAranceles);
  };

  const handleSave = async (arancel: CatalogoArancel) => {
    setSaving(arancel.tipo_tramite);
    try {
      await financeApi.actualizarArancel(arancel.tipo_tramite, {
        monto_base_ui: arancel.monto_base_ui,
        monto_minimo_ui: arancel.monto_minimo_ui,
        monto_maximo_ui: arancel.monto_maximo_ui,
        porcentaje_honorarios: arancel.porcentaje_honorarios,
        descripcion: arancel.descripcion
      });
      // Mostrar éxito o recargar
    } catch (err) {
      console.error("Error al guardar:", err);
      alert("No se pudo guardar el arancel");
    } finally {
      setSaving(null);
    }
  };

  if (loading) {
    return (
      <div className="tariff-loading">
        <RefreshCw className="animate-spin" size={32} />
        <span>Cargando configuración...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="tariff-error">
        <AlertCircle size={32} />
        <p>{error}</p>
        <button className="btn-save" onClick={cargarAranceles}>Reintentar</button>
      </div>
    );
  }

  return (
    <div className="tariff-config-container">
      <div className="tariff-header">
        <h1><Settings size={28} /> Configuración de Aranceles Notariales</h1>
        <p className="subtitle">
          Ajusta los honorarios base (en UI) y porcentajes para cada tipo de trámite.
        </p>
      </div>

      <div className="tariff-grid">
        {aranceles.map((arancel, index) => (
          <div key={arancel.id_arancel} className="tariff-card glass-effect">
            <div className="tariff-card-header">
              <h3>{arancel.tipo_tramite}</h3>
              <p>{arancel.descripcion || 'Sin descripción'}</p>
            </div>
            
            <div className="tariff-fields">
              <div className="field-group">
                <label>Monto Base (UI)</label>
                <input 
                  type="number" 
                  value={arancel.monto_base_ui} 
                  onChange={(e) => handleUpdate(index, 'monto_base_ui', parseFloat(e.target.value) || 0)}
                />
              </div>
              
              <div className="field-group">
                <label>Mínimo (UI)</label>
                <input 
                  type="number" 
                  value={arancel.monto_minimo_ui || ''} 
                  onChange={(e) => handleUpdate(index, 'monto_minimo_ui', parseFloat(e.target.value) || undefined)}
                  placeholder="Sin mínimo"
                />
              </div>
              
              <div className="field-group">
                <label>Porcentaje (%) sobre valor real</label>
                <input 
                  type="number" 
                  value={arancel.porcentaje_honorarios || ''} 
                  onChange={(e) => handleUpdate(index, 'porcentaje_honorarios', parseFloat(e.target.value) || undefined)}
                  placeholder="0.0"
                  step="0.1"
                />
              </div>
            </div>

            <div className="tariff-actions">
              <button 
                className="btn-save" 
                onClick={() => handleSave(arancel)}
                disabled={saving === arancel.tipo_tramite}
              >
                {saving === arancel.tipo_tramite ? <RefreshCw className="animate-spin" size={16} /> : <Save size={16} />}
                {saving === arancel.tipo_tramite ? 'Guardando...' : 'Guardar Cambios'}
              </button>
            </div>
          </div>
        ))}
        {aranceles.length === 0 && (
          <div style={{ color: 'var(--text-secondary)' }}>
            No hay aranceles configurados. Se pueden añadir automáticamente desde la API al arrancar.
          </div>
        )}
      </div>
    </div>
  );
};
