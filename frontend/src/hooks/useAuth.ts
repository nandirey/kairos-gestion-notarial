import { useAuth as useAuthOriginal } from '../contexts/AuthContext';

export const useAuth = () => {
  return useAuthOriginal();
};
