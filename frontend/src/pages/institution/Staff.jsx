import { useEffect, useState } from 'react';
import { api } from '../../api/client';
import { useAuth } from '../../context/AuthContext';

export default function Staff() {
  const { staff: me } = useAuth();
  const [staff, setStaff] = useState([]);
  const [form, setForm] = useState({ full_name: '', email: '', password: '', role: 'preparer' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const load = () => api.get('/institutions/staff').then(setStaff);

  useEffect(() => {
    load();
  }, []);

  const create = async (e) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await api.post('/institutions/staff', form);
      setForm({ full_name: '', email: '', password: '', role: 'preparer' });
      load();
    } catch (err) {
      setError(err.detail || 'Could not create staff account');
    } finally {
      setBusy(false);
    }
  };

  const deactivate = async (id) => {
    await api.post(`/institutions/staff/${id}/deactivate`);
    load();
  };

  return (
    <div className="page">
      <h1>Staff</h1>
      <p>Preparers draft documents; approvers sign off on them (never their own); administrators manage the institution.</p>

      <form className="card row" onSubmit={create} style={{ marginBottom: '1.5rem', flexWrap: 'wrap' }}>
        {error && <div className="alert alert-error" style={{ width: '100%' }}>{error}</div>}
        <input required placeholder="Full name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
        <input required type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <input required type="password" placeholder="Temporary password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
          <option value="preparer">Preparer</option>
          <option value="approver">Approver</option>
          <option value="administrator">Administrator</option>
        </select>
        <button className="btn btn-primary" type="submit" disabled={busy}>
          Add staff
        </button>
      </form>

      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Email</th>
              <th>Role</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {staff.map((s) => (
              <tr key={s.id}>
                <td>{s.full_name}</td>
                <td>{s.email}</td>
                <td>{s.role}</td>
                <td>
                  <span className={`badge ${s.is_active ? 'badge-success' : 'badge-neutral'}`}>
                    {s.is_active ? 'active' : 'deactivated'}
                  </span>
                </td>
                <td>
                  {s.is_active && s.id !== me.id && (
                    <button className="btn btn-danger btn-sm" onClick={() => deactivate(s.id)}>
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
