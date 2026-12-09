import { NavLink, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import './Layout.css';

function NavItem({ to, children }) {
  return (
    <NavLink to={to} className={({ isActive }) => 'nav-link' + (isActive ? ' nav-link-active' : '')}>
      {children}
    </NavLink>
  );
}

export default function Layout() {
  const { staff, logout } = useAuth();
  const isPlatformAdmin = staff?.role === 'platform_admin';
  const isInstitutionAdmin = staff?.role === 'administrator';

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-header-inner">
          <span className="brand">Document Verification Service</span>
          <nav className="main-nav">
            {isPlatformAdmin && (
              <>
                <NavItem to="/admin/institutions">Institutions</NavItem>
                <NavItem to="/admin/audit-log">Audit Log</NavItem>
              </>
            )}
            {!isPlatformAdmin && staff && (
              <>
                <NavItem to="/app">Dashboard</NavItem>
                <NavItem to="/app/templates">Templates</NavItem>
                <NavItem to="/app/documents">Documents</NavItem>
                {isInstitutionAdmin && <NavItem to="/app/staff">Staff</NavItem>}
                {isInstitutionAdmin && <NavItem to="/app/payments">Payments</NavItem>}
                {isInstitutionAdmin && <NavItem to="/app/integrations">Integrations</NavItem>}
              </>
            )}
            <NavItem to="/verify">Public Verify</NavItem>
          </nav>
          <div className="header-right">
            {staff ? (
              <>
                <span className="muted">{staff.full_name} &middot; {staff.role}</span>
                <button className="btn btn-secondary btn-sm" onClick={logout}>
                  Log out
                </button>
              </>
            ) : (
              <NavLink to="/login" className="btn btn-primary btn-sm">
                Staff Login
              </NavLink>
            )}
          </div>
        </div>
      </header>
      <main>
        <Outlet />
      </main>
    </div>
  );
}
