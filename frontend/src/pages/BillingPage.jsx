import React, { useEffect, useState, useCallback } from 'react';
import { apiRequest } from '../api/client';
import { Icon } from '../components/Icons';

const STATUS_STYLE = {
  Paid: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Partial: 'bg-amber-50 text-amber-800 border-amber-200',
  Unpaid: 'bg-rose-50 text-rose-700 border-rose-200',
};

export default function BillingPage() {
  const [bills, setBills] = useState([]);
  const [summary, setSummary] = useState(null);
  const [patients, setPatients] = useState([]);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [editingBill, setEditingBill] = useState(null);
  const [paymentAmount, setPaymentAmount] = useState('');

  const nextWeek = new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10);
  const [form, setForm] = useState({
    patient_id: '',
    description: '',
    amount: '',
    paid_amount: '0',
    due_date: nextWeek,
  });

  const loadBilling = useCallback(async () => {
    setError('');
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set('search', search.trim());
      if (statusFilter.trim()) params.set('status_filter', statusFilter.trim());
      const [list, sum, pts] = await Promise.all([
        apiRequest(`/api/billing?${params.toString()}`),
        apiRequest('/api/billing/summary'),
        apiRequest('/api/patients'),
      ]);
      setBills(list);
      setSummary(sum);
      setPatients(pts);
    } catch (err) {
      setError(err.message);
    }
  }, [search, statusFilter]);

  useEffect(() => {
    loadBilling();
  }, [loadBilling]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await apiRequest('/api/billing', {
        method: 'POST',
        body: JSON.stringify({
          patient_id: form.patient_id,
          description: form.description,
          amount: Number(form.amount),
          paid_amount: Number(form.paid_amount || 0),
          due_date: form.due_date,
        }),
      });
      setShowModal(false);
      loadBilling();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleMarkPaid = async (billId) => {
    try {
      await apiRequest(`/api/billing/${billId}/mark-paid`, { method: 'POST' });
      loadBilling();
    } catch (err) {
      setError(err.message);
    }
  };

  const openPaymentModal = (bill) => {
    setEditingBill(bill);
    setPaymentAmount(String(bill.paid_amount));
    setError('');
  };

  const handleUpdatePayment = async (e) => {
    e.preventDefault();
    if (!editingBill) return;
    setError('');
    try {
      await apiRequest(`/api/billing/${editingBill.bill_id}`, {
        method: 'PUT',
        body: JSON.stringify({ paid_amount: Number(paymentAmount) }),
      });
      setEditingBill(null);
      loadBilling();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-5">
      {/* Summary Cards */}
      {summary && (
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
          <div className="bg-white rounded-2xl border border-sky-100 p-4 shadow-sm">
            <p className="text-xs uppercase font-semibold text-slate-500">Total Billed</p>
            <p className="text-2xl font-bold text-slate-900 mt-1">${summary.total_billed.toFixed(2)}</p>
            <p className="text-xs text-slate-500 mt-0.5">{summary.total_bills} records (sample data)</p>
          </div>
          <div className="bg-white rounded-2xl border border-sky-100 p-4 shadow-sm">
            <p className="text-xs uppercase font-semibold text-slate-500">Collected</p>
            <p className="text-2xl font-bold text-emerald-600 mt-1">${summary.total_collected.toFixed(2)}</p>
            <p className="text-xs text-slate-500 mt-0.5">{summary.paid_count} paid in full</p>
          </div>
          <div className="bg-white rounded-2xl border border-sky-100 p-4 shadow-sm">
            <p className="text-xs uppercase font-semibold text-slate-500">Outstanding</p>
            <p className="text-2xl font-bold text-rose-600 mt-1">${summary.total_outstanding.toFixed(2)}</p>
            <p className="text-xs text-slate-500 mt-0.5">{summary.unpaid_count} unpaid · {summary.partial_count} partial</p>
          </div>
          <div className="bg-sky-600 text-white rounded-2xl p-4 shadow-sm flex flex-col justify-between">
            <p className="text-xs uppercase font-semibold text-sky-100">Quick Action</p>
            <button
              onClick={() => {
                setForm({
                  patient_id: patients[0]?.patient_id || '',
                  description: '',
                  amount: '',
                  paid_amount: '0',
                  due_date: nextWeek,
                });
                setShowModal(true);
              }}
              className="mt-2 inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-white text-sky-700 text-sm font-semibold hover:bg-sky-50"
            >
              <Icon name="plus" className="w-4 h-4" /> Create Patient Bill
            </button>
          </div>
        </div>
      )}

      {/* Search & Status Filters */}
      <div className="bg-white rounded-2xl border border-sky-100 p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div className="relative flex-1 min-w-[220px] max-w-md">
          <span className="absolute left-3 top-2.5 text-slate-400">
            <Icon name="search" className="w-4 h-4" />
          </span>
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by Patient ID (PAT-1002), Bill ID, or name..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-sky-500 focus:outline-none"
          />
        </div>
        <div className="flex gap-2">
          {['', 'Unpaid', 'Partial', 'Paid'].map((st) => (
            <button
              key={st || 'all'}
              onClick={() => setStatusFilter(st)}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border ${
                statusFilter === st
                  ? 'bg-sky-600 text-white border-sky-600'
                  : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-sky-50'
              }`}
            >
              {st || 'All Bills'}
            </button>
          ))}
        </div>
      </div>

      {error && <div className="p-3 rounded-xl bg-rose-50 text-rose-700 text-sm">{error}</div>}

      <div className="bg-white rounded-2xl border border-sky-100 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-sky-50/70 border-b border-sky-100 text-left text-xs uppercase text-slate-600">
              <tr>
                <th className="py-3 px-4">Bill ID</th>
                <th className="py-3 px-4">Patient</th>
                <th className="py-3 px-4">Description</th>
                <th className="py-3 px-4">Amount</th>
                <th className="py-3 px-4">Paid</th>
                <th className="py-3 px-4">Due Date</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {bills.map((b) => (
                <tr key={b.bill_id} className="hover:bg-sky-50/40">
                  <td className="py-3 px-4 font-mono font-semibold text-sky-700">{b.bill_id}</td>
                  <td className="py-3 px-4">
                    <div className="font-medium text-slate-900">{b.patient_name}</div>
                    <div className="text-xs font-mono text-slate-400">{b.patient_id}</div>
                  </td>
                  <td className="py-3 px-4 text-slate-700">{b.description}</td>
                  <td className="py-3 px-4 font-semibold text-slate-900">${b.amount.toFixed(2)}</td>
                  <td className="py-3 px-4 text-slate-600">${b.paid_amount.toFixed(2)}</td>
                  <td className="py-3 px-4 text-slate-600">{b.due_date}</td>
                  <td className="py-3 px-4">
                    <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${STATUS_STYLE[b.status]}`}>
                      {b.status}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-right space-x-2 whitespace-nowrap">
                    {b.status !== 'Paid' && (
                      <>
                        <button
                          onClick={() => openPaymentModal(b)}
                          className="px-3 py-1 rounded-lg bg-sky-50 text-sky-700 hover:bg-sky-100 text-xs font-semibold"
                        >
                          Update Payment
                        </button>
                        <button
                          onClick={() => handleMarkPaid(b.bill_id)}
                          className="px-3 py-1 rounded-lg bg-emerald-50 text-emerald-700 hover:bg-emerald-100 text-xs font-semibold"
                        >
                          Mark Paid
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Create Bill Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-sky-100">
            <h3 className="text-lg font-bold text-slate-900 mb-4">Create Sample Patient Bill</h3>
            <form onSubmit={handleCreate} className="space-y-3.5">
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
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Service Description</label>
                <input
                  required
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  placeholder="e.g., Outpatient Consultation & Lab Fee"
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Total Amount ($)</label>
                  <input
                    type="number"
                    step="0.01"
                    min="1"
                    required
                    value={form.amount}
                    onChange={(e) => setForm({ ...form, amount: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Paid Upfront ($)</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    value={form.paid_amount}
                    onChange={(e) => setForm({ ...form, paid_amount: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Due Date</label>
                <input
                  type="date"
                  required
                  value={form.due_date}
                  onChange={(e) => setForm({ ...form, due_date: e.target.value })}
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
                  Create Bill
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      {/* Update Payment Modal */}
      {editingBill && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-sm w-full p-6 shadow-xl border border-sky-100">
            <h3 className="text-lg font-bold text-slate-900 mb-1">Update Payment ({editingBill.bill_id})</h3>
            <p className="text-xs text-slate-500 mb-4">
              {editingBill.patient_name} · Total Billed: ${editingBill.amount.toFixed(2)}
            </p>
            <form onSubmit={handleUpdatePayment} className="space-y-3.5">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  Total Paid Amount ($)
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  max={editingBill.amount}
                  required
                  value={paymentAmount}
                  onChange={(e) => setPaymentAmount(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setEditingBill(null)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-sm font-medium text-slate-600"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold"
                >
                  Save Payment
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
