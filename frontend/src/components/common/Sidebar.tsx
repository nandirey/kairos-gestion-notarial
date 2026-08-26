import { NavLink } from 'react-router-dom';
import { LayoutDashboard, FileText, CheckSquare, Settings, LogOut, Users, DollarSign, Briefcase, BarChart3, User, X } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';

interface SidebarProps {
  isOpen?: boolean;
  onClose?: () => void;
}

export const Sidebar = ({ isOpen = false, onClose }: SidebarProps) => {
  const { logout, user } = useAuth();

  return (
    <aside className={`sidebar glass-panel ${isOpen ? 'open' : ''}`}>
      <div className="sidebar-logo">
        <div className="logo-icon-small">
          <FileText size={24} />
        </div>
        <h2>Notarial</h2>
        {isOpen && (
          <button className="close-button mobile-only" onClick={onClose} style={{ marginLeft: 'auto', background: 'transparent', border: 'none', color: 'var(--text-primary)' }}>
            <X size={24} />
          </button>
        )}
      </div>

      <nav className="sidebar-nav">
        <NavLink to="/" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <LayoutDashboard size={20} />
          <span>Dashboard</span>
        </NavLink>
        <NavLink to="/expedientes" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <FileText size={20} />
          <span>Expedientes</span>
        </NavLink>
        <NavLink to="/clientes" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Users size={20} />
          <span>Clientes</span>
        </NavLink>
        <NavLink to="/profesionales" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Users size={20} />
          <span>Profesionales</span>
        </NavLink>
        <NavLink to="/servicios-terceros" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Briefcase size={20} />
          <span>Servicios (B2B)</span>
        </NavLink>
        <NavLink to="/finanzas" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <DollarSign size={20} />
          <span>Finanzas</span>
        </NavLink>
        <NavLink to="/facturas" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <FileText size={20} />
          <span>Facturas</span>
        </NavLink>
        <NavLink to="/reportes" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <BarChart3 size={20} />
          <span>Reportes</span>
        </NavLink>
        <NavLink to="/mis-tareas" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <CheckSquare size={20} />
          <span>Mis Tareas</span>
        </NavLink>
      </nav>

      <div className="sidebar-footer">
        <NavLink to="/perfil" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <User size={20} />
          <span>Mi Perfil</span>
        </NavLink>
        {user?.rol === 'ADMINISTRADOR' || user?.rol === 'GERENTE' ? (
          <NavLink to="/configuracion" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <Settings size={20} />
            <span>Configuración</span>
          </NavLink>
        ) : null}
        <button onClick={logout} className="nav-item logout-btn">
          <LogOut size={20} />
          <span>Cerrar Sesión</span>
        </button>
      </div>
    </aside>
  );
};
