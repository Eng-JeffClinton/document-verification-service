import { NavLink, Outlet } from 'react-router-dom';
import Brand from './Brand';
import { useAuth } from '../context/AuthContext';
import './AppLayout.css';

function NavItem({ to, children, end }) {
  return (
    <NavLink to={to} end={end} className={({ isActive }) => 'sidebar-link' + (isActive ? ' sidebar-link-active' : '')}>
      {children}
    </NavLink>
  );
}

export default function AppLayout() {
  const { staff, logout } = useAuth();
  const isPlatformAdmin = staff?.role === 'platform_admin';
  const isInstitutionAdmin = staff?.role === 'administrator';

  const initials = staff?.full_name
    ? staff.full_name
        .split(' ')
        .map((part) => part[0])
        .slice(0, 2)
        .join('')
        .toUpperCase()
    : '';

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <Brand />
        </div>

        <nav className="sidebar-nav">
          {isPlatformAdmin ? (
            <>
              <div className="sidebar-section-label">Platform</div>
              <NavItem to="/admin/institutions">Institutions</NavItem>
              <NavItem to="/admin/audit-log">Audit log</NavItem>
            </>
          ) : (
            <>
              <div className="sidebar-section-label">Workspace</div>
              <NavItem to="/app" end>
                Dashboard
              </NavItem>
              <NavItem to="/app/templates">Templates</NavItem>
              <NavItem to="/app/documents">Documents</NavItem>
              {isInstitutionAdmin && (
                <>
                  <div className="sidebar-section-label">Administration</div>
                  <NavItem to="/app/staff">Staff</NavItem>
                  <NavItem to="/app/payments">Payments</NavItem>
                  <NavItem to="/app/integrations">Integrations</NavItem>
                </>
              )}
            </>
          )}
          <div className="sidebar-section-label">General</div>
          <NavItem to="/verify">Public verification</NavItem>
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-user">
            <span className="sidebar-avatar">{initials}</span>
            <span className="sidebar-user-info">
              <span className="sidebar-user-name">{staff?.full_name}</span>
              <span className="sidebar-user-role">{staff?.role?.replace('_', ' ')}</span>
            </span>
          </div>
          <button className="btn btn-secondary btn-sm sidebar-logout" onClick={logout}>
            Log out
          </button>
        </div>
      </aside>

      <main className="app-content">
        <Outlet />
      </main>
    </div>
  );
}
