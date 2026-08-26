import React from 'react';
import { useRegisterSW } from 'virtual:pwa-register/react';
import './ReloadPrompt.css';

export const ReloadPrompt: React.FC = () => {
  const {
    offlineReady: [offlineReady, setOfflineReady],
    needRefresh: [needRefresh, setNeedRefresh],
    updateServiceWorker,
  } = useRegisterSW({
    onRegistered(r) {
      console.log('SW Registered: ' + r);
    },
    onRegisterError(error) {
      console.log('SW registration error', error);
    },
  });

  const close = () => {
    setOfflineReady(false);
    setNeedRefresh(false);
  };

  if (!offlineReady && !needRefresh) return null;

  return (
    <div className="ReloadPrompt-container">
      <div className="ReloadPrompt-toast glass-effect">
        <div className="ReloadPrompt-message">
          {offlineReady
            ? <span>La aplicación está lista para usarse sin conexión.</span>
            : <span>Nueva versión disponible. Clica para actualizar.</span>}
        </div>
        <div className="ReloadPrompt-buttons">
          {needRefresh && (
            <button className="ReloadPrompt-toast-button primary" onClick={() => updateServiceWorker(true)}>
              Actualizar
            </button>
          )}
          <button className="ReloadPrompt-toast-button" onClick={() => close()}>
            Cerrar
          </button>
        </div>
      </div>
    </div>
  );
};
