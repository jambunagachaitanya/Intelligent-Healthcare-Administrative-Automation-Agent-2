import React, { useEffect, useState, useCallback } from 'react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { Icon } from '../components/Icons';

const EMPTY_FORM = {
  full_name: '',
  age: '',
  contact_number: '',
  email: '',
  address: '',
  notes: '',
};

export default function PatientsPage() {
  const { user } = useAuth();
  const [patients, setPatients] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [historyData, setHistoryData] = useState(null);

  const loadPatients = useCallback(async (q = '') => {
    setLoading(true);
    setError('');
    try {
      const res = await apiRequest(`/api/patients?search=${encodeURIComponent(q)}`);
      setPatients(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadPatients('');
  }, [loadPatients]);

  const handleSearch = (e) => {
    e.preventDefault();
    loadPatients(search);
  };

  const openCreate = () => {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setShowModal(true);
  };

  const openEdit = (p) => {
    setEditingId(p.patient_id);
    setForm({
      full_name: p.full_name,
      age: String(p.age),
      contact_number: p.contact_number,
      email: p.email,
      address: p.address,
      notes: p.notes || '',
    });
    setShowModal(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const payload = { ...form, age: Number(form.age) };
      if (editingId) {
        await apiRequest(`/api/patients/${editingId}`, {
          method: 'PUT',
          body: JSON.stringify(payload),
        });
      } else {
        await apiRequest('/api/patients', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
      }
      setShowModal(false);
      loadPatients(search);
    } catch (err) {
      setError(err.message);
    }
  };

  const openHistory = async (patientId) => {
    try {
      const res = await apiRequest(`/api/patients/${patientId}/history`);
      setHistoryData(res);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async (patientId) => {
    if (!window.confirm(`Delete fictional patient record ${patientId}?`)) return;
    try {
      await apiRequest(`/api/patients/${patientId}`, { method: 'DELETE' });
      loadPatients(search);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-2xl border border-sky-100 p-4 sm:p-5 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <form onSubmit={handleSearch} className="flex flex-1 min-w-[240px] max-w-md gap-2">
          <div className="relative flex-1">
            <span className="absolute left-3 top-2.5 text-slate-400">
              <Icon name="search" className="w-4 h-4" />
            </span>
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by Patient ID (PAT-1001) or name..."
              className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-sky-500 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-sky-50 text-sky-700 border border-sky-200 text-sm font-semibold hover:bg-sky-100"
          >
            Search
          </button>
        </form>

        <button
          onClick={openCreate}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold shadow-sm"
        >
          <Icon name="plus" className="w-4 h-4" /> Register New Patient
        </button>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">{error}</div>
      )}

      <div className="bg-white rounded-2xl border border-sky-100 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-sky-50/70 border-b border-sky-100 text-left text-xs uppercase text-slate-600">
              <tr>
                <th className="py-3 px-4">Patient ID</th>
                <th className="py-3 px-4">Full Name</th>
                <th className="py-3 px-4">Age</th>
                <th className="py-3 px-4">Contact</th>
                <th className="py-3 px-4">Email</th>
                <th className="py-3 px-4">Registered</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-500">Loading patients...</td>
                </tr>
              ) : patients.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-500">No patients found.</td>
                </tr>
              ) : (
                patients.map((p) => (
                  <tr key={p.patient_id} className="hover:bg-sky-50/40">
                    <td className="py-3 px-4 font-mono font-semibold text-sky-700">{p.patient_id}</td>
                    <td className="py-3 px-4 font-medium text-slate-900">
                      {p.full_name}
                      <div className="text-xs text-slate-400 truncate max-w-[200px]">{p.address}</div>
                    </td>
                    <td className="py-3 px-4 text-slate-700">{p.age}</td>
                    <td className="py-3 px-4 text-slate-700">{p.contact_number}</td>
                    <td className="py-3 px-4 text-slate-600">{p.email}</td>
                    <td className="py-3 px-4 text-slate-600">{p.registration_date}</td>
                    <td className="py-3 px-4 text-right space-x-2 whitespace-nowrap">
                      <button
                        onClick={() => openHistory(p.patient_id)}
                        className="px-2.5 py-1 rounded-lg bg-sky-50 text-sky-700 hover:bg-sky-100 text-xs font-semibold"
                      >
                        History
                      </button>
                      <button
                        onClick={() => openEdit(p)}
                        className="px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700 hover:bg-slate-200 text-xs font-semibold"
                      >
                        Edit
                      </button>
                      {user?.role === 'admin' && (
                        <button
                          onClick={() => handleDelete(p.patient_id)}
                          className="px-2.5 py-1 rounded-lg bg-rose-50 text-rose-700 hover:bg-rose-100 text-xs font-semibold"
                        >
                          Delete
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Create / Edit Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl border border-sky-100">
            <h3 className="text-lg font-bold text-slate-900 mb-4">
              {editingId ? `Update Patient (${editingId})` : 'Register New Patient'}
            </h3>
            <form onSubmit={handleSave} className="space-y-3.5">
              <div className="grid sm:grid-cols-3 gap-3">
                <div className="sm:col-span-2">
                  <label className="block text-xs font-medium text-slate-700 mb-1">Full Name</label>
                  <input
                    required
                    value={form.full_name}
                    onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Age</label>
                  <input
                    type="number"
                    min="0"
                    max="130"
                    required
                    value={form.age}
                    onChange={(e) => setForm({ ...form, age: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
              </div>
              <div className="grid sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Contact Number</label>
                  <input
                    required
                    value={form.contact_number}
                    onChange={(e) => setForm({ ...form, contact_number: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Email</label>
                  <input
                    type="email"
                    required
                    value={form.email}
                    onChange={(e) => setForm({ ...form, email: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Address</label>
                <input
                  required
                  value={form.address}
                  onChange={(e) => setForm({ ...form, address: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Administrative Notes</label>
                <textarea
                  rows={2}
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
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
                  {editingId ? 'Save Changes' : 'Register Patient'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Patient History Modal */}
      {historyData && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full max-h-[85vh] overflow-y-auto p-6 shadow-xl border border-sky-100 space-y-5">
            <div className="flex items-start justify-between border-b border-slate-100 pb-3">
              <div>
                <h3 className="text-lg font-bold text-slate-900">
                  {historyData.patient.full_name}{' '}
                  <span className="font-mono text-sky-600 text-sm">({historyData.patient.patient_id})</span>
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  Registered {historyData.patient.registration_date} · {historyData.patient.contact_number} ·{' '}
                  {historyData.patient.email}
                </p>
              </div>
              <button
                onClick={() => setHistoryData(null)}
                className="px-3 py-1 rounded-lg bg-slate-100 text-slate-600 text-xs font-semibold"
              >
                Close
              </button>
            </div>

            <div>
              <h4 className="font-semibold text-sm text-slate-800 mb-2">
                Appointments ({historyData.appointments.length})
              </h4>
              {historyData.appointments.length === 0 ? (
                <p className="text-xs text-slate-400">No appointments recorded.</p>
              ) : (
                <div className="space-y-2">
                  {historyData.appointments.map((a) => (
                    <div key={a.appointment_id} className="p-2.5 rounded-xl bg-sky-50/60 border border-sky-100 text-xs flex justify-between">
                      <span>
                        <strong className="font-mono">{a.appointment_id}</strong> · {a.appointment_date} {a.appointment_time} · {a.doctor_name} ({a.department})
                      </span>
                      <span className="font-semibold text-sky-700">{a.status}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div>
              <h4 className="font-semibold text-sm text-slate-800 mb-2">Billing ({historyData.bills.length})</h4>
              {historyData.bills.length === 0 ? (
                <p className="text-xs text-slate-400">No bills recorded.</p>
              ) : (
                <div className="space-y-2">
                  {historyData.bills.map((b) => (
                    <div key={b.bill_id} className="p-2.5 rounded-xl bg-slate-50 border border-slate-100 text-xs flex justify-between">
                      <span>
                        <strong className="font-mono">{b.bill_id}</strong> · {b.description}
                      </span>
                      <span className="font-semibold">
                        ${b.paid_amount.toFixed(2)} / ${b.amount.toFixed(2)} ({b.status})
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div>
              <h4 className="font-semibold text-sm text-slate-800 mb-2">Insurance ({historyData.insurance.length})</h4>
              {historyData.insurance.length === 0 ? (
                <p className="text-xs text-slate-400">No insurance records.</p>
              ) : (
                <div className="space-y-2">
                  {historyData.insurance.map((ins) => (
                    <div key={ins.insurance_id} className="p-2.5 rounded-xl bg-slate-50 border border-slate-100 text-xs flex justify-between">
                      <span>
                        <strong className="font-mono">{ins.insurance_id}</strong> · {ins.provider_name} (Policy {ins.policy_number})
                      </span>
                      <span className="font-semibold text-indigo-700">{ins.submission_status}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
