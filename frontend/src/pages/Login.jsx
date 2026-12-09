import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { ApiError } from '../api/client';

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [totpCode, setTotpCode] = useState('');
  const [needsTotp, setNeedsTotp] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      const staff = await login(email, password, totpCode);
      navigate(staff.role === 'platform_admin' ? '/admin/institutions' : '/app');
    } catch (err) {
      if (err instanceof ApiError && err.detail === 'TOTP code required') {
        setNeedsTotp(true);
        setError('Enter your 6-digit authenticator code.');
      } else {
        setError(err.detail || 'Login failed');
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page" style={{ maxWidth: 420 }}>
      <h1>Staff Login</h1>
      <p>Institution staff and platform administrators sign in here.</p>
      <form className="card stack" onSubmit={handleSubmit}>
        {error && <div className="alert alert-error">{error}</div>}
        <div className="field">
          <label>Email</label>
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div className="field">
          <label>Password</label>
          <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        {needsTotp && (
          <div className="field">
            <label>Authenticator code</label>
            <input
              inputMode="numeric"
              maxLength={6}
              autoFocus
              value={totpCode}
              onChange={(e) => setTotpCode(e.target.value)}
            />
          </div>
        )}
        <button className="btn btn-primary" type="submit" disabled={busy}>
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
      <p className="muted" style={{ marginTop: '1rem' }}>
        New institution? <Link to="/register-institution">Register here</Link>.
      </p>
    </div>
  );
}
