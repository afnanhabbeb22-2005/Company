import React, { useEffect, useState } from 'react';
import { FolderPlus, Users } from 'lucide-react';
import api from '../api/client';
import { useAuth } from '../context/AuthContext';
import { SectionHero } from '../components/Visual';

export default function ProjectsPage() {
  const { user } = useAuth();
  const [projects, setProjects] = useState([]);
  const [employees, setEmployees] = useState([]);
  const [showCreate, setShowCreate] = useState(false);
  const [assignProj, setAssignProj] = useState(null);
  const [selectedEmpIds, setSelectedEmpIds] = useState([]);
  const [form, setForm] = useState({ name: '', code: '', description: '', daily_target: 4000 });

  const isAdminOrMgr = user?.role === 'super_admin' || user?.role === 'manager';

  const loadData = () => {
    api.get('/projects').then((res) => setProjects(res.data));
    if (isAdminOrMgr) {
      api.get('/employees').then((res) => setEmployees(res.data));
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    await api.post('/projects', { ...form, daily_target: Number(form.daily_target) });
    setShowCreate(false);
    setForm({ name: '', code: '', description: '', daily_target: 4000 });
    loadData();
  };

  const handleAssign = async (e) => {
    e.preventDefault();
    await api.post(`/projects/${assignProj.id}/assign`, { employee_ids: selectedEmpIds });
    setAssignProj(null);
    setSelectedEmpIds([]);
    loadData();
  };

  return (
    <div className="space-y-6">
      <SectionHero
        title="Projects"
        subtitle={
          isAdminOrMgr
            ? 'Create projects and assign employees to track productivity'
            : 'Projects assigned to you'
        }
        variant="projects"
      >
        {isAdminOrMgr && (
          <button
            onClick={() => setShowCreate(true)}
            className="flex items-center gap-2 px-4 py-2 bg-white text-emerald-700 rounded-lg text-sm font-semibold cursor-pointer hover:bg-emerald-50 transition-colors shadow-sm"
          >
            <FolderPlus className="w-4 h-4" /> New Project
          </button>
        )}
      </SectionHero>

      {projects.length === 0 ? (
        <div className="bg-white p-8 rounded-xl border border-slate-200 text-center text-sm text-slate-500">
          No projects created yet.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {projects.map((p) => (
            <div key={p.id} className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-3">
              <div className="flex justify-between items-start">
                <div>
                  <div className="text-xs font-bold text-blue-600 uppercase">{p.code}</div>
                  <h3 className="text-base font-bold text-slate-900">{p.name}</h3>
                </div>
                <span className="px-2 py-0.5 text-xs font-semibold rounded-full bg-emerald-50 text-emerald-700">
                  {p.status}
                </span>
              </div>
              <p className="text-xs text-slate-500 line-clamp-2">{p.description || 'No description provided.'}</p>
              <div className="pt-2 border-t border-slate-100 flex justify-between text-xs text-slate-600">
                <span>Daily Target: <strong>{p.daily_target.toLocaleString()}</strong></span>
                <span>Completed: <strong>{p.total_completed_images.toLocaleString()}</strong></span>
              </div>
              {isAdminOrMgr && (
                <button
                  onClick={() => setAssignProj(p)}
                  className="w-full mt-2 flex items-center justify-center gap-1.5 py-2 bg-slate-100 hover:bg-slate-200 text-slate-800 rounded-lg text-xs font-semibold cursor-pointer"
                >
                  <Users className="w-3.5 h-3.5" /> Assign Employees ({p.assigned_employees_count})
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {showCreate && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <form onSubmit={handleCreate} className="bg-white rounded-xl max-w-md w-full p-6 space-y-4">
            <h2 className="text-lg font-bold text-slate-900">Create Project</h2>
            <input required placeholder="Project Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
            <input required placeholder="Project Code (e.g. OCR-FR)" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
            <textarea placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
            <input type="number" placeholder="Daily Target" value={form.daily_target} onChange={(e) => setForm({ ...form, daily_target: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowCreate(false)} className="px-4 py-2 text-sm text-slate-600">Cancel</button>
              <button type="submit" className="px-4 py-2 text-sm bg-blue-600 text-white font-semibold rounded-lg">Create</button>
            </div>
          </form>
        </div>
      )}

      {assignProj && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <form onSubmit={handleAssign} className="bg-white rounded-xl max-w-md w-full p-6 space-y-4">
            <h2 className="text-lg font-bold text-slate-900">Assign Employees to {assignProj.name}</h2>
            <div className="max-h-60 overflow-y-auto space-y-2 border rounded-lg p-3">
              {employees.map((emp) => (
                <label key={emp.id} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={selectedEmpIds.includes(emp.id)}
                    onChange={(e) => {
                      if (e.target.checked) setSelectedEmpIds([...selectedEmpIds, emp.id]);
                      else setSelectedEmpIds(selectedEmpIds.filter((id) => id !== emp.id));
                    }}
                  />
                  <span>{emp.full_name} ({emp.employee_code})</span>
                </label>
              ))}
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setAssignProj(null)} className="px-4 py-2 text-sm text-slate-600">Cancel</button>
              <button type="submit" className="px-4 py-2 text-sm bg-blue-600 text-white font-semibold rounded-lg">Save Assignments</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
