import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { API_BASE, api, getToken } from '../../api/client';

const STATUS_BADGE = {
  draft: 'badge-neutral',
  pending_approval: 'badge-warning',
  approved: 'badge-warning',
  issued: 'badge-success',
  revoked: 'badge-danger',
  superseded: 'badge-neutral',
};

export default function DocumentDetail() {
  const { documentId } = useParams();
  const navigate = useNavigate();
  const [doc, setDoc] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [rejectNote, setRejectNote] = useState('');
  const [showReject, setShowReject] = useState(false);
  const [revokeReason, setRevokeReason] = useState('');
  const [showRevoke, setShowRevoke] = useState(false);
  const [replaceData, setReplaceData] = useState('');
  const [showReplace, setShowReplace] = useState(false);

  const load = () => api.get(`/documents/${documentId}`).then(setDoc);

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [documentId]);

  const run = async (action) => {
    setError('');
    setBusy(true);
    try {
      await action();
      await load();
    } catch (err) {
      setError(err.detail || 'Action failed');
    } finally {
      setBusy(false);
    }
  };

  if (!doc) return <div className="page">Loading…</div>;

  return (
    <div className="page" style={{ maxWidth: 640 }}>
      <p>
        <Link to="/app/documents">&larr; Back to documents</Link>
      </p>
      <div className="row-between">
        <h1>Document</h1>
        <span className={`badge ${STATUS_BADGE[doc.status]}`}>{doc.status.replace('_', ' ')}</span>
      </div>
      {error && <div className="alert alert-error">{error}</div>}

      <div className="card stack" style={{ marginBottom: '1.5rem' }}>
        <table>
          <tbody>
            {Object.entries(doc.data || {}).map(([k, v]) => (
              <tr key={k}>
                <th>{k.replaceAll('_', ' ')}</th>
                <td>{String(v)}</td>
              </tr>
            ))}
            {doc.short_code && (
              <tr>
                <th>Short code</th>
                <td>
                  <code>{doc.short_code}</code>
                </td>
              </tr>
            )}
            {doc.sha256_hash && (
              <tr>
                <th>SHA-256</th>
                <td style={{ wordBreak: 'break-all' }}>
                  <code>{doc.sha256_hash}</code>
                </td>
              </tr>
            )}
            {doc.blockchain_tx_hash && (
              <tr>
                <th>Blockchain tx</th>
                <td style={{ wordBreak: 'break-all' }}>
                  <code>{doc.blockchain_tx_hash}</code>
                </td>
              </tr>
            )}
            {doc.review_note && (
              <tr>
                <th>Reviewer note</th>
                <td>{doc.review_note}</td>
              </tr>
            )}
            {doc.revoke_reason && (
              <tr>
                <th>Revoke reason</th>
                <td>{doc.revoke_reason}</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="row" style={{ marginBottom: '1rem' }}>
        {doc.status === 'draft' && (
          <button className="btn btn-primary" disabled={busy} onClick={() => run(() => api.post(`/documents/${documentId}/submit`))}>
            Submit for approval
          </button>
        )}
        {doc.status === 'pending_approval' && (
          <>
            <button className="btn btn-primary" disabled={busy} onClick={() => run(() => api.post(`/documents/${documentId}/approve`))}>
              Approve
            </button>
            <button className="btn btn-secondary" onClick={() => setShowReject((v) => !v)}>
              Reject
            </button>
          </>
        )}
        {doc.status === 'approved' && (
          <button className="btn btn-primary" disabled={busy} onClick={() => run(() => api.post(`/documents/${documentId}/issue`))}>
            Issue (sign &amp; anchor)
          </button>
        )}
        {doc.status === 'issued' && (
          <>
            <a className="btn btn-secondary" href={`/documents/${documentId}/download`} onClick={(e) => downloadWithAuth(e, documentId)}>
              Download PDF
            </a>
            <button className="btn btn-danger" onClick={() => setShowRevoke((v) => !v)}>
              Revoke
            </button>
            <button className="btn btn-secondary" onClick={() => setShowReplace((v) => !v)}>
              Replace / Correct
            </button>
            <Link className="btn btn-secondary" to={`/verify/${documentId}?code=${doc.short_code}`}>
              View public result
            </Link>
          </>
        )}
        {doc.status === 'revoked' && (
          <button className="btn btn-secondary" onClick={() => setShowReplace((v) => !v)}>
            Replace / Correct
          </button>
        )}
      </div>

      {showReject && (
        <form
          className="card stack"
          onSubmit={(e) => {
            e.preventDefault();
            run(() => api.post(`/documents/${documentId}/reject`, { note: rejectNote })).then(() => setShowReject(false));
          }}
        >
          <div className="field">
            <label>Reason for sending back to draft</label>
            <textarea required rows={2} value={rejectNote} onChange={(e) => setRejectNote(e.target.value)} />
          </div>
          <button className="btn btn-danger btn-sm" type="submit">
            Confirm reject
          </button>
        </form>
      )}

      {showRevoke && (
        <form
          className="card stack"
          onSubmit={(e) => {
            e.preventDefault();
            run(() => api.post(`/documents/${documentId}/revoke`, { reason: revokeReason })).then(() => setShowRevoke(false));
          }}
        >
          <div className="field">
            <label>Reason for revocation</label>
            <textarea required rows={2} value={revokeReason} onChange={(e) => setRevokeReason(e.target.value)} />
          </div>
          <button className="btn btn-danger btn-sm" type="submit">
            Confirm revoke
          </button>
        </form>
      )}

      {showReplace && (
        <form
          className="card stack"
          onSubmit={(e) => {
            e.preventDefault();
            run(async () => {
              const data = JSON.parse(replaceData || JSON.stringify(doc.data));
              const replacement = await api.post(`/documents/${documentId}/replace`, { data });
              navigate(`/app/documents/${replacement.id}`);
            });
          }}
        >
          <div className="field">
            <label>Corrected data (JSON)</label>
            <textarea rows={5} defaultValue={JSON.stringify(doc.data, null, 2)} onChange={(e) => setReplaceData(e.target.value)} />
          </div>
          <button className="btn btn-primary btn-sm" type="submit">
            Create corrected draft
          </button>
        </form>
      )}
    </div>
  );
}

async function downloadWithAuth(e, documentId) {
  e.preventDefault();
  const response = await fetch(`${API_BASE}/documents/${documentId}/download`, {
    headers: { Authorization: `Bearer ${getToken()}` },
  });
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${documentId}.pdf`;
  a.click();
  URL.revokeObjectURL(url);
}
