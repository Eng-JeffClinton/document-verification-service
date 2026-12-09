import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../../api/client';

export default function Templates() {
  const navigate = useNavigate();
  const [templates, setTemplates] = useState([]);
  const [name, setName] = useState('');
  const [busy, setBusy] = useState(false);

  const load = () => api.get('/templates').then(setTemplates);

  useEffect(() => {
    load();
  }, []);

  const create = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const template = await api.post('/templates', { name, layout: { page_size: 'A4', elements: [] } });
      navigate(`/app/templates/${template.id}`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page">
      <h1>Document Templates</h1>
      <p>Design the layout for certificates, transcripts, or attestations: position text fields, logos, and the QR code.</p>

      <form className="card row" onSubmit={create} style={{ marginBottom: '1.5rem' }}>
        <input
          required
          placeholder="New template name, e.g. Bachelor Certificate"
          value={name}
          onChange={(e) => setName(e.target.value)}
          style={{ flex: 1, padding: '0.55rem 0.7rem', border: '1px solid var(--color-border)', borderRadius: 8 }}
        />
        <button className="btn btn-primary" type="submit" disabled={busy || !name}>
          Create &amp; design
        </button>
      </form>

      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Description</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {templates.map((t) => (
              <tr key={t.id}>
                <td>{t.name}</td>
                <td className="muted">{t.description || 'No description'}</td>
                <td>
                  <span className={`badge ${t.is_active ? 'badge-success' : 'badge-neutral'}`}>
                    {t.is_active ? 'active' : 'inactive'}
                  </span>
                </td>
                <td>
                  <Link className="btn btn-secondary btn-sm" to={`/app/templates/${t.id}`}>
                    Edit
                  </Link>
                </td>
              </tr>
            ))}
            {templates.length === 0 && (
              <tr>
                <td colSpan={4} className="muted">
                  No templates yet. Create one above.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
