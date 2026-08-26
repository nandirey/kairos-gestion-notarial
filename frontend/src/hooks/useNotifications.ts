import { useState, useEffect, useRef } from 'react';
import type { Notificacion } from '../api/notificaciones';

export const useNotifications = (token: string | null) => {
  const [lastNotification, setLastNotification] = useState<Notificacion | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!token) {
      if (wsRef.current) {
        wsRef.current.close();
      }
      return;
    }

    const connect = () => {
      // Determinar la URL del WebSocket base
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      // Usamos el host actual pero asumiendo que el backend está en el puerto 10945 (o el configurado en apiClient)
      // Idealmente, se debería usar una variable de entorno para la URL de WS.
      const baseUrl = import.meta.env.VITE_WS_URL || `${protocol}//${window.location.hostname}:10945/api/v1`;
      
      const ws = new WebSocket(`${baseUrl}/notificaciones/ws?token=${token}`);

      ws.onopen = () => {
        setIsConnected(true);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'connected') {
            console.log('WebSocket notificaciones conectado');
          } else {
            setLastNotification(data as Notificacion);
          }
        } catch (e) {
          // Si no es JSON (ej. pong), ignorar
        }
      };

      ws.onclose = () => {
        setIsConnected(false);
        // Intentar reconectar después de 5 segundos
        setTimeout(connect, 5000);
      };

      ws.onerror = (error) => {
        console.error('Error en WebSocket de notificaciones:', error);
        ws.close();
      };

      wsRef.current = ws;
    };

    connect();

    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [token]);

  return { lastNotification, isConnected };
};
