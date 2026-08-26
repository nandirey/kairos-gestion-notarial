import { Search, User as UserIcon, Menu } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { NotificationCenter } from '../layout/NotificationCenter';

interface HeaderProps {
  onMenuClick?: () => void;
}

export const Header = ({ onMenuClick }: HeaderProps) => {
  const { user } = useAuth();

  return (
    <header className="top-header glass-panel">
      <button className="menu-button mobile-only" onClick={onMenuClick}>
        <Menu size={24} />
      </button>
      <div className="search-bar">
        <Search size={20} className="text-muted" />
        <input type="text" placeholder="Buscar expedientes..." />
      </div>

      <div className="header-actions">
        <NotificationCenter />
        
        <div className="user-profile">
          <div className="avatar">
            <UserIcon size={20} />
          </div>
          <div className="user-info">
            <span className="user-name">{user?.nombre || 'Usuario'}</span>
            <span className="user-role">{user?.rol || 'Usuario'}</span>
          </div>
        </div>
      </div>
    </header>
  );
};
