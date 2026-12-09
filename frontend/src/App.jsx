import { Navigate, Route, Routes } from 'react-router-dom';
import PublicLayout from './components/PublicLayout';
import AppLayout from './components/AppLayout';
import ProtectedRoute from './components/ProtectedRoute';
import Login from './pages/Login';
import RegisterInstitution from './pages/RegisterInstitution';
import PublicVerify from './pages/PublicVerify';
import VerifyDetail from './pages/VerifyDetail';
import Dashboard from './pages/institution/Dashboard';
import Templates from './pages/institution/Templates';
import TemplateDesigner from './pages/institution/TemplateDesigner';
import Documents from './pages/institution/Documents';
import DocumentDetail from './pages/institution/DocumentDetail';
import Staff from './pages/institution/Staff';
import Payments from './pages/institution/Payments';
import Integrations from './pages/institution/Integrations';
import PendingInstitutions from './pages/admin/PendingInstitutions';
import AuditLog from './pages/admin/AuditLog';

export default function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route path="/" element={<Navigate to="/verify" replace />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register-institution" element={<RegisterInstitution />} />
        <Route path="/verify" element={<PublicVerify />} />
        <Route path="/verify/:documentId" element={<VerifyDetail />} />
      </Route>

      <Route
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/app" element={<Dashboard />} />
        <Route path="/app/templates" element={<Templates />} />
        <Route path="/app/templates/:templateId" element={<TemplateDesigner />} />
        <Route path="/app/documents" element={<Documents />} />
        <Route path="/app/documents/:documentId" element={<DocumentDetail />} />
        <Route path="/app/staff" element={<ProtectedRoute requireAdmin><Staff /></ProtectedRoute>} />
        <Route path="/app/payments" element={<ProtectedRoute requireAdmin><Payments /></ProtectedRoute>} />
        <Route path="/app/integrations" element={<ProtectedRoute requireAdmin><Integrations /></ProtectedRoute>} />

        <Route
          path="/admin/institutions"
          element={<ProtectedRoute requirePlatformAdmin><PendingInstitutions /></ProtectedRoute>}
        />
        <Route path="/admin/audit-log" element={<ProtectedRoute requirePlatformAdmin><AuditLog /></ProtectedRoute>} />
      </Route>

      <Route path="*" element={<Navigate to="/verify" replace />} />
    </Routes>
  );
}
