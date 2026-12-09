import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../../api/client';
import { useAuth } from '../../context/AuthContext';

const STATUS_BADGE = {
  pending: 'badge-warning',
  approved: 'badge-success',
  rejected: 'badge-danger',
  suspended: 'badge-danger',
};

export default function Dashboard() {
  const { staff } = useAuth();
  const [institution, setInstitution] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    api.get('/institutions/me').then(setInstitution).catch((e) => setError(e.detail));
    api.get('/documents').then(setDocuments).catch(() => {});
  }, []);

  const counts = documents.reduce((acc, d) => {
    acc[d.status] = (acc[d.status] || 0) + 1;
    return acc;
  }, {});

  return (
    <div className="page">
      <h1>Welcome, {staff.full_name}</h1>
      {error && <div className="alert alert-error">{error}</div>}

      {institution && (
        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <div className="row-between">
            <h2 style={{ margin: 0 }}>{institution.name}</h2>
            <span className={`badge ${STATUS_BADGE[institution.status]}`}>{institution.status}</span>
          </div>
          {institution.status === 'pending' && (
            <div className="alert alert-info" style={{ marginTop: '0.75rem' }}>
              Waiting on platform administrator approval. You can design templates now, but
              issuing documents is disabled until you're approved.
            </div>
          )}
          <p className="muted" style={{ marginTop: '0.75rem' }}>
            Issuance credits remaining: <strong>{institution.issuance_credits}</strong>
          </p>
        </div>
      )}

      <div className="card">
        <h2>Document Activity</h2>
        <div className="row" style={{ gap: '1.5rem', flexWrap: 'wrap' }}>
          {['draft', 'pending_approval', 'approved', 'issued', 'revoked', 'superseded'].map((status) => (
            <div key={status}>
              <div style={{ fontSize: '1.6rem', fontWeight: 700 }}>{counts[status] || 0}</div>
              <div className="muted">{status.replace('_', ' ')}</div>
            </div>
          ))}
        </div>
        <div className="row" style={{ marginTop: '1.25rem' }}>
          <Link className="btn btn-primary btn-sm" to="/app/documents">
            Manage documents
          </Link>
          <Link className="btn btn-secondary btn-sm" to="/app/templates">
            Manage templates
          </Link>
        </div>
      </div>
    </div>
  );
}
