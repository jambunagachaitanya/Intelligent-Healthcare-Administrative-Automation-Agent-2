import React, { useEffect, useState, useCallback } from 'react';
import { apiRequest } from '../api/client';
import { Icon } from '../components/Icons';

const DOCTORS = [
  'Dr. Sarah Lin',
  'Dr. Robert Patel',
  'Dr. Maya Brooks',
  'Dr. Liam Foster',
];
const DEPARTMENTS = [
  'General Medicine',
  'Cardiology',
  'Orthopedics',
  'Dermatology',
  'Pediatrics',
];

const STATUS_BADGE = {
  Scheduled: 'bg-sky-50 text-sky-700 border-sky-200',
  Pending: 'bg-amber-50 text-amber-800 border-amber-200',
  Completed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Cancelled: 'bg-rose-50 text-rose-700 border-rose-200',
};

export default function AppointmentsPage() {
  const [appointments, setAppointments] = useState([]);
  const [patients, setPatients] = useState([]);
  const [search, setSearch] = useState('');
  const [dateFilter, setDateFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [editingApt, setEditingApt] = useState(null);

  const todayIso = new Date().toISOString().slice(0, 10);
  const [form, setForm] = useState({
    patient_id: '',
    doctor_name: DOCTORS[0],
    appointment_date: todayIso,
    appointment_time: '10:00',
    department: DEPARTMENTS[0],
    status: 'Scheduled',
    reason: '',
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set('search', search.trim());
      if (dateFilter.trim()) params.set('date_filter', dateFilter.trim());
      if (statusFilter.trim()) params.set('status_filter', statusFilter.trim());
      const [appts, pts] = await Promise.all([
        apiRequest(`/api/appointments?${params.toString()}`),
        apiRequest('/api/patients'),
      ]);
      setAppointments(appts);
      setPatients(pts);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [search, dateFilter, statusFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openCreate = () => {
    setEditingApt(null);
    setError('');
    setForm({
      patient_id: patients[0]?.patient_id || '',
      doctor_name: DOCTORS[0],
      appointment_date: todayIso,
      appointment_time: '10:00',
      department: DEPARTMENTS[0],
      status: 'Scheduled',
      reason: '',
    });
    setShowModal(true);
  };

  const openEdit = (apt) => {
    setEditingApt(apt);
    setError('');
    setForm({
      patient_id: apt.patient_id,
      doctor_name: apt.doctor_name,
      appointment_date: apt.appointment_date,
      appointment_time: apt.appointment_time,
      department: apt.department,
      status: apt.status,
      reason: apt.reason || '',
    });
    setShowModal(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    try {
      if (editingApt) {
        await apiRequest(`/api/appointments/${editingApt.appointment_id}`, {
          method: 'PUT',
          body: JSON.stringify({
            doctor_name: form.doctor_name,
            appointment_date: form.appointment_date,
            appointment_time: form.appointment_time,
            department: form.department,
            status: form.status,
            reason: form.reason,
          }),
        });
      } else {
        await apiRequest('/api/appointments', {
          method: 'POST',
          body: JSON.stringify(form),
        });
      }
      setShowModal(false);
      loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCancel = async (aptId) => {
    if (!window.confirm(`Cancel appointment ${aptId}?`)) return;
    setError('');
    try {
      await apiRequest(`/api/appointments/${aptId}/cancel`, { method: 'POST' });
      loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-5">
      {/* Filters Toolbar */}
      <div className="bg-white rounded-2xl border border-sky-100 p-4 sm:p-5 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 flex-1">
          <div className="relative min-w-[200px] flex-1 max-w-xs">
            <span className="absolute left-3 top-2.5 text-slate-400">
              <Icon name="search" className="w-4 h-4" />
            </span>
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search patient, doctor, APT-ID..."
              className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-sky-500 focus:outline-none"
            />
          </div>

          <input
            type="date"
            value={dateFilter}
            onChange={(e) => setDateFilter(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-200 text-sm"
          />
          <button
            type="button"
            onClick={() => setDateFilter(dateFilter === todayIso ? '' : todayIso)}
            className={`px-3 py-2 rounded-xl text-xs font-semibold border ${
              dateFilter === todayIso
                ? 'bg-sky-600 text-white border-sky-600'
                : 'bg-sky-50 text-sky-700 border-sky-200'
            }`}
          >
            {dateFilter === todayIso ? 'Showing Today' : 'Today Only'}
          </button>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
          >
            <option value="">All Statuses</option>
            <option value="Scheduled">Scheduled</option>
            <option value="Pending">Pending</option>
            <option value="Completed">Completed</option>
            <option value="Cancelled">Cancelled</option>
          </select>
        </div>

        <button
          onClick={openCreate}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold shadow-sm"
        >
          <Icon name="plus" className="w-4 h-4" /> Schedule Appointment
        </button>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">{error}</div>
      )}

      {/* Appointments Table */}
      <div className="bg-white rounded-2xl border border-sky-100 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-sky-50/70 border-b border-sky-100 text-left text-xs uppercase text-slate-600">
              <tr>
                <th className="py-3 px-4">Appointment ID</th>
                <th className="py-3 px-4">Patient</th>
                <th className="py-3 px-4">Doctor</th>
                <th className="py-3 px-4">Department</th>
                <th className="py-3 px-4">Date & Time</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-500">Loading appointments...</td>
                </tr>
              ) : appointments.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-500">No appointments match your filter.</td>
                </tr>
              ) : (
                appointments.map((a) => (
                  <tr key={a.appointment_id} className="hover:bg-sky-50/40">
                    <td className="py-3 px-4 font-mono font-semibold text-sky-700">{a.appointment_id}</td>
                    <td className="py-3 px-4">
                      <div className="font-medium text-slate-900">{a.patient_name}</div>
                      <div className="text-xs font-mono text-slate-400">{a.patient_id}</div>
                    </td>
                    <td className="py-3 px-4 text-slate-800">{a.doctor_name}</td>
                    <td className="py-3 px-4 text-slate-600">{a.department}</td>
                    <td className="py-3 px-4 text-slate-700">
                      <span className="font-medium">{a.appointment_date}</span> · {a.appointment_time}
                    </td>
                    <td className="py-3 px-4">
                      <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${STATUS_BADGE[a.status] || 'bg-slate-100'}`}>
                        {a.status}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right space-x-2 whitespace-nowrap">
                      <button
                        onClick={() => openEdit(a)}
                        className="px-2.5 py-1 rounded-lg bg-sky-50 text-sky-700 hover:bg-sky-100 text-xs font-semibold"
                      >
                        Reschedule / Edit
                      </button>
                      {a.status !== 'Cancelled' && (
                        <button
                          onClick={() => handleCancel(a.appointment_id)}
                          className="px-2.5 py-1 rounded-lg bg-rose-50 text-rose-700 hover:bg-rose-100 text-xs font-semibold"
                        >
                          Cancel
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

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl border border-sky-100">
            <h3 className="text-lg font-bold text-slate-900 mb-1">
              {editingApt ? `Reschedule / Update ${editingApt.appointment_id}` : 'Schedule New Appointment'}
            </h3>
            <p className="text-xs text-slate-500 mb-4">
              Doctor time-slot conflicts are automatically prevented.
            </p>
            {error && (
              <div className="mb-3 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs">
                {error}
              </div>
            )}
            <form onSubmit={handleSave} className="space-y-3.5">
              {!editingApt && (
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

              <div className="grid sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Doctor</label>
                  <select
                    value={form.doctor_name}
                    onChange={(e) => setForm({ ...form, doctor_name: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
                  >
                    {DOCTORS.map((d) => (
                      <option key={d} value={d}>{d}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Department</label>
                  <select
                    value={form.department}
                    onChange={(e) => setForm({ ...form, department: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
                  >
                    {DEPARTMENTS.map((dept) => (
                      <option key={dept} value={dept}>{dept}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Date</label>
                  <input
                    type="date"
                    required
                    value={form.appointment_date}
                    onChange={(e) => setForm({ ...form, appointment_date: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Time</label>
                  <input
                    type="time"
                    required
                    value={form.appointment_time}
                    onChange={(e) => setForm({ ...form, appointment_time: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Status</label>
                  <select
                    value={form.status}
                    onChange={(e) => setForm({ ...form, status: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
                  >
                    <option value="Scheduled">Scheduled</option>
                    <option value="Pending">Pending</option>
                    <option value="Completed">Completed</option>
                    <option value="Cancelled">Cancelled</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Administrative Reason / Notes</label>
                <input
                  value={form.reason}
                  onChange={(e) => setForm({ ...form, reason: e.target.value })}
                  placeholder="e.g., Follow-up visit, intake review"
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-sm font-medium text-slate-600"
                >
                  Close
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold"
                >
                  {editingApt ? 'Save Update' : 'Confirm Schedule'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
