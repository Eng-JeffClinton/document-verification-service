import { Navigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function ProtectedRoute({ children, requireAdmin = false, requirePlatformAdmin = false }) {
  const { staff, loading } = useAuth();

  if (loading) return <div className="page">Loading…</div>;
  if (!staff) return <Navigate to="/login" replace />;
  if (requirePlatformAdmin && staff.role !== 'platform_admin') return <Navigate to="/app" replace />;
  if (requireAdmin && staff.role !== 'administrator' && staff.role !== 'platform_admin') {
    return <Navigate to="/app" replace />;
  }
  return children;
}
