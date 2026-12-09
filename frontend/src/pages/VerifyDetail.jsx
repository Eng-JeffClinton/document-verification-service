import { useEffect, useState } from 'react';
import { useParams, useSearchParams, Link } from 'react-router-dom';
import { api } from '../api/client';
import VerificationResultCard from '../components/VerificationResultCard';
import ReportSuspiciousForm from '../components/ReportSuspiciousForm';

export default function VerifyDetail() {
  const { documentId } = useParams();
  const [searchParams] = useSearchParams();
  const code = searchParams.get('code');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const query = code ? `?code=${encodeURIComponent(code)}` : '';
    api
      .get(`/verify/${documentId}${query}`, { auth: false })
      .then(setResult)
      .finally(() => setLoading(false));
  }, [documentId, code]);

  return (
    <div className="page" style={{ maxWidth: 640 }}>
      <h1>Verification Result</h1>
      {loading && <p>Checking…</p>}
      {!loading && (
        <div className="stack">
          <VerificationResultCard result={result} />
          {result?.result !== 'not_found' && result && (
            <ReportSuspiciousForm documentId={documentId} shortCode={result.short_code} />
          )}
        </div>
      )}
      <p style={{ marginTop: '1.5rem' }}>
        <Link to="/verify">&larr; Check another document</Link>
      </p>
    </div>
  );
}
