import { useEffect, useState } from 'react';
import { api } from '../../api/client';

export default function AuditLog() {
  const [entries, setEntries] = useState([]);
  const [chainStatus, setChainStatus] = useState(null);

  const load = () => api.get('/admin/audit-log').then(setEntries);

  useEffect(() => {
    load();
  }, []);

  const verifyChain = async () => {
    const result = await api.get('/admin/audit-log/verify-chain');
    setChainStatus(result);
  };

  return (
    <div className="page" style={{ maxWidth: 900 }}>
      <div className="row-between">
        <h1>Platform Audit Log</h1>
        <button className="btn btn-secondary btn-sm" onClick={verifyChain}>
          Verify chain integrity
        </button>
      </div>

      {chainStatus && (
        <div className={`alert ${chainStatus.intact ? 'alert-success' : 'alert-error'}`}>
          {chainStatus.intact
            ? `Chain intact across ${chainStatus.entries_checked} entries.`
            : `Chain broken at entry #${chainStatus.broken_at_entry_id}. The log may have been tampered with.`}
        </div>
      )}

      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Time</th>
              <th>Action</th>
              <th>Institution</th>
              <th>Document</th>
              <th>Details</th>
            </tr>
          </thead>
          <tbody>
            {entries.map((e) => (
              <tr key={e.id}>
                <td className="muted">{new Date(e.created_at).toLocaleString()}</td>
                <td>
                  <code>{e.action}</code>
                </td>
                <td className="muted">{e.institution_id ? e.institution_id.slice(0, 8) : 'None'}</td>
                <td className="muted">{e.document_id ? e.document_id.slice(0, 8) : 'None'}</td>
                <td className="muted" style={{ maxWidth: 320, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {JSON.stringify(e.details)}
                </td>
              </tr>
            ))}
            {entries.length === 0 && (
              <tr>
                <td colSpan={5} className="muted">
                  No audit entries yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
