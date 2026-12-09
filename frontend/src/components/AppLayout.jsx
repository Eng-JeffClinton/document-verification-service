import { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import Brand from './Brand';
import { useAuth } from '../context/AuthContext';
import './AppLayout.css';

function NavItem({ to, children, end, onNavigate }) {
  return (
    <NavLink
      to={to}
      end={end}
      onClick={onNavigate}
      className={({ isActive }) => 'sidebar-link' + (isActive ? ' sidebar-link-active' : '')}
    >
      {children}
    </NavLink>
  );
}

export default function AppLayout() {
  const { staff, logout } = useAuth();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);
  const isPlatformAdmin = staff?.role === 'platform_admin';
  const isInstitutionAdmin = staff?.role === 'administrator';

  // Close the mobile drawer automatically whenever the route changes.
  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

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
      <header className="mobile-topbar">
        <button
          className="mobile-menu-button"
          aria-label="Open navigation"
          onClick={() => setMobileOpen(true)}
        >
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
            <path d="M3 5h14M3 10h14M3 15h14" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
          </svg>
        </button>
        <Brand size={18} />
      </header>

      {mobileOpen && <div className="sidebar-backdrop" onClick={() => setMobileOpen(false)} />}

      <aside className={'sidebar' + (mobileOpen ? ' sidebar-open' : '')}>
        <div className="sidebar-brand">
          <Brand />
          <button className="mobile-close-button" aria-label="Close navigation" onClick={() => setMobileOpen(false)}>
            <svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true">
              <path d="M4 4l10 10M14 4L4 14" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
            </svg>
          </button>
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
