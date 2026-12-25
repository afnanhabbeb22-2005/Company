import React, { useEffect, useState } from 'react';
import { Plus, Search, UserX, UserCheck } from 'lucide-react';
import api from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function EmployeesPage() {
  const { user } = useAuth();
  const [employees, setEmployees] = useState([]);
  const [search, setSearch] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({
    employee_code: '',
    full_name: '',
    email: '',
    password: '',
    role: 'employee',
    department: '',
    designation: '',
    phone: '',
    daily_target: 4000,
  });
  const [error, setError] = useState('');

  const loadEmployees = () => {
    api.get('/employees', { params: { search: search || undefined } }).then((res) => setEmployees(res.data));
  };

  useEffect(() => {
    loadEmployees();
  }, [search]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await api.post('/employees', { ...form, daily_target: Number(form.daily_target) });
      setShowModal(false);
      setForm({
        employee_code: '',
        full_name: '',
        email: '',
        password: '',
        role: 'employee',
        department: '',
        designation: '',
        phone: '',
        daily_target: 4000,
      });
      loadEmployees();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create employee.');
    }
  };

  const toggleActive = async (emp) => {
    await api.put(`/employees/${emp.id}`, { is_active: !emp.is_active });
    loadEmployees();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Employee Management</h1>
          <p className="text-sm text-slate-500">Manage workforce accounts, roles, and daily targets</p>
        </div>
        {user?.role === 'super_admin' && (
          <button
            onClick={() => setShowModal(true)}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-semibold cursor-pointer"
          >
            <Plus className="w-4 h-4" /> Add Employee
          </button>
        )}
      </div>

      <div className="relative max-w-md">
        <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search by name or Employee ID..."
          className="w-full pl-10 pr-4 py-2 bg-white border border-slate-300 rounded-lg text-sm"
        />
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        {employees.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">No employee records found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
                <tr>
                  <th className="px-6 py-3">Employee ID</th>
                  <th className="px-6 py-3">Full Name</th>
                  <th className="px-6 py-3">Department</th>
                  <th className="px-6 py-3">Role</th>
                  <th className="px-6 py-3">Daily Target</th>
                  <th className="px-6 py-3">Status</th>
                  {user?.role === 'super_admin' && <th className="px-6 py-3">Action</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {employees.map((emp) => (
                  <tr key={emp.id} className="hover:bg-slate-50">
                    <td className="px-6 py-3 font-semibold text-slate-900">{emp.employee_code}</td>
                    <td className="px-6 py-3">
                      <div className="font-medium text-slate-900">{emp.full_name}</div>
                      <div className="text-xs text-slate-400">{emp.email}</div>
                    </td>
                    <td className="px-6 py-3 text-slate-600">{emp.department || '-'}</td>
                    <td className="px-6 py-3 uppercase text-xs font-semibold text-slate-600">{emp.role}</td>
                    <td className="px-6 py-3 font-medium">{emp.daily_target.toLocaleString()}</td>
                    <td className="px-6 py-3">
                      <span
                        className={`px-2.5 py-1 rounded-full text-xs font-semibold ${
                          emp.is_active ? 'bg-emerald-50 text-emerald-700' : 'bg-red-50 text-red-700'
                        }`}
                      >
                        {emp.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    {user?.role === 'super_admin' && (
                      <td className="px-6 py-3">
                        <button
                          onClick={() => toggleActive(emp)}
                          className="text-xs font-medium text-blue-600 hover:underline flex items-center gap-1 cursor-pointer"
                        >
                          {emp.is_active ? <UserX className="w-3.5 h-3.5" /> : <UserCheck className="w-3.5 h-3.5" />}
                          {emp.is_active ? 'Deactivate' : 'Activate'}
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl max-w-lg w-full p-6 space-y-4">
            <h2 className="text-lg font-bold text-slate-900">Add New Employee</h2>
            {error && <div className="p-2.5 bg-red-50 text-red-700 text-sm rounded-lg">{error}</div>}
            <form onSubmit={handleCreate} className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <input required placeholder="Employee ID (e.g. EMP001)" value={form.employee_code} onChange={(e) => setForm({ ...form, employee_code: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
              <input required placeholder="Full Name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
              <input required type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
              <input required type="password" placeholder="Password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
              <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} className="px-3 py-2 border rounded-lg text-sm">
                <option value="employee">Employee</option>
                <option value="manager">Manager</option>
              </select>
              <input placeholder="Department" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
              <input placeholder="Designation" value={form.designation} onChange={(e) => setForm({ ...form, designation: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
              <input type="number" placeholder="Daily Target" value={form.daily_target} onChange={(e) => setForm({ ...form, daily_target: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
              <div className="sm:col-span-2 flex justify-end gap-2 mt-2">
                <button type="button" onClick={() => setShowModal(false)} className="px-4 py-2 text-sm text-slate-600 hover:bg-slate-100 rounded-lg">Cancel</button>
                <button type="submit" className="px-4 py-2 text-sm bg-blue-600 text-white font-semibold rounded-lg">Create Employee</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
