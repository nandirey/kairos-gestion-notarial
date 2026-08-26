import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { Scale } from 'lucide-react';
import './Login.css';

export const Login = () => {
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [nombre, setNombre] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      if (mode === 'register') {
        await register(nombre, username, password);
      } else {
        await login(username, password);
      }
      navigate('/'); // Redirect to dashboard
    } catch (error) {
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-container">
      <div className="login-card glass-panel">
        <div className="login-header">
          <div className="logo-container">
            <Scale className="logo-icon" size={40} />
          </div>
          <h1>Plataforma Notarial</h1>
          <p>
            {mode === 'login'
              ? 'Ingrese sus credenciales para acceder'
              : 'Cree una cuenta para comenzar'}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="login-form">
          {mode === 'register' && (
            <div className="form-group">
              <label htmlFor="nombre">Nombre</label>
              <input
                id="nombre"
                type="text"
                value={nombre}
                onChange={(e) => setNombre(e.target.value)}
                placeholder="Ej. Juan Pérez"
                required
              />
            </div>
          )}

          <div className="form-group">
            <label htmlFor="username">Email o Usuario</label>
            <input
              id="username"
              type={mode === 'register' ? 'email' : 'text'}
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Ej. juan@ejemplo.com"
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="password">Contraseña</label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
            />
          </div>

          <button type="submit" className="btn-primary" disabled={loading}>
            {loading
              ? mode === 'login' ? 'Iniciando...' : 'Creando cuenta...'
              : mode === 'login' ? 'Iniciar Sesión' : 'Registrarse'}
          </button>
        </form>

        <div className="login-footer">
          {mode === 'login' ? (
            <span>
              ¿No tenés cuenta?{' '}
              <button className="link-button" onClick={() => setMode('register')}>
                Registrarse
              </button>
            </span>
          ) : (
            <span>
              ¿Ya tenés cuenta?{' '}
              <button className="link-button" onClick={() => setMode('login')}>
                Iniciar Sesión
              </button>
            </span>
          )}
        </div>
      </div>
    </div>
  );
};
