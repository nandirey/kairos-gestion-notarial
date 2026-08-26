import { createContext, useContext, useState, useEffect, type ReactNode } from 'react';
import { authApi } from '../api/auth';
import { setToken, removeToken, getToken } from '../utils/storage';
import toast from 'react-hot-toast';

interface User {
  id_usuario: string;
  nombre: string;
  email: string;
  rol: string;
}

interface AuthContextType {
  user: User | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (nombre: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  isAuthenticated: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const getErrorMessage = (error: any, fallback: string) => {
  if (!error?.response) {
    return `${fallback} (Error de Red: ${error?.message || 'Servidor inalcanzable'})`;
  }
  const detail = error?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length > 0) return detail[0].msg || fallback;
  if (detail?.message) return detail.message;
  return fallback;
};

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const initializeAuth = async () => {
      const token = getToken();
      if (token) {
        try {
          const userData = await authApi.me() as User;
          setUser(userData);
        } catch (error) {
          console.error("Error al verificar token", error);
          removeToken();
        }
      }
      setLoading(false);
    };

    initializeAuth();
  }, []);

  const login = async (username: string, password: string) => {
    try {
      setLoading(true);
      const data = await authApi.login(username, password) as any;
      setToken(data.access_token);
      
      const userData = await authApi.me() as User;
      setUser(userData);
      toast.success('¡Bienvenido de nuevo!');
    } catch (error) {
      toast.error(getErrorMessage(error, 'Credenciales incorrectas'));
      throw error;
    } finally {
      setLoading(false);
    }
  };

  const register = async (nombre: string, email: string, password: string) => {
    try {
      setLoading(true);
      await authApi.register({ nombre, email, password });
    } catch (error) {
      setLoading(false);
      toast.error(getErrorMessage(error, 'No se pudo crear la cuenta'));
      throw error;
    }

    try {
      await login(email, password);
    } catch (error) {
      // Login will show its own error toast, so we just throw it here
      throw error;
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    removeToken();
    setUser(null);
    window.location.href = '/login';
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, isAuthenticated: !!user }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
