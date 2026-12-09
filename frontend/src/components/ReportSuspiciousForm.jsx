import { useState } from 'react';
import { api } from '../api/client';

export default function ReportSuspiciousForm({ documentId, shortCode }) {
  const [open, setOpen] = useState(false);
  const [message, setMessage] = useState('');
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);

  if (sent) {
    return <p className="muted">Thank you. Your report was received.</p>;
  }

  if (!open) {
    return (
      <button className="btn btn-secondary btn-sm" onClick={() => setOpen(true)}>
        Report this document as suspicious
      </button>
    );
  }

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.post('/verify/report-suspicious', { document_id: documentId, short_code: shortCode, message }, { auth: false });
      setSent(true);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="stack" onSubmit={submit}>
      <div className="field">
        <label>What looks wrong about this document?</label>
        <textarea required rows={3} value={message} onChange={(e) => setMessage(e.target.value)} />
      </div>
      <div className="row">
        <button className="btn btn-danger btn-sm" type="submit" disabled={busy}>
          Submit report
        </button>
        <button className="btn btn-secondary btn-sm" type="button" onClick={() => setOpen(false)}>
          Cancel
        </button>
      </div>
    </form>
  );
}
