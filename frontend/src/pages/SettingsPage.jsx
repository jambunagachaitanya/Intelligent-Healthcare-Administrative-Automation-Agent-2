import React, { useEffect, useState, useCallback } from 'react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function SettingsPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';

  const [aiStatus, setAiStatus] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);
  const [users, setUsers] = useState([]);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [pwdForm, setPwdForm] = useState({ current_password: '', new_password: '' });

  const loadSettingsData = useCallback(async () => {
    setError('');
    try {
      const requests = [
        apiRequest('/api/ai/status'),
        apiRequest('/api/auth/audit-logs?limit=40'),
      ];
      if (isAdmin) {
        requests.push(apiRequest('/api/auth/users'));
      }
      const results = await Promise.all(requests);
      setAiStatus(results[0]);
      setAuditLogs(results[1]);
      if (isAdmin && results[2]) {
        setUsers(results[2]);
      }
    } catch (err) {
      setError(err.message);
    }
  }, [isAdmin]);

  useEffect(() => {
    loadSettingsData();
  }, [loadSettingsData]);

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    try {
      const res = await apiRequest('/api/auth/change-password', {
        method: 'POST',
        body: JSON.stringify(pwdForm),
      });
      setNotice(res.message);
      setPwdForm({ current_password: '', new_password: '' });
      loadSettingsData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleUpdateUser = async (targetUser, updates) => {
    setError('');
    setNotice('');
    try {
      await apiRequest(`/api/auth/users/${targetUser.id}/role`, {
        method: 'PATCH',
        body: JSON.stringify({
          role: updates.role ?? targetUser.role,
          is_active: updates.is_active ?? targetUser.is_active,
        }),
      });
      setNotice(`Updated account '${targetUser.username}'.`);
      loadSettingsData();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      {error && <div className="p-3 rounded-xl bg-rose-50 text-rose-700 text-sm">{error}</div>}
      {notice && <div className="p-3 rounded-xl bg-emerald-50 text-emerald-700 text-sm">{notice}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Profile & AI Integration Card */}
        <div className="bg-white rounded-2xl border border-sky-100 p-5 shadow-sm space-y-4">
          <h3 className="font-semibold text-slate-900">Account & Environment Status</h3>
          <div className="grid grid-cols-2 gap-3 text-sm bg-sky-50/50 rounded-xl p-4 border border-sky-100">
            <div>
              <p className="text-xs text-slate-500">Full Name</p>
              <p className="font-semibold text-slate-900">{user?.full_name}</p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Role</p>
              <p className="font-semibold text-sky-700 capitalize">{user?.role}</p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Username</p>
              <p className="font-mono text-slate-800">{user?.username}</p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Department</p>
              <p className="text-slate-800">{user?.department}</p>
            </div>
          </div>

          {aiStatus && (
            <div className="rounded-xl p-4 border border-slate-200 bg-slate-50 space-y-1">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold uppercase text-slate-600">Google Gemini AI Integration</p>
                <span
                  className={`text-xs font-semibold px-2.5 py-0.5 rounded-full ${
                    aiStatus.mode === 'live_gemini'
                      ? 'bg-emerald-100 text-emerald-800'
                      : 'bg-amber-100 text-amber-800'
                  }`}
                >
                  {aiStatus.mode === 'live_gemini' ? 'Live Gemini' : 'Demo Mode'}
                </span>
              </div>
              <p className="text-xs text-slate-600">{aiStatus.notice}</p>
            </div>
          )}
        </div>

        {/* Change Password */}
        <div className="bg-white rounded-2xl border border-sky-100 p-5 shadow-sm">
          <h3 className="font-semibold text-slate-900 mb-3">Update Password</h3>
          <form onSubmit={handleChangePassword} className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Current Password</label>
              <input
                type="password"
                required
                value={pwdForm.current_password}
                onChange={(e) => setPwdForm({ ...pwdForm, current_password: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">New Password (min 6 chars)</label>
              <input
                type="password"
                required
                minLength={6}
                value={pwdForm.new_password}
                onChange={(e) => setPwdForm({ ...pwdForm, new_password: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
              />
            </div>
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold"
            >
              Change Password
            </button>
          </form>
        </div>
      </div>

      {/* Admin Role Management */}
      {isAdmin && (
        <div className="bg-white rounded-2xl border border-sky-100 shadow-sm overflow-hidden">
          <div className="px-5 py-4 border-b border-sky-100">
            <h3 className="font-semibold text-slate-900">Role-Based Access Control (Admin)</h3>
            <p className="text-xs text-slate-500">Manage staff and administrator accounts.</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-sky-50/70 border-b border-sky-100 text-left text-xs uppercase text-slate-600">
                <tr>
                  <th className="py-3 px-4">Name</th>
                  <th className="py-3 px-4">Username / Email</th>
                  <th className="py-3 px-4">Department</th>
                  <th className="py-3 px-4">Role</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Manage</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-3 px-4 font-medium text-slate-900">{u.full_name}</td>
                    <td className="py-3 px-4 text-xs text-slate-600">
                      <div className="font-mono">{u.username}</div>
                      <div>{u.email}</div>
                    </td>
                    <td className="py-3 px-4 text-slate-600">{u.department}</td>
                    <td className="py-3 px-4">
                      <select
                        value={u.role}
                        disabled={u.id === user.id}
                        onChange={(e) => handleUpdateUser(u, { role: e.target.value })}
                        className="px-2.5 py-1 rounded-lg border border-slate-200 text-xs bg-white disabled:opacity-60"
                      >
                        <option value="staff">staff</option>
                        <option value="admin">admin</option>
                      </select>
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                          u.is_active ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'
                        }`}
                      >
                        {u.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right">
                      {u.id !== user.id && (
                        <button
                          onClick={() => handleUpdateUser(u, { is_active: !u.is_active })}
                          className="px-3 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-xs font-semibold text-slate-700"
                        >
                          {u.is_active ? 'Deactivate' : 'Activate'}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Audit Logs */}
      <div className="bg-white rounded-2xl border border-sky-100 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-sky-100">
          <h3 className="font-semibold text-slate-900">Security & Activity Audit Log</h3>
          <p className="text-xs text-slate-500">
            {isAdmin ? 'Showing all system and AI-confirmed administrative actions.' : 'Showing your account activity log.'}
          </p>
        </div>
        <div className="overflow-x-auto max-h-96 overflow-y-auto">
          <table className="w-full text-xs">
            <thead className="bg-sky-50/70 border-b border-sky-100 text-left uppercase text-slate-600 sticky top-0">
              <tr>
                <th className="py-2.5 px-4">Timestamp</th>
                <th className="py-2.5 px-4">User</th>
                <th className="py-2.5 px-4">Action</th>
                <th className="py-2.5 px-4">Resource</th>
                <th className="py-2.5 px-4">Source</th>
                <th className="py-2.5 px-4">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {auditLogs.map((log) => (
                <tr key={log.id} className="hover:bg-sky-50/30">
                  <td className="py-2.5 px-4 text-slate-500 whitespace-nowrap">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                  <td className="py-2.5 px-4 font-mono font-semibold text-slate-800">{log.username}</td>
                  <td className="py-2.5 px-4 font-mono text-sky-700">{log.action}</td>
                  <td className="py-2.5 px-4 font-mono text-slate-600">
                    {log.resource_type} {log.resource_id}
                  </td>
                  <td className="py-2.5 px-4">
                    <span
                      className={`px-2 py-0.5 rounded-full font-semibold ${
                        log.source === 'ai_assistant' ? 'bg-indigo-50 text-indigo-700' : 'bg-slate-100 text-slate-600'
                      }`}
                    >
                      {log.source}
                    </span>
                  </td>
                  <td className="py-2.5 px-4 text-slate-700">{log.details}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
