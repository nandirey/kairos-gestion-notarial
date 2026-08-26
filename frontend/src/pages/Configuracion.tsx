import React from 'react';
import { useAuth } from '../hooks/useAuth';
import { 
  Users, 
  DollarSign, 
  GitBranch, 
  Settings, 
  ClipboardList,
  Lock
} from 'lucide-react';
import { Navigate } from 'react-router-dom';
import './Configuracion.css';

interface ConfigCard {
  title: string;
  description: string;
  icon: React.ElementType;
  path: string;
  roles: string[];  // roles que pueden ver esta tarjeta
}

export const Configuracion: React.FC = () => {
  const { user } = useAuth();
  
  const cards: ConfigCard[] = [
    {
      title: '👥 Usuarios y Roles',
      description: 'Gestionar usuarios, roles y permisos del sistema',
      icon: Users,
      path: '/usuarios',
      roles: ['ADMINISTRADOR', 'GERENTE']
    },
    {
      title: '💰 Aranceles',
      description: 'Configurar honorarios y precios por tipo de trámite',
      icon: DollarSign,
      path: '/aranceles',
      roles: ['ADMINISTRADOR', 'GERENTE']
    },
    {
      title: '🔄 Workflows',
      description: 'Diseñar y publicar workflows visuales (No-Code)',
      icon: GitBranch,
      path: '/configuracion/workflows',
      roles: ['ADMINISTRADOR', 'GERENTE']
    },
    {
      title: '📋 Parámetros',
      description: 'Configurar valores globales (UI, plazos, etc.)',
      icon: Settings,
      path: '/configuracion/parametros',
      roles: ['ADMINISTRADOR']
    },
    {
      title: '📜 Auditoría',
      description: 'Visualizar el historial de acciones del sistema',
      icon: ClipboardList,
      path: '/configuracion/auditoria',
      roles: ['ADMINISTRADOR']
    }
  ];

  // Verificar acceso
  if (user?.rol === 'NOTARIO' || user?.rol === 'ASISTENTE') {
    return <Navigate to="/" replace />;
  }

  const cardsVisibles = cards.filter(card => 
    card.roles.includes(user?.rol || '')
  );

  return (
    <div className="configuracion-page">
      <div className="page-header">
        <h1>⚙️ Configuración</h1>
        <p className="subtitle">Centro de administración de la plataforma</p>
      </div>

      <div className="config-grid">
        {cardsVisibles.map((card) => {
          const Icon = card.icon;
          return (
            <div 
              key={card.path}
              className="config-card glass-effect"
              onClick={() => window.location.href = card.path}
            >
              <div className="card-icon">
                <Icon size={32} />
              </div>
              <h3>{card.title}</h3>
              <p>{card.description}</p>
              <span className="card-arrow">→</span>
            </div>
          );
        })}
      </div>

      {cardsVisibles.length === 0 && (
        <div className="config-empty">
          <Lock size={48} />
          <p>No tienes acceso a ninguna configuración</p>
          <span>Contacta al administrador para obtener permisos</span>
        </div>
      )}
    </div>
  );
};
