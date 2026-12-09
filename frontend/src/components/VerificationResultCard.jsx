const STATUS_META = {
  valid: { label: 'Valid', badgeClass: 'badge-success' },
  revoked: { label: 'Revoked', badgeClass: 'badge-danger' },
  superseded: { label: 'Superseded', badgeClass: 'badge-warning' },
  not_found: { label: 'Not Found', badgeClass: 'badge-neutral' },
};

function formatDate(value) {
  if (!value) return 'Not available';
  return new Date(value).toLocaleString();
}

export default function VerificationResultCard({ result }) {
  if (!result) return null;
  const meta = STATUS_META[result.result] || STATUS_META.not_found;

  if (result.result === 'not_found') {
    return (
      <div className="card">
        <div className="row-between">
          <h2 style={{ margin: 0 }}>No matching document</h2>
          <span className={`badge ${meta.badgeClass}`}>{meta.label}</span>
        </div>
        <p>
          We couldn't find a document matching what you provided. Double-check the code, or the
          QR / file you're checking may not be genuine.
        </p>
      </div>
    );
  }

  return (
    <div className="card stack">
      <div className="row-between">
        <h2 style={{ margin: 0 }}>{result.institution_name}</h2>
        <span className={`badge ${meta.badgeClass}`}>{meta.label}</span>
      </div>

      {result.result === 'revoked' && (
        <div className="alert alert-error">This document has been revoked. Reason: {result.revoke_reason || 'Not provided'}</div>
      )}
      {result.result === 'superseded' && (
        <div className="alert alert-info">
          This document has been superseded by a corrected version
          {result.superseded_by_id && (
            <>
              {' '}
              (<a href={`/verify/${result.superseded_by_id}`}>view it</a>)
            </>
          )}
          .
        </div>
      )}

      <table>
        <tbody>
          <tr>
            <th>Document type</th>
            <td>{result.document_type}</td>
          </tr>
          {Object.entries(result.holder_data || {}).map(([key, value]) => (
            <tr key={key}>
              <th>{key.replaceAll('_', ' ')}</th>
              <td>{String(value)}</td>
            </tr>
          ))}
          <tr>
            <th>Issued</th>
            <td>{formatDate(result.issued_at)}</td>
          </tr>
          <tr>
            <th>Short code</th>
            <td>
              <code>{result.short_code}</code>
            </td>
          </tr>
          <tr>
            <th>SHA-256</th>
            <td style={{ wordBreak: 'break-all' }}>
              <code>{result.sha256_hash}</code>
            </td>
          </tr>
        </tbody>
      </table>

      <div className="row">
        <span
          className={`badge ${result.signature_intact ? 'badge-success' : 'badge-neutral'}`}
          title="Cryptographic signature re-verified against the stored file"
        >
          {result.signature_intact ? 'Digital signature valid' : 'Signature could not be verified'}
        </span>
        {result.blockchain_proof?.available ? (
          <span className="badge badge-success" title={`Anchored at block timestamp ${result.blockchain_proof.anchored_at}`}>
            Blockchain anchored{result.blockchain_proof.revoked ? ' (revocation also anchored)' : ''}
          </span>
        ) : (
          <span className="badge badge-neutral" title={result.blockchain_proof?.error || 'Blockchain unreachable'}>
            Blockchain proof unavailable
          </span>
        )}
      </div>
    </div>
  );
}
