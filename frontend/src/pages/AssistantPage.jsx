import React, { useEffect, useState } from 'react';
import { apiRequest } from '../api/client';
import { Icon } from '../components/Icons';

const SAMPLE_PROMPTS = [
  'How many appointments are scheduled today?',
  'Find patient PAT-1001',
  'Show pending appointments',
  'Schedule an appointment for PAT-1001 with Dr. Sarah Lin on 2026-12-20 at 10:00',
  'Explain billing procedures',
  'Summarize administrative documents',
];

export default function AssistantPage() {
  const [status, setStatus] = useState(null);
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content:
        'Hello! I am MediAdmin AI, your administrative automation assistant. I can query live patient, appointment, billing, and document records, and prepare record updates with your explicit confirmation. I do not provide medical diagnoses or treatment advice.',
      workflow_steps: [],
      pending_action: null,
    },
  ]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    apiRequest('/api/ai/status').then(setStatus).catch(() => {});
  }, []);

  const sendPrompt = async (promptText) => {
    const trimmed = (promptText ?? input).trim();
    if (!trimmed || busy) return;

    const userMsg = { role: 'user', content: trimmed };
    const nextHistory = [...messages, userMsg];
    setMessages(nextHistory);
    setInput('');
    setBusy(true);

    try {
      const res = await apiRequest('/api/ai/chat', {
        method: 'POST',
        body: JSON.stringify({
          message: trimmed,
          history: nextHistory.slice(-8).map((m) => ({ role: m.role, content: m.content })),
        }),
      });
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.reply,
          mode: res.mode,
          model_name: res.model_name,
          workflow_steps: res.workflow_steps || [],
          pending_action: res.pending_action || null,
          action_resolved: false,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: `Error: ${err.message}`, workflow_steps: [] },
      ]);
    } finally {
      setBusy(false);
    }
  };

  const handleConfirm = async (msgIndex, pendingAction, approved) => {
    setBusy(true);
    try {
      const res = await apiRequest('/api/ai/confirm', {
        method: 'POST',
        body: JSON.stringify({
          action_type: pendingAction.action_type,
          payload: pendingAction.payload,
          approved,
        }),
      });
      setMessages((prev) => {
        const updated = prev.map((m, idx) =>
          idx === msgIndex ? { ...m, action_resolved: true, resolution_status: res.status } : m
        );
        return [
          ...updated,
          {
            role: 'assistant',
            content: `${res.status === 'executed' ? 'Confirmed & Executed:' : 'Cancelled:'} ${res.message}`,
            workflow_steps: [
              approved ? '6. Staff approved action' : '6. Staff cancelled action',
              approved ? '7. Executed via backend API & logged to audit trail' : '7. Logged cancellation with no DB changes',
            ],
          },
        ];
      });
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: `Action could not be completed: ${err.message}` },
      ]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* Status Banner */}
      {status && (
        <div
          className={`p-4 rounded-2xl border flex flex-wrap items-center justify-between gap-3 ${
            status.mode === 'live_gemini'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-900'
              : 'bg-amber-50 border-amber-200 text-amber-900'
          }`}
        >
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-white/80">
              <Icon name="ai" className="w-5 h-5" />
            </div>
            <div>
              <p className="font-semibold text-sm">
                {status.mode === 'live_gemini'
                  ? `Live Google Gemini AI Active (${status.model_name})`
                  : 'Demo Mode Active (No GEMINI_API_KEY configured)'}
              </p>
              <p className="text-xs opacity-90">{status.notice}</p>
            </div>
          </div>
          <span className="text-xs font-semibold px-3 py-1 rounded-full bg-white/80 border border-current/20">
            Human-in-the-Loop Confirmation Enabled
          </span>
        </div>
      )}

      {/* Sample Prompts */}
      <div className="flex flex-wrap gap-2">
        {SAMPLE_PROMPTS.map((p) => (
          <button
            key={p}
            onClick={() => sendPrompt(p)}
            disabled={busy}
            className="text-xs px-3 py-1.5 rounded-full bg-white border border-sky-200 text-sky-700 hover:bg-sky-50 font-medium transition"
          >
            {p}
          </button>
        ))}
      </div>

      {/* Chat Container */}
      <div className="bg-white rounded-2xl border border-sky-100 shadow-sm flex flex-col h-[540px]">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.map((m, idx) => (
            <div key={idx} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap ${
                  m.role === 'user'
                    ? 'bg-sky-600 text-white'
                    : 'bg-slate-50 border border-slate-200 text-slate-800'
                }`}
              >
                <div>{m.content}</div>

                {/* Human Confirmation Card */}
                {m.pending_action && !m.action_resolved && (
                  <div className="mt-3 p-3.5 rounded-xl bg-white border-2 border-sky-300 shadow-sm space-y-2.5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold uppercase tracking-wider text-sky-700">
                        Confirmation Required
                      </span>
                      <span className="text-[11px] font-mono text-slate-500">
                        {m.pending_action.action_type}
                      </span>
                    </div>
                    <p className="text-xs font-medium text-slate-800">{m.pending_action.summary}</p>
                    <div className="flex gap-2 pt-1">
                      <button
                        onClick={() => handleConfirm(idx, m.pending_action, true)}
                        disabled={busy}
                        className="px-3.5 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold"
                      >
                        Confirm & Execute
                      </button>
                      <button
                        onClick={() => handleConfirm(idx, m.pending_action, false)}
                        disabled={busy}
                        className="px-3.5 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                )}

                {m.pending_action && m.action_resolved && (
                  <div className="mt-2 text-xs font-semibold text-slate-500">
                    [Action {m.resolution_status}]
                  </div>
                )}

                {/* Workflow Trace */}
                {m.workflow_steps && m.workflow_steps.length > 0 && (
                  <details className="mt-2 text-xs text-slate-500">
                    <summary className="cursor-pointer font-medium hover:text-sky-700">
                      Agent Workflow Trace ({m.workflow_steps.length} steps)
                    </summary>
                    <ul className="mt-1 space-y-0.5 pl-3 list-disc">
                      {m.workflow_steps.map((s, i) => (
                        <li key={i}>{s}</li>
                      ))}
                    </ul>
                  </details>
                )}
              </div>
            </div>
          ))}
          {busy && (
            <div className="text-xs text-slate-400 italic">MediAdmin AI is checking authorized records...</div>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendPrompt();
          }}
          className="p-3.5 border-t border-slate-100 flex gap-2.5 bg-slate-50/50 rounded-b-2xl"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask an administrative question or request an appointment action..."
            className="flex-1 px-4 py-2.5 rounded-xl border border-slate-200 bg-white text-sm focus:ring-2 focus:ring-sky-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={busy || !input.trim()}
            className="px-5 py-2.5 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold disabled:opacity-50"
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
