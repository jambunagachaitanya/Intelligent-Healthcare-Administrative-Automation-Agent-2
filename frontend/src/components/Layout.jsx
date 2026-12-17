import React, { useState } from 'react';
import { Icon } from './Icons';

export const MENU_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: 'dashboard' },
  { id: 'patients', label: 'Patients', icon: 'patients' },
  { id: 'appointments', label: 'Appointments', icon: 'appointments' },
  { id: 'assistant', label: 'AI Assistant', icon: 'ai' },
  { id: 'billing', label: 'Billing', icon: 'billing' },
  { id: 'insurance', label: 'Insurance', icon: 'insurance' },
  { id: 'documents', label: 'Documents', icon: 'documents' },
  { id: 'notifications', label: 'Notifications', icon: 'notifications' },
  { id: 'settings', label: 'Settings', icon: 'settings' },
];

export default function Layout({
  activePage,
  onNavigate,
  user,
  onLogout,
  unreadNotifications,
  aiStatus,
  children,
}) {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const activeTitle = MENU_ITEMS.find((m) => m.id === activePage)?.label || 'Dashboard';

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Mobile backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-slate-900/40 z-30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-white border-r border-sky-100 shadow-sm flex flex-col transform transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="px-5 py-5 border-b border-sky-100 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-sky-600 text-white flex items-center justify-center shadow-sm">
            <Icon name="pulse" className="w-6 h-6" />
          </div>
          <div>
            <h1 className="font-bold text-slate-900 text-lg leading-tight">MediAdmin AI</h1>
            <p className="text-xs text-sky-600 font-medium">Healthcare Automation</p>
          </div>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {MENU_ITEMS.map((item) => {
            const isActive = activePage === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  onNavigate(item.id);
                  setSidebarOpen(false);
                }}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-sky-600 text-white shadow-sm'
                    : 'text-slate-600 hover:bg-sky-50 hover:text-sky-700'
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon name={item.icon} className="w-4 h-4" />
                  <span>{item.label}</span>
                </span>
                {item.id === 'notifications' && unreadNotifications > 0 && (
                  <span
                    className={`text-xs px-2 py-0.5 rounded-full font-semibold ${
                      isActive ? 'bg-white text-sky-700' : 'bg-sky-100 text-sky-700'
                    }`}
                  >
                    {unreadNotifications}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="p-3 border-t border-sky-100">
          <button
            onClick={onLogout}
            className="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium text-rose-600 hover:bg-rose-50 transition-colors"
          >
            <Icon name="logout" className="w-4 h-4" />
            <span>Logout</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Navbar */}
        <header className="sticky top-0 z-20 bg-white/95 backdrop-blur border-b border-sky-100 px-4 sm:px-6 py-3.5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="p-2 rounded-lg text-slate-600 hover:bg-sky-50 lg:hidden"
              aria-label="Open menu"
            >
              <Icon name="menu" className="w-5 h-5" />
            </button>
            <div>
              <h2 className="text-lg font-semibold text-slate-900">{activeTitle}</h2>
              <p className="text-xs text-slate-500 hidden sm:block">
                Fictional prototype environment — No real patient data or PHI
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {aiStatus && (
              <button
                onClick={() => onNavigate('assistant')}
                className={`hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold border ${
                  aiStatus.mode === 'live_gemini'
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                    : 'bg-amber-50 text-amber-800 border-amber-200'
                }`}
                title={aiStatus.notice}
              >
                <span
                  className={`w-2 h-2 rounded-full ${
                    aiStatus.mode === 'live_gemini' ? 'bg-emerald-500' : 'bg-amber-500'
                  }`}
                />
                {aiStatus.mode === 'live_gemini' ? 'Gemini Live AI' : 'AI Demo Mode'}
              </button>
            )}

            <button
              onClick={() => onNavigate('notifications')}
              className="relative p-2 rounded-xl bg-sky-50 text-sky-700 hover:bg-sky-100 transition-colors"
              title="Notifications"
            >
              <Icon name="notifications" className="w-5 h-5" />
              {unreadNotifications > 0 && (
                <span className="absolute -top-1 -right-1 w-5 h-5 rounded-full bg-rose-500 text-white text-[10px] font-bold flex items-center justify-center">
                  {unreadNotifications > 9 ? '9+' : unreadNotifications}
                </span>
              )}
            </button>

            <div className="flex items-center gap-2.5 pl-2 border-l border-slate-200">
              <div className="w-9 h-9 rounded-full bg-sky-100 text-sky-700 font-bold text-sm flex items-center justify-center uppercase">
                {(user?.full_name || user?.username || 'U').slice(0, 2)}
              </div>
              <div className="hidden md:block text-left">
                <p className="text-sm font-semibold text-slate-800 leading-none">{user?.full_name}</p>
                <p className="text-xs text-slate-500 mt-1 capitalize">
                  {user?.role} · {user?.department}
                </p>
              </div>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
