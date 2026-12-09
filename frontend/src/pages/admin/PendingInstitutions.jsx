import { useEffect, useState } from 'react';
import { api } from '../../api/client';

const STATUS_BADGE = {
  pending: 'badge-warning',
  approved: 'badge-success',
  rejected: 'badge-danger',
  suspended: 'badge-danger',
};

export default function PendingInstitutions() {
  const [institutions, setInstitutions] = useState([]);
  const [filter, setFilter] = useState('');

  const load = () => api.get(`/institutions${filter ? `?status_filter=${filter}` : ''}`).then(setInstitutions);

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filter]);

  const act = async (id, action) => {
    await api.post(`/institutions/${id}/${action}`);
    load();
  };

  return (
    <div className="page">
      <h1>Institutions</h1>
      <div className="row" style={{ marginBottom: '1rem' }}>
        {['', 'pending', 'approved', 'rejected', 'suspended'].map((s) => (
          <button key={s} className={filter === s ? 'btn btn-primary btn-sm' : 'btn btn-secondary btn-sm'} onClick={() => setFilter(s)}>
            {s || 'all'}
          </button>
        ))}
      </div>
      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Official email</th>
              <th>Status</th>
              <th>Credits</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {institutions.map((inst) => (
              <tr key={inst.id}>
                <td>{inst.name}</td>
                <td className="muted">{inst.official_email}</td>
                <td>
                  <span className={`badge ${STATUS_BADGE[inst.status]}`}>{inst.status}</span>
                </td>
                <td>{inst.issuance_credits}</td>
                <td className="row">
                  {inst.status === 'pending' && (
                    <>
                      <button className="btn btn-primary btn-sm" onClick={() => act(inst.id, 'approve')}>
                        Approve
                      </button>
                      <button className="btn btn-danger btn-sm" onClick={() => act(inst.id, 'reject')}>
                        Reject
                      </button>
                    </>
                  )}
                  {inst.status === 'approved' && (
                    <button className="btn btn-danger btn-sm" onClick={() => act(inst.id, 'suspend')}>
                      Suspend
                    </button>
                  )}
                  {inst.status === 'suspended' && (
                    <button className="btn btn-primary btn-sm" onClick={() => act(inst.id, 'approve')}>
                      Reinstate
                    </button>
                  )}
                </td>
              </tr>
            ))}
            {institutions.length === 0 && (
              <tr>
                <td colSpan={5} className="muted">
                  No institutions found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
