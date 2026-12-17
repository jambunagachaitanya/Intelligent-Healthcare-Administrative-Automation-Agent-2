import React, { useEffect, useState, useCallback } from 'react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { Icon } from '../components/Icons';

const STATUS_STYLE = {
  'Pending Documents': 'bg-amber-50 text-amber-800 border-amber-200',
  Submitted: 'bg-sky-50 text-sky-700 border-sky-200',
  'Under Review': 'bg-indigo-50 text-indigo-700 border-indigo-200',
  Verified: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Rejected: 'bg-rose-50 text-rose-700 border-rose-200',
};

const PLAN_TYPES = ['Standard PPO', 'Gold PPO', 'Silver HMO', 'Bronze EPO', 'Medicare Advantage'];

export default function InsurancePage() {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';

  const [records, setRecords] = useState([]);
  const [patients, setPatients] = useState([]);
  const [search, setSearch] = useState('');
  const [filterMode, setFilterMode] = useState('all'); // 'all' | 'pending' | 'Verified' | 'Rejected'
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [editingRec, setEditingRec] = useState(null);

  const [form, setForm] = useState({
    patient_id: '',
    provider_name: '',
    policy_number: '',
    group_number: '',
    plan_type: 'Standard PPO',
    submission_status: 'Pending Documents',
    reviewer_notes: '',
  });

  const loadInsurance = useCallback(async () => {
    setError('');
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set('search', search.trim());
      if (filterMode === 'pending') {
        params.set('pending_only', 'true');
      } else if (filterMode !== 'all') {
        params.set('status_filter', filterMode);
      }
      const [list, pts] = await Promise.all([
        apiRequest(`/api/insurance?${params.toString()}`),
        apiRequest('/api/patients'),
      ]);
      setRecords(list);
      setPatients(pts);
    } catch (err) {
      setError(err.message);
    }
  }, [search, filterMode]);

  useEffect(() => {
    loadInsurance();
  }, [loadInsurance]);

  const openCreate = () => {
    setEditingRec(null);
    setError('');
    setForm({
      patient_id: patients[0]?.patient_id || '',
      provider_name: '',
      policy_number: '',
      group_number: '',
      plan_type: 'Standard PPO',
      submission_status: 'Pending Documents',
      reviewer_notes: '',
    });
    setShowModal(true);
  };

  const openEdit = (rec) => {
    setEditingRec(rec);
    setError('');
    setForm({
      patient_id: rec.patient_id,
      provider_name: rec.provider_name,
      policy_number: rec.policy_number,
      group_number: rec.group_number || '',
      plan_type: rec.plan_type || 'Standard PPO',
      submission_status: rec.submission_status,
      reviewer_notes: rec.reviewer_notes || '',
    });
    setShowModal(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    try {
      if (editingRec) {
        await apiRequest(`/api/insurance/${editingRec.insurance_id}`, {
          method: 'PUT',
          body: JSON.stringify({
            provider_name: form.provider_name,
            policy_number: form.policy_number,
            group_number: form.group_number,
            plan_type: form.plan_type,
            submission_status: form.submission_status,
            reviewer_notes: form.reviewer_notes,
          }),
        });
      } else {
        await apiRequest('/api/insurance', {
          method: 'POST',
          body: JSON.stringify(form),
        });
      }
      setShowModal(false);
      loadInsurance();
    } catch (err) {
      setError(err.message);
    }
  };

  const pendingCount = records.filter((r) =>
    ['Pending Documents', 'Submitted', 'Under Review'].includes(r.submission_status)
  ).length;

  return (
    <div className="space-y-5">
      {/* Compliance Notice */}
      <div className="bg-sky-50 border border-sky-200 rounded-2xl p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-white text-sky-700 border border-sky-100">
            <Icon name="insurance" className="w-5 h-5" />
          </div>
          <div>
            <p className="text-sm font-semibold text-sky-950">
              Manual Insurance Verification Policy ({pendingCount} pending in current view)
            </p>
            <p className="text-xs text-sky-800">
              Claims and coverage policies are never auto-approved. Only an authorized Administrator can mark a record Verified or Rejected.
            </p>
          </div>
        </div>
        <button
          onClick={openCreate}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold shadow-sm"
        >
          <Icon name="plus" className="w-4 h-4" /> Add Insurance Record
        </button>
      </div>

      {/* Search & Filters */}
      <div className="bg-white rounded-2xl border border-sky-100 p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div className="relative flex-1 min-w-[220px] max-w-md">
          <span className="absolute left-3 top-2.5 text-slate-400">
            <Icon name="search" className="w-4 h-4" />
          </span>
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by INS ID, Patient, Provider, or Policy #..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-sky-500 focus:outline-none"
          />
        </div>
        <div className="flex flex-wrap gap-2">
          {[
            { id: 'all', label: 'All Records' },
            { id: 'pending', label: 'Pending Verification' },
            { id: 'Verified', label: 'Verified' },
            { id: 'Rejected', label: 'Rejected' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setFilterMode(tab.id)}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border ${
                filterMode === tab.id
                  ? 'bg-sky-600 text-white border-sky-600'
                  : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-sky-50'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {error && <div className="p-3 rounded-xl bg-rose-50 text-rose-700 text-sm">{error}</div>}

      {/* Table */}
      <div className="bg-white rounded-2xl border border-sky-100 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-sky-50/70 border-b border-sky-100 text-left text-xs uppercase text-slate-600">
              <tr>
                <th className="py-3 px-4">Insurance ID</th>
                <th className="py-3 px-4">Patient</th>
                <th className="py-3 px-4">Provider & Plan</th>
                <th className="py-3 px-4">Policy / Group #</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Verification Notes</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {records.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    No matching insurance records found.
                  </td>
                </tr>
              ) : (
                records.map((rec) => (
                  <tr key={rec.insurance_id} className="hover:bg-sky-50/40">
                    <td className="py-3 px-4 font-mono font-semibold text-sky-700">{rec.insurance_id}</td>
                    <td className="py-3 px-4">
                      <div className="font-medium text-slate-900">{rec.patient_name}</div>
                      <div className="text-xs font-mono text-slate-400">{rec.patient_id}</div>
                    </td>
                    <td className="py-3 px-4">
                      <div className="font-medium text-slate-800">{rec.provider_name}</div>
                      <div className="text-xs text-slate-500">{rec.plan_type}</div>
                    </td>
                    <td className="py-3 px-4">
                      <div className="font-mono text-xs text-slate-800">{rec.policy_number}</div>
                      {rec.group_number && (
                        <div className="font-mono text-xs text-slate-400">Grp: {rec.group_number}</div>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${
                          STATUS_STYLE[rec.submission_status] || 'bg-slate-100 text-slate-700'
                        }`}
                      >
                        {rec.submission_status}
                      </span>
                    </td>
                    <td className="py-3 px-4 max-w-xs">
                      <p className="text-xs text-slate-600 truncate">{rec.reviewer_notes || '—'}</p>
                      {rec.reviewed_by && (
                        <p className="text-[11px] text-slate-400 mt-0.5">Reviewed by {rec.reviewed_by}</p>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <button
                        onClick={() => openEdit(rec)}
                        className="px-3 py-1 rounded-lg bg-sky-50 text-sky-700 hover:bg-sky-100 text-xs font-semibold"
                      >
                        Update / Review
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl border border-sky-100">
            <h3 className="text-lg font-bold text-slate-900 mb-4">
              {editingRec ? `Update Insurance ${editingRec.insurance_id}` : 'Collect Insurance Information'}
            </h3>
            <form onSubmit={handleSave} className="space-y-3.5">
              {!editingRec && (
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Patient</label>
                  <select
                    required
                    value={form.patient_id}
                    onChange={(e) => setForm({ ...form, patient_id: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
                  >
                    {patients.map((p) => (
                      <option key={p.patient_id} value={p.patient_id}>
                        {p.patient_id} — {p.full_name}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Insurance Provider</label>
                  <input
                    required
                    value={form.provider_name}
                    onChange={(e) => setForm({ ...form, provider_name: e.target.value })}
                    placeholder="e.g., BlueHorizon Health"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Plan Type</label>
                  <select
                    value={form.plan_type}
                    onChange={(e) => setForm({ ...form, plan_type: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
                  >
                    {PLAN_TYPES.map((pt) => (
                      <option key={pt} value={pt}>
                        {pt}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Policy Number</label>
                  <input
                    required
                    value={form.policy_number}
                    onChange={(e) => setForm({ ...form, policy_number: e.target.value })}
                    placeholder="e.g., BH-884120"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm font-mono"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Group Number</label>
                  <input
                    value={form.group_number}
                    onChange={(e) => setForm({ ...form, group_number: e.target.value })}
                    placeholder="Optional (e.g., GRP-401)"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm font-mono"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  Document Submission Status
                </label>
                <select
                  value={form.submission_status}
                  onChange={(e) => setForm({ ...form, submission_status: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
                >
                  <option value="Pending Documents">Pending Documents</option>
                  <option value="Submitted">Submitted</option>
                  <option value="Under Review">Under Review</option>
                  {editingRec && isAdmin && <option value="Verified">Verified (Admin Manual Approval)</option>}
                  {editingRec && isAdmin && <option value="Rejected">Rejected (Admin Review)</option>}
                </select>
                {!isAdmin && editingRec && (
                  <p className="text-[11px] text-slate-500 mt-1">
                    Note: Verified and Rejected statuses require an Administrator account.
                  </p>
                )}
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Reviewer / Intake Notes</label>
                <textarea
                  rows={2}
                  value={form.reviewer_notes}
                  onChange={(e) => setForm({ ...form, reviewer_notes: e.target.value })}
                  placeholder="Missing policy card, verification checklist notes..."
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-sm font-medium text-slate-600"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold"
                >
                  {editingRec ? 'Save Changes' : 'Save Record'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
