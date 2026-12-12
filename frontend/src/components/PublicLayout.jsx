import { NavLink, Outlet } from 'react-router-dom';
import Brand from './Brand';
import { useAuth } from '../context/AuthContext';
import './PublicLayout.css';

export default function PublicLayout() {
  const { staff } = useAuth();

  return (
    <div className="public-shell">
      <header className="public-header">
        <div className="public-header-inner">
          <NavLink to="/verify" className="brand-link">
            <Brand />
          </NavLink>
          <nav className="public-nav">
            <NavLink to="/verify" className="public-nav-link">
              Verify a document
            </NavLink>
            {!staff && (
              <NavLink to="/register-institution" className="public-nav-link">
                Register your institution
              </NavLink>
            )}
          </nav>
          <NavLink to={staff ? (staff.role === 'platform_admin' ? '/admin/institutions' : '/app') : '/login'} className="btn btn-primary btn-sm">
            {staff ? 'Open dashboard' : 'Staff login'}
          </NavLink>
        </div>
      </header>
      <main>
        <Outlet />
      </main>
    </div>
  );
}
