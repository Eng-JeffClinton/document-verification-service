import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../../api/client';

const STATUS_BADGE = {
  draft: 'badge-neutral',
  pending_approval: 'badge-warning',
  approved: 'badge-warning',
  issued: 'badge-success',
  revoked: 'badge-danger',
  superseded: 'badge-neutral',
};

export default function Documents() {
  const [documents, setDocuments] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [showNew, setShowNew] = useState(false);
  const [templateId, setTemplateId] = useState('');
  const [dataText, setDataText] = useState('{\n  "holder_name": ""\n}');
  const [error, setError] = useState('');

  const load = () => api.get('/documents').then(setDocuments);

  useEffect(() => {
    load();
    api.get('/templates').then(setTemplates);
  }, []);

  const createDraft = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const data = JSON.parse(dataText);
      await api.post('/documents', { template_id: templateId, data });
      setShowNew(false);
      load();
    } catch (err) {
      setError(err.detail || err.message || 'Could not create draft (check the JSON data)');
    }
  };

  return (
    <div className="page">
      <div className="row-between">
        <h1>Documents</h1>
        <button className="btn btn-primary" onClick={() => setShowNew((v) => !v)}>
          {showNew ? 'Cancel' : '+ New Draft'}
        </button>
      </div>

      {showNew && (
        <form className="card stack" onSubmit={createDraft} style={{ marginBottom: '1.5rem' }}>
          {error && <div className="alert alert-error">{error}</div>}
          <div className="field">
            <label>Template</label>
            <select required value={templateId} onChange={(e) => setTemplateId(e.target.value)}>
              <option value="">Select a template…</option>
              {templates.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>Document data (JSON, keys should match your template's bound fields)</label>
            <textarea rows={6} value={dataText} onChange={(e) => setDataText(e.target.value)} />
          </div>
          <button className="btn btn-primary" type="submit">
            Create draft
          </button>
        </form>
      )}

      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Holder</th>
              <th>Status</th>
              <th>Short code</th>
              <th>Created</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {documents.map((d) => (
              <tr key={d.id}>
                <td>{d.data?.holder_name || Object.values(d.data || {})[0] || 'Untitled'}</td>
                <td>
                  <span className={`badge ${STATUS_BADGE[d.status]}`}>{d.status.replace('_', ' ')}</span>
                </td>
                <td>{d.short_code ? <code>{d.short_code}</code> : 'Not issued'}</td>
                <td className="muted">{new Date(d.created_at).toLocaleDateString()}</td>
                <td>
                  <Link className="btn btn-secondary btn-sm" to={`/app/documents/${d.id}`}>
                    Open
                  </Link>
                </td>
              </tr>
            ))}
            {documents.length === 0 && (
              <tr>
                <td colSpan={5} className="muted">
                  No documents yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
