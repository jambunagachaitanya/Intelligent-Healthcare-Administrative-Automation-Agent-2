import React, { useState, useEffect, useCallback } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { apiRequest } from './api/client';
import Layout from './components/Layout';
import AuthPage from './pages/AuthPage';
import DashboardPage from './pages/DashboardPage';
import PatientsPage from './pages/PatientsPage';
import AppointmentsPage from './pages/AppointmentsPage';
import AssistantPage from './pages/AssistantPage';
import BillingPage from './pages/BillingPage';
import InsurancePage from './pages/InsurancePage';
import DocumentsPage from './pages/DocumentsPage';
import NotificationsPage from './pages/NotificationsPage';
import SettingsPage from './pages/SettingsPage';

function AuthenticatedShell() {
  const { user, loading, logout } = useAuth();
  const [activePage, setActivePage] = useState('dashboard');
  const [unreadCount, setUnreadCount] = useState(0);
  const [aiStatus, setAiStatus] = useState(null);

  const refreshHeaderBadges = useCallback(async () => {
    if (!user) return;
    try {
      const [notifs, ai] = await Promise.all([
        apiRequest('/api/notifications?unread_only=true'),
        apiRequest('/api/ai/status'),
      ]);
      setUnreadCount(Array.isArray(notifs) ? notifs.length : 0);
      setAiStatus(ai);
    } catch {
      // Ignore transient refresh failures
    }
  }, [user]);

  useEffect(() => {
    refreshHeaderBadges();
  }, [refreshHeaderBadges, activePage]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-sky-50">
        <div className="text-center">
          <div className="w-10 h-10 border-4 border-sky-600 border-t-transparent rounded-full animate-spin mx-auto mb-3" />
          <p className="text-sm font-medium text-sky-800">Verifying session...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <AuthPage />;
  }

  const renderPage = () => {
    switch (activePage) {
      case 'dashboard':
        return <DashboardPage onNavigate={setActivePage} />;
      case 'patients':
        return <PatientsPage />;
      case 'appointments':
        return <AppointmentsPage />;
      case 'assistant':
        return <AssistantPage />;
      case 'billing':
        return <BillingPage />;
      case 'insurance':
        return <InsurancePage />;
      case 'documents':
        return <DocumentsPage />;
      case 'notifications':
        return <NotificationsPage onNotificationsUpdated={refreshHeaderBadges} />;
      case 'settings':
        return <SettingsPage />;
      default:
        return <DashboardPage onNavigate={setActivePage} />;
    }
  };

  return (
    <Layout
      activePage={activePage}
      onNavigate={setActivePage}
      user={user}
      onLogout={logout}
      unreadNotifications={unreadCount}
      aiStatus={aiStatus}
    >
      {renderPage()}
    </Layout>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AuthenticatedShell />
    </AuthProvider>
  );
}
