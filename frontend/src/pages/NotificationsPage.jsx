import React, { useEffect, useState, useCallback } from 'react';
import { apiRequest } from '../api/client';
import { Icon } from '../components/Icons';

const SEVERITY_STYLE = {
  info: 'bg-sky-50 text-sky-700 border-sky-200',
  warning: 'bg-amber-50 text-amber-800 border-amber-200',
  urgent: 'bg-rose-50 text-rose-700 border-rose-200',
};

export default function NotificationsPage({ onNotificationsUpdated }) {
  const [items, setItems] = useState([]);
  const [category, setCategory] = useState('');
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);

  const [form, setForm] = useState({
    title: '',
    message: '',
    category: 'reminder',
    severity: 'info',
    related_entity: '',
  });

  const loadNotifications = useCallback(async () => {
    setError('');
    try {
      const params = new URLSearchParams();
      if (category) params.set('category', category);
      if (unreadOnly) params.set('unread_only', 'true');
      const data = await apiRequest(`/api/notifications?${params.toString()}`);
      setItems(data);
    } catch (err) {
      setError(err.message);
    }
  }, [category, unreadOnly]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const markRead = async (id) => {
    try {
      await apiRequest(`/api/notifications/${id}/read`, { method: 'POST' });
      await loadNotifications();
      onNotificationsUpdated?.();
    } catch (err) {
      setError(err.message);
    }
  };

  const markAllRead = async () => {
    try {
      await apiRequest('/api/notifications/read-all', { method: 'POST' });
      await loadNotifications();
      onNotificationsUpdated?.();
    } catch (err) {
      setError(err.message);
    }
  };

  const createReminder = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await apiRequest('/api/notifications', {
        method: 'POST',
        body: JSON.stringify(form),
      });
      setShowModal(false);
      setForm({ title: '', message: '', category: 'reminder', severity: 'info', related_entity: '' });
      await loadNotifications();
      onNotificationsUpdated?.();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-5">
      {/* Controls */}
      <div className="bg-white rounded-2xl border border-sky-100 p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {[
            { id: '', label: 'All' },
            { id: 'appointment', label: 'Appointments' },
            { id: 'billing', label: 'Billing' },
            { id: 'insurance', label: 'Insurance' },
            { id: 'reminder', label: 'Reminders' },
          ].map((tab) => (
            <button
              key={tab.id || 'all'}
              onClick={() => setCategory(tab.id)}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border ${
                category === tab.id
                  ? 'bg-sky-600 text-white border-sky-600'
                  : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-sky-50'
              }`}
            >
              {tab.label}
            </button>
          ))}
          <label className="ml-2 inline-flex items-center gap-2 text-xs font-medium text-slate-600 cursor-pointer">
            <input
              type="checkbox"
              checked={unreadOnly}
              onChange={(e) => setUnreadOnly(e.target.checked)}
              className="rounded border-slate-300 text-sky-600 focus:ring-sky-500"
            />
            Unread only
          </label>
        </div>

        <div className="flex gap-2">
          <button
            onClick={markAllRead}
            className="px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold"
          >
            Mark All Read
          </button>
          <button
            onClick={() => setShowModal(true)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold"
          >
            <Icon name="plus" className="w-4 h-4" /> Add Reminder
          </button>
        </div>
      </div>

      {error && <div className="p-3 rounded-xl bg-rose-50 text-rose-700 text-sm">{error}</div>}

      {/* Notification List */}
      <div className="space-y-3">
        {items.length === 0 ? (
          <div className="bg-white rounded-2xl border border-sky-100 p-8 text-center text-slate-400 text-sm">
            No notifications match the selected filters.
          </div>
        ) : (
          items.map((n) => (
            <div
              key={n.id}
              className={`rounded-2xl border p-4 shadow-sm flex flex-wrap items-start justify-between gap-4 transition ${
                n.is_read ? 'bg-white border-slate-200 opacity-80' : 'bg-sky-50/40 border-sky-200'
              }`}
            >
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  {!n.is_read && <span className="w-2 h-2 rounded-full bg-sky-600" />}
                  <h4 className="font-semibold text-slate-900 text-sm">{n.title}</h4>
                  <span
                    className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border capitalize ${
                      SEVERITY_STYLE[n.severity] || SEVERITY_STYLE.info
                    }`}
                  >
                    {n.category} · {n.severity}
                  </span>
                  {n.related_entity && (
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-100 text-slate-600">
                      {n.related_entity}
                    </span>
                  )}
                </div>
                <p className="text-sm text-slate-700">{n.message}</p>
                <p className="text-[11px] text-slate-400">
                  {new Date(n.created_at).toLocaleString()}
                </p>
              </div>
              {!n.is_read && (
                <button
                  onClick={() => markRead(n.id)}
                  className="px-3 py-1.5 rounded-xl bg-white border border-sky-200 text-sky-700 hover:bg-sky-50 text-xs font-semibold"
                >
                  Mark Read
                </button>
              )}
            </div>
          ))
        )}
      </div>

      {/* Add Reminder Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-sky-100">
            <h3 className="text-lg font-bold text-slate-900 mb-4">Create Administrative Reminder</h3>
            <form onSubmit={createReminder} className="space-y-3.5">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Title</label>
                <input
                  required
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  placeholder="e.g., End-of-day billing reconciliation"
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Message</label>
                <textarea
                  required
                  rows={3}
                  value={form.message}
                  onChange={(e) => setForm({ ...form, message: e.target.value })}
                  placeholder="Details for reception or administrative staff..."
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Category</label>
                  <select
                    value={form.category}
                    onChange={(e) => setForm({ ...form, category: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
                  >
                    <option value="reminder">Reminder</option>
                    <option value="appointment">Appointment</option>
                    <option value="billing">Billing</option>
                    <option value="insurance">Insurance</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Severity</label>
                  <select
                    value={form.severity}
                    onChange={(e) => setForm({ ...form, severity: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
                  >
                    <option value="info">Info</option>
                    <option value="warning">Warning</option>
                    <option value="urgent">Urgent</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  Related Record ID (Optional)
                </label>
                <input
                  value={form.related_entity}
                  onChange={(e) => setForm({ ...form, related_entity: e.target.value })}
                  placeholder="e.g., PAT-1001, APT-2003, BILL-3002"
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm font-mono"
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
                  Save Reminder
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
