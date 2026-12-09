import { useEffect, useState } from 'react';
import { api } from '../../api/client';

export default function Integrations() {
  const [apiKeys, setApiKeys] = useState([]);
  const [webhooks, setWebhooks] = useState([]);
  const [keyLabel, setKeyLabel] = useState('');
  const [newKey, setNewKey] = useState(null);
  const [webhookUrl, setWebhookUrl] = useState('');
  const [newSecret, setNewSecret] = useState(null);

  const load = () => {
    api.get('/institutions/api-keys').then(setApiKeys);
    api.get('/institutions/webhooks').then(setWebhooks);
  };

  useEffect(() => {
    load();
  }, []);

  const createKey = async (e) => {
    e.preventDefault();
    const result = await api.post('/institutions/api-keys', { label: keyLabel });
    setNewKey(result.raw_key);
    setKeyLabel('');
    load();
  };

  const revokeKey = async (id) => {
    await api.post(`/institutions/api-keys/${id}/revoke`);
    load();
  };

  const createWebhook = async (e) => {
    e.preventDefault();
    const result = await api.post('/institutions/webhooks', { url: webhookUrl });
    setNewSecret(result.secret);
    setWebhookUrl('');
    load();
  };

  const deactivateWebhook = async (id) => {
    await api.post(`/institutions/webhooks/${id}/deactivate`);
    load();
  };

  return (
    <div className="page">
      <h1>Integrations</h1>
      <p>API keys let your school system create draft documents directly (still reviewed and signed by staff). Webhooks notify your systems when documents are issued or revoked.</p>

      <div className="card" style={{ marginBottom: '1.5rem' }}>
        <h3>API Keys</h3>
        {newKey && (
          <div className="alert alert-success" style={{ wordBreak: 'break-all' }}>
            Copy this now. It will not be shown again: <code>{newKey}</code>
          </div>
        )}
        <form className="row" onSubmit={createKey} style={{ marginBottom: '1rem' }}>
          <input required placeholder="Label, e.g. Sample SIS" value={keyLabel} onChange={(e) => setKeyLabel(e.target.value)} />
          <button className="btn btn-primary btn-sm" type="submit">
            Create key
          </button>
        </form>
        <table>
          <thead>
            <tr>
              <th>Label</th>
              <th>Prefix</th>
              <th>Last used</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {apiKeys.map((k) => (
              <tr key={k.id}>
                <td>{k.label}</td>
                <td>
                  <code>{k.key_prefix}…</code>
                </td>
                <td className="muted">{k.last_used_at ? new Date(k.last_used_at).toLocaleString() : 'never'}</td>
                <td>
                  <span className={`badge ${k.revoked_at ? 'badge-danger' : 'badge-success'}`}>
                    {k.revoked_at ? 'revoked' : 'active'}
                  </span>
                </td>
                <td>
                  {!k.revoked_at && (
                    <button className="btn btn-danger btn-sm" onClick={() => revokeKey(k.id)}>
                      Revoke
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h3>Webhooks</h3>
        {newSecret && (
          <div className="alert alert-success" style={{ wordBreak: 'break-all' }}>
            Signing secret, copy this now: <code>{newSecret}</code>
          </div>
        )}
        <form className="row" onSubmit={createWebhook} style={{ marginBottom: '1rem' }}>
          <input required type="url" placeholder="https://your-system.example/webhook" value={webhookUrl} onChange={(e) => setWebhookUrl(e.target.value)} style={{ flex: 1 }} />
          <button className="btn btn-primary btn-sm" type="submit">
            Add webhook
          </button>
        </form>
        <table>
          <thead>
            <tr>
              <th>URL</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {webhooks.map((w) => (
              <tr key={w.id}>
                <td style={{ wordBreak: 'break-all' }}>{w.url}</td>
                <td>
                  <span className={`badge ${w.is_active ? 'badge-success' : 'badge-neutral'}`}>
                    {w.is_active ? 'active' : 'deactivated'}
                  </span>
                </td>
                <td>
                  {w.is_active && (
                    <button className="btn btn-danger btn-sm" onClick={() => deactivateWebhook(w.id)}>
                      Deactivate
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
