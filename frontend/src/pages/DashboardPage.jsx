import React, { useEffect, useState } from 'react';
import { apiRequest } from '../api/client';
import { Icon } from '../components/Icons';

export default function DashboardPage({ onNavigate }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest('/api/dashboard/summary')
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="py-12 text-center text-slate-500">Loading hospital dashboard...</div>;
  }
  if (error) {
    return <div className="p-4 rounded-xl bg-rose-50 text-rose-700">{error}</div>;
  }

  const { kpis, charts, recent_activities } = data;
  const maxTrend = Math.max(1, ...charts.appointment_trend.map((d) => d.total));
  const totalBilling = charts.billing_breakdown.collected + charts.billing_breakdown.outstanding;
  const collectedPct = totalBilling > 0 ? Math.round((charts.billing_breakdown.collected / totalBilling) * 100) : 0;

  const statCards = [
    {
      label: 'Total Patients',
      value: kpis.total_patients,
      sub: 'Registered records',
      tone: 'bg-sky-50 text-sky-700 border-sky-100',
      page: 'patients',
    },
    {
      label: "Today's Appointments",
      value: kpis.todays_appointments,
      sub: `${kpis.scheduled_appointments} total scheduled`,
      tone: 'bg-blue-50 text-blue-700 border-blue-100',
      page: 'appointments',
    },
    {
      label: 'Pending Appointments',
      value: kpis.pending_appointments,
      sub: 'Awaiting intake/completion',
      tone: 'bg-amber-50 text-amber-700 border-amber-100',
      page: 'appointments',
    },
    {
      label: 'Completed Appointments',
      value: kpis.completed_appointments,
      sub: 'Visits finalized',
      tone: 'bg-emerald-50 text-emerald-700 border-emerald-100',
      page: 'appointments',
    },
    {
      label: 'Pending Bills',
      value: kpis.pending_bills_count,
      sub: `$${kpis.pending_bills_amount.toFixed(2)} outstanding`,
      tone: 'bg-rose-50 text-rose-700 border-rose-100',
      page: 'billing',
    },
    {
      label: 'Pending Insurance',
      value: kpis.pending_insurance,
      sub: 'Manual review queue',
      tone: 'bg-indigo-50 text-indigo-700 border-indigo-100',
      page: 'insurance',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Quick Actions */}
      <div className="bg-white rounded-2xl border border-sky-100 p-4 sm:p-5 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="font-semibold text-slate-900">Quick Administrative Actions</h3>
          <p className="text-xs text-slate-500">Jump directly into routine hospital workflows or ask the AI assistant.</p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <button
            onClick={() => onNavigate('patients')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold shadow-sm"
          >
            <Icon name="plus" className="w-4 h-4" /> Register Patient
          </button>
          <button
            onClick={() => onNavigate('appointments')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-sky-50 hover:bg-sky-100 text-sky-700 border border-sky-200 text-xs font-semibold"
          >
            <Icon name="appointments" className="w-4 h-4" /> Schedule Appointment
          </button>
          <button
            onClick={() => onNavigate('billing')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-sky-50 hover:bg-sky-100 text-sky-700 border border-sky-200 text-xs font-semibold"
          >
            <Icon name="billing" className="w-4 h-4" /> Create Bill
          </button>
          <button
            onClick={() => onNavigate('assistant')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold"
          >
            <Icon name="ai" className="w-4 h-4" /> Ask AI Assistant
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {statCards.map((card) => (
          <button
            key={card.label}
            onClick={() => onNavigate(card.page)}
            className="text-left bg-white rounded-2xl border border-sky-100 p-5 shadow-sm hover:shadow-md hover:border-sky-200 transition"
          >
            <div className="flex items-start justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{card.label}</p>
                <p className="text-3xl font-bold text-slate-900 mt-1.5">{card.value}</p>
                <p className="text-xs text-slate-500 mt-1">{card.sub}</p>
              </div>
              <span className={`px-2.5 py-1 rounded-lg text-xs font-semibold border ${card.tone}`}>
                View
              </span>
            </div>
          </button>
        ))}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* 7-Day Appointment Volume Bar Chart */}
        <div className="lg:col-span-2 bg-white rounded-2xl border border-sky-100 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="font-semibold text-slate-900">7-Day Appointment Schedule Overview</h3>
              <p className="text-xs text-slate-500">Completed vs. upcoming/pending appointments</p>
            </div>
            <div className="flex items-center gap-3 text-xs text-slate-600">
              <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-sm bg-sky-500 inline-block" /> Pending/Sched</span>
              <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-sm bg-emerald-500 inline-block" /> Completed</span>
            </div>
          </div>

          <div className="h-48 flex items-end justify-between gap-3 pt-4 border-b border-slate-100 pb-2">
            {charts.appointment_trend.map((day) => {
              const compH = Math.round((day.completed / maxTrend) * 140);
              const pendH = Math.round((day.pending / maxTrend) * 140);
              return (
                <div key={day.date} className="flex-1 flex flex-col items-center gap-1.5">
                  <span className="text-xs font-semibold text-slate-700">{day.total}</span>
                  <div className="w-full max-w-[44px] flex flex-col justify-end h-36 bg-slate-50 rounded-lg overflow-hidden p-1 gap-0.5">
                    {day.pending > 0 && (
                      <div
                        style={{ height: `${Math.max(8, pendH)}px` }}
                        className="w-full bg-sky-500 rounded-sm transition-all"
                        title={`Pending/Scheduled: ${day.pending}`}
                      />
                    )}
                    {day.completed > 0 && (
                      <div
                        style={{ height: `${Math.max(8, compH)}px` }}
                        className="w-full bg-emerald-500 rounded-sm transition-all"
                        title={`Completed: ${day.completed}`}
                      />
                    )}
                  </div>
                  <span className="text-[11px] text-slate-500 font-medium">{day.label}</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Billing & Department Summary */}
        <div className="bg-white rounded-2xl border border-sky-100 p-5 shadow-sm space-y-5">
          <div>
            <h3 className="font-semibold text-slate-900">Billing Collection Summary</h3>
            <p className="text-xs text-slate-500 mt-0.5">
              ${charts.billing_breakdown.collected.toFixed(2)} collected of ${totalBilling.toFixed(2)}
            </p>
            <div className="mt-3 w-full h-3 bg-slate-100 rounded-full overflow-hidden">
              <div
                style={{ width: `${collectedPct}%` }}
                className="h-full bg-sky-600 rounded-full transition-all"
              />
            </div>
            <div className="flex justify-between text-xs text-slate-600 mt-2">
              <span>Collected: {collectedPct}%</span>
              <span>Outstanding: ${charts.billing_breakdown.outstanding.toFixed(2)}</span>
            </div>
          </div>

          <div className="border-t border-slate-100 pt-4">
            <h4 className="font-semibold text-slate-900 text-sm mb-3">Appointments by Department</h4>
            <div className="space-y-2.5">
              {charts.departments.map((d) => (
                <div key={d.department} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-700 font-medium">{d.department}</span>
                    <span className="text-slate-500">{d.count}</span>
                  </div>
                  <div className="w-full h-2 bg-sky-50 rounded-full overflow-hidden">
                    <div
                      style={{ width: `${Math.min(100, d.count * 22)}%` }}
                      className="h-full bg-sky-500 rounded-full"
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Recent Activity Log */}
      <div className="bg-white rounded-2xl border border-sky-100 p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-semibold text-slate-900">Recent Administrative Activities</h3>
          <span className="text-xs text-slate-500">Latest audit trail entries</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase text-slate-500 border-b border-slate-100">
                <th className="py-2.5 pr-4">User</th>
                <th className="py-2.5 pr-4">Action</th>
                <th className="py-2.5 pr-4">Resource</th>
                <th className="py-2.5 pr-4">Details</th>
                <th className="py-2.5">Source</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {recent_activities.map((act) => (
                <tr key={act.id} className="hover:bg-sky-50/40">
                  <td className="py-2.5 pr-4 font-medium text-slate-800">{act.username}</td>
                  <td className="py-2.5 pr-4">
                    <span className="px-2 py-0.5 rounded-md bg-sky-50 text-sky-700 text-xs font-mono">
                      {act.action}
                    </span>
                  </td>
                  <td className="py-2.5 pr-4 text-slate-600 text-xs">
                    {act.resource_type} {act.resource_id ? `(${act.resource_id})` : ''}
                  </td>
                  <td className="py-2.5 pr-4 text-slate-600">{act.details}</td>
                  <td className="py-2.5">
                    <span
                      className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                        act.source === 'ai_assistant'
                          ? 'bg-indigo-50 text-indigo-700'
                          : 'bg-slate-100 text-slate-600'
                      }`}
                    >
                      {act.source === 'ai_assistant' ? 'AI Assistant' : 'Web UI'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
