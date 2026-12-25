import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Eye, EyeOff, Lock, ShieldCheck, User } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [employeeCode, setEmployeeCode] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('employee');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!employeeCode.trim() || !password) {
      setError('Please enter both Employee ID and Password.');
      return;
    }
    setLoading(true);
    try {
      const user = await login(employeeCode.trim(), password);
      if (user.role === 'super_admin' || user.role === 'manager') {
        navigate('/admin');
      } else {
        navigate('/dashboard');
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          'Invalid Employee ID or password. Use your employee ID code (e.g. EMP001), not the numeric database ID.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-900 flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-white rounded-2xl shadow-2xl overflow-hidden">
        <div className="bg-slate-950 px-8 py-6 text-center border-b border-slate-800">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-blue-600/20 text-blue-400 mb-3">
            <ShieldCheck className="w-7 h-7" />
          </div>
          <h1 className="text-lg font-bold text-white tracking-wide">
            COMPANY WORKFORCE MANAGEMENT SYSTEM
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Employee Attendance, Projects & Productivity Portal
          </p>
        </div>

        <form onSubmit={handleSubmit} className="p-8 space-y-5">
          {error && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
              {error}
            </div>
          )}

          <div className="grid grid-cols-2 gap-2 p-1 bg-slate-100 rounded-lg">
            <button
              type="button"
              onClick={() => { setRole('employee'); setError(''); }}
              className={`py-2 rounded-md text-sm font-semibold transition-colors ${role === 'employee' ? 'bg-white text-blue-700 shadow' : 'text-slate-600 hover:text-slate-800'}`}
            >
              Employee
            </button>
            <button
              type="button"
              onClick={() => { setRole('admin'); setError(''); }}
              className={`py-2 rounded-md text-sm font-semibold transition-colors ${role === 'admin' ? 'bg-white text-blue-700 shadow' : 'text-slate-600 hover:text-slate-800'}`}
            >
              Admin
            </button>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              {role === 'admin' ? 'Admin User ID' : 'Employee ID'}
            </label>
            <div className="relative">
              <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
              <input
                type="text"
                value={employeeCode}
                onChange={(e) => setEmployeeCode(e.target.value)}
                placeholder={role === 'admin' ? 'e.g. ADMIN001' : 'e.g. EMP001'}
                className="w-full pl-10 pr-4 py-2.5 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-600 focus:border-blue-600 outline-none"
                autoComplete="username"
              />
            </div>
            {role === 'employee' && (
              <p className="mt-1.5 text-xs text-slate-500">
                Use your employee ID code (e.g. <span className="font-semibold">EMP001</span>). This is not the numeric database ID.
              </p>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Password
            </label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
              <input
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                className="w-full pl-10 pr-10 py-2.5 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-600 focus:border-blue-600 outline-none"
                autoComplete="current-password"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600"
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 px-4 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white font-semibold rounded-lg text-sm transition-colors cursor-pointer"
          >
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  );
}
