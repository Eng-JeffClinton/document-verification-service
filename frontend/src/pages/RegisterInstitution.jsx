import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../api/client';

export default function RegisterInstitution() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    institution_name: '',
    official_email: '',
    admin_full_name: '',
    admin_email: '',
    admin_password: '',
  });
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [busy, setBusy] = useState(false);

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await api.post('/auth/register-institution', form, { auth: false });
      setSuccess(true);
    } catch (err) {
      setError(err.detail || 'Registration failed');
    } finally {
      setBusy(false);
    }
  };

  if (success) {
    return (
      <div className="page" style={{ maxWidth: 480 }}>
        <div className="alert alert-success">
          Institution registered! A platform administrator must approve it before you can
          issue documents — you can log in now to check your status.
        </div>
        <Link className="btn btn-primary" to="/login">
          Go to login
        </Link>
      </div>
    );
  }

  return (
    <div className="page" style={{ maxWidth: 480 }}>
      <h1>Register Your Institution</h1>
      <p>This creates your institution (pending platform approval) and your administrator account.</p>
      <form className="card stack" onSubmit={handleSubmit}>
        {error && <div className="alert alert-error">{error}</div>}
        <div className="field">
          <label>Institution name</label>
          <input required value={form.institution_name} onChange={update('institution_name')} />
        </div>
        <div className="field">
          <label>Official institution email</label>
          <input type="email" required value={form.official_email} onChange={update('official_email')} />
        </div>
        <hr style={{ border: 'none', borderTop: '1px solid var(--color-border)' }} />
        <div className="field">
          <label>Your full name (administrator)</label>
          <input required value={form.admin_full_name} onChange={update('admin_full_name')} />
        </div>
        <div className="field">
          <label>Your email</label>
          <input type="email" required value={form.admin_email} onChange={update('admin_email')} />
        </div>
        <div className="field">
          <label>Password</label>
          <input type="password" required minLength={8} value={form.admin_password} onChange={update('admin_password')} />
        </div>
        <button className="btn btn-primary" type="submit" disabled={busy}>
          {busy ? 'Registering…' : 'Register institution'}
        </button>
      </form>
      <p className="muted" style={{ marginTop: '1rem' }}>
        Already registered? <Link to="/login">Log in</Link>.
      </p>
    </div>
  );
}
