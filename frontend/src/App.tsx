import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Suspense, lazy } from 'react';
import { Toaster } from 'react-hot-toast';
import { AuthProvider } from './contexts/AuthContext';
import { Layout } from './components/common/Layout';
import { Login } from './pages/Login';
import { Dashboard } from './pages/Dashboard';
import { Expedientes } from './pages/Expedientes';
import { ExpedienteDetail } from './pages/ExpedienteDetail';
import { ExpedienteCreate } from './pages/ExpedienteCreate';
import { Clientes } from './pages/Clientes';
const FinanceDashboard = lazy(() => import('./pages/FinanceDashboard').then(m => ({ default: m.FinanceDashboard })));
import { InvoiceList } from './components/Finance/InvoiceList';
import ArancelesConfig from './pages/ArancelesConfig';
const FacturaDetallePage = lazy(() => import('./pages/FacturaDetalle'));
import Profesionales from './pages/Profesionales';
import { ServiciosTerceros } from './pages/ServiciosTerceros';
import { ServicioDetail } from './pages/ServicioDetail';
import { UsuariosList } from './pages/UsuariosList';
import { MisTareas } from './pages/MisTareas';
import ProtocolEditor from './pages/ProtocolEditor';
const ProtocolStudio = lazy(() => import('./pages/ProtocolStudio').then(m => ({ default: m.ProtocolStudio })));
const Reportes = lazy(() => import('./pages/Reportes'));
import { Configuracion } from './pages/Configuracion';
import { ParametrosConfig } from './pages/ParametrosConfig';
import { AuditoriaList } from './pages/AuditoriaList';
import { Perfil } from './pages/Perfil';
import { ReloadPrompt } from './components/common/ReloadPrompt';

function App() {
  return (
    <AuthProvider>
      <ReloadPrompt />
      <Router>
        <Routes>
          <Route path="/login" element={<Login />} />
          
          <Route path="/" element={
            <Suspense fallback={
              <div className="flex h-screen w-screen items-center justify-center">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
              </div>
            }>
              <Layout />
            </Suspense>
          }>
            <Route index element={<Dashboard />} />
            <Route path="expedientes" element={<Expedientes />} />
            <Route path="expedientes/nuevo" element={<ExpedienteCreate />} />
            <Route path="expedientes/:id" element={<ExpedienteDetail />} />
            <Route path="clientes" element={<Clientes />} />
            <Route path="profesionales" element={<Profesionales />} />
            <Route path="servicios-terceros" element={<ServiciosTerceros />} />
            <Route path="servicios-terceros/:id" element={<ServicioDetail />} />
            <Route path="finanzas" element={<FinanceDashboard />} />
            <Route path="aranceles" element={<ArancelesConfig />} />
            <Route path="facturas" element={<InvoiceList />} />
            <Route path="facturas/:id" element={<FacturaDetallePage />} />
            <Route path="usuarios" element={<UsuariosList />} />
            <Route path="mis-tareas" element={<MisTareas />} />
            <Route path="tareas" element={<Navigate to="/mis-tareas" replace />} />
            <Route path="protocolos/:id/editor" element={<ProtocolEditor />} />
            <Route path="configuracion/workflows" element={<ProtocolStudio />} />
            <Route path="configuracion/workflows/:id" element={<ProtocolStudio />} />
            <Route path="reportes" element={<Reportes />} />
            <Route path="configuracion" element={<Configuracion />} />
            <Route path="configuracion/parametros" element={<ParametrosConfig />} />
            <Route path="configuracion/auditoria" element={<AuditoriaList />} />
            <Route path="perfil" element={<Perfil />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </Router>
      
      <Toaster 
        position="top-right"
        toastOptions={{
          className: 'glass-panel',
          style: {
            background: 'var(--bg-secondary)',
            color: 'var(--text-primary)',
            border: '1px solid var(--border-color)',
          },
        }}
      />
    </AuthProvider>
  );
}

export default App;
