import { NavLink } from 'react-router-dom';
import { Home, Folder, Plus, Bell } from 'lucide-react';
import './MobileActionBar.css';

export const MobileActionBar = () => {
  return (
    <nav className="mobile-action-bar mobile-only">
      <NavLink to="/" className={({ isActive }) => `action-item ${isActive ? 'active' : ''}`}>
        <Home size={20} />
        <span>Inicio</span>
      </NavLink>
      <NavLink to="/expedientes" className={({ isActive }) => `action-item ${isActive ? 'active' : ''}`}>
        <Folder size={20} />
        <span>Expedientes</span>
      </NavLink>
      <NavLink to="/expedientes/nuevo" className="action-item primary">
        <Plus size={24} />
      </NavLink>
      <NavLink to="/mis-tareas" className={({ isActive }) => `action-item ${isActive ? 'active' : ''}`}>
        <Bell size={20} />
        <span>Tareas</span>
      </NavLink>
    </nav>
  );
};
