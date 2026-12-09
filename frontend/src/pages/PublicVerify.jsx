import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Html5QrcodeScanner } from 'html5-qrcode';
import { api } from '../api/client';
import { sha256OfFile } from '../lib/hashFile';
import VerificationResultCard from '../components/VerificationResultCard';
import ReportSuspiciousForm from '../components/ReportSuspiciousForm';

const TABS = [
  { id: 'scan', label: 'Scan QR Code' },
  { id: 'code', label: 'Enter Short Code' },
  { id: 'file', label: 'Check a File' },
];

function ScanTab() {
  const navigate = useNavigate();
  const scannerRef = useRef(null);
  const [error, setError] = useState('');

  useEffect(() => {
    const scanner = new Html5QrcodeScanner('qr-reader', { fps: 10, qrbox: 240 }, false);
    scannerRef.current = scanner;

    scanner.render(
      (decodedText) => {
        try {
          const url = new URL(decodedText);
          navigate(url.pathname + url.search);
        } catch {
          setError('That QR code does not look like a Document Verification Service code.');
        }
      },
      () => {} // ignore per-frame decode failures
    );

    return () => {
      scanner.clear().catch(() => {});
    };
  }, [navigate]);

  return (
    <div className="stack">
      {error && <div className="alert alert-error">{error}</div>}
      <div id="qr-reader" style={{ maxWidth: 420 }} />
      <p className="muted">Allow camera access and point it at the QR code on the document.</p>
    </div>
  );
}

function CodeTab({ onResult }) {
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const result = await api.get(`/verify/by-code/${encodeURIComponent(code.trim())}`, { auth: false });
      onResult(result);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="stack" onSubmit={submit} style={{ maxWidth: 360 }}>
      <div className="field">
        <label>Short code (printed on the document)</label>
        <input
          required
          value={code}
          onChange={(e) => setCode(e.target.value)}
          placeholder="e.g. F73NVX8V"
          style={{ textTransform: 'uppercase' }}
        />
      </div>
      <button className="btn btn-primary" type="submit" disabled={busy}>
        {busy ? 'Checking…' : 'Check document'}
      </button>
    </form>
  );
}

function FileTab({ onResult }) {
  const [busy, setBusy] = useState(false);
  const [fileName, setFileName] = useState('');

  const handleFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setFileName(file.name);
    setBusy(true);
    try {
      const hash = await sha256OfFile(file);
      const result = await api.post('/verify/by-hash', { sha256_hash: hash }, { auth: false });
      onResult(result);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="stack" style={{ maxWidth: 420 }}>
      <div className="field">
        <label>Select the PDF you received</label>
        <input type="file" accept="application/pdf" onChange={handleFile} />
      </div>
      <p className="muted">
        The file is hashed in your browser and never uploaded — only its fingerprint (SHA-256) is sent.
      </p>
      {busy && <p>Hashing {fileName}…</p>}
    </div>
  );
}

export default function PublicVerify() {
  const [tab, setTab] = useState('scan');
  const [result, setResult] = useState(null);

  return (
    <div className="page" style={{ maxWidth: 640 }}>
      <h1>Verify a Document</h1>
      <p>Check whether a certificate, transcript, or attestation is genuine, tampered, or revoked — no account needed.</p>

      <div className="row" style={{ marginBottom: '1.25rem' }}>
        {TABS.map((t) => (
          <button
            key={t.id}
            className={t.id === tab ? 'btn btn-primary btn-sm' : 'btn btn-secondary btn-sm'}
            onClick={() => {
              setTab(t.id);
              setResult(null);
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="card" style={{ marginBottom: '1.25rem' }}>
        {tab === 'scan' && <ScanTab />}
        {tab === 'code' && <CodeTab onResult={setResult} />}
        {tab === 'file' && <FileTab onResult={setResult} />}
      </div>

      {result && (
        <div className="stack">
          <VerificationResultCard result={result} />
          {result.result !== 'not_found' && (
            <ReportSuspiciousForm documentId={result.document_id} shortCode={result.short_code} />
          )}
        </div>
      )}
    </div>
  );
}
