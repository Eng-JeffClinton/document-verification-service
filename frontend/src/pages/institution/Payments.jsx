import { useEffect, useState } from 'react';
import { api } from '../../api/client';

export default function Payments() {
  const [institution, setInstitution] = useState(null);
  const [payments, setPayments] = useState([]);
  const [form, setForm] = useState({ provider: 'mtn_momo', phone_number: '', credits: 10 });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const load = () => {
    api.get('/institutions/me').then(setInstitution);
    api.get('/institutions/payments').then(setPayments);
  };

  useEffect(() => {
    load();
  }, []);

  const purchase = async (e) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await api.post('/institutions/payments/purchase-credits', { ...form, credits: Number(form.credits) });
      load();
    } catch (err) {
      setError(err.detail || 'Payment failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page">
      <h1>Issuance Credits</h1>
      <p>Each document issuance spends one credit. Top up with Mobile Money (demonstration mode: no real funds are used).</p>

      {institution && (
        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <p className="muted">Current balance</p>
          <div style={{ fontSize: '2rem', fontWeight: 700 }}>{institution.issuance_credits} credits</div>
        </div>
      )}

      <form className="card row" onSubmit={purchase} style={{ marginBottom: '1.5rem', flexWrap: 'wrap' }}>
        {error && <div className="alert alert-error" style={{ width: '100%' }}>{error}</div>}
        <select value={form.provider} onChange={(e) => setForm({ ...form, provider: e.target.value })}>
          <option value="mtn_momo">MTN Mobile Money</option>
          <option value="orange_money">Orange Money</option>
        </select>
        <input
          required
          placeholder="Phone number"
          value={form.phone_number}
          onChange={(e) => setForm({ ...form, phone_number: e.target.value })}
        />
        <input
          required
          type="number"
          min={1}
          max={1000}
          value={form.credits}
          onChange={(e) => setForm({ ...form, credits: e.target.value })}
          style={{ width: 90 }}
        />
        <button className="btn btn-primary" type="submit" disabled={busy}>
          Buy credits
        </button>
      </form>

      <div className="card">
        <h3>Payment History</h3>
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>Provider</th>
              <th>Credits</th>
              <th>Amount (XAF)</th>
              <th>Status</th>
              <th>Reference</th>
            </tr>
          </thead>
          <tbody>
            {payments.map((p) => (
              <tr key={p.id}>
                <td className="muted">{new Date(p.created_at).toLocaleString()}</td>
                <td>{p.provider.replace('_', ' ')}</td>
                <td>{p.credits_purchased}</td>
                <td>{p.amount_xaf.toLocaleString()}</td>
                <td>
                  <span className={`badge ${p.status === 'success' ? 'badge-success' : p.status === 'failed' ? 'badge-danger' : 'badge-warning'}`}>
                    {p.status}
                  </span>
                </td>
                <td className="muted">{p.provider_reference || p.failure_reason || 'None'}</td>
              </tr>
            ))}
            {payments.length === 0 && (
              <tr>
                <td colSpan={6} className="muted">
                  No payments yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
