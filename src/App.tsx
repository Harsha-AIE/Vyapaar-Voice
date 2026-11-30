import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Layout } from '@/components/layout/Layout';
import { useAuth } from '@/providers/AuthProvider';
import Onboarding from '@/pages/Onboarding';
import Login from '@/pages/Login';
import Dashboard from '@/pages/Dashboard';
import Transactions from '@/pages/Transactions';
import Customers from '@/pages/Customers';
import CustomerDetail from '@/pages/CustomerDetail';
import Inventory from '@/pages/Inventory';
import Reports from '@/pages/Reports';
import Settings from '@/pages/Settings';

export default function App() {
  const { status } = useAuth();
  if (status === 'checking') return <p role="status" className="p-8 text-center">…</p>;
  const authed = status === 'authed';
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/welcome" element={authed ? <Navigate to="/" replace /> : <Onboarding />} />
        <Route path="/login" element={authed ? <Navigate to="/" replace /> : <Login />} />
        <Route element={authed ? <Layout /> : <Navigate to="/welcome" replace />}>
          <Route index element={<Dashboard />} />
          <Route path="transactions" element={<Transactions />} />
          <Route path="customers" element={<Customers />} />
          <Route path="customers/:id" element={<CustomerDetail />} />
          <Route path="inventory" element={<Inventory />} />
          <Route path="reports" element={<Reports />} />
          <Route path="settings" element={<Settings />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
