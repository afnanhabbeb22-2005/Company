import React, { useEffect, useState } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { Coffee, Play, Square, Target, CheckCircle2, Clock } from 'lucide-react';
import api from '../api/client';

const PERIODS = [
  '09:00-10:00',
  '10:00-11:00',
  '11:00-12:00',
  '12:00-13:00',
  '13:00-14:00',
  '14:00-15:00',
  '15:00-16:00',
  '16:00-17:00',
  '17:00-18:00',
];

const IST = 'Asia/Kolkata';

function toIST(value) {
  if (!value) return '';
  try {
    return new Date(value).toLocaleString('en-IN', {
      timeZone: IST,
      dateStyle: 'medium',
      timeStyle: 'short',
    });
  } catch {
    return String(value);
  }
}

export default function EmployeeDashboard() {
  const [dash, setDash] = useState(null);
  const [session, setSession] = useState(null);
  const [projects, setProjects] = useState([]);
  const [selectedProject, setSelectedProject] = useState('');
  const [period, setPeriod] = useState(PERIODS[0]);
  const [completedCount, setCompletedCount] = useState('');
  const [msg, setMsg] = useState({ type: '', text: '' });
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const loadData = async () => {
    try {
      const [dRes, sRes, pRes] = await Promise.all([
        api.get('/productivity/my-dashboard'),
        api.get('/attendance/current-session'),
        api.get('/projects'),
      ]);
      setDash(dRes.data);
      setSession(sRes.data);
      setProjects(pRes.data);
      if (pRes.data.length > 0 && !selectedProject) {
        setSelectedProject(String(pRes.data[0].id));
      }
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Failed to load dashboard.' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleStartShift = async () => {
    if (busy) return;
    if (!selectedProject) {
      setMsg({ type: 'error', text: 'Please select an assigned project first.' });
      return;
    }
    setBusy(true);
    try {
      await api.post('/attendance/start-shift', { project_id: Number(selectedProject) });
      setMsg({ type: 'success', text: 'Shift started. Server timestamp recorded.' });
      await loadData();
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Could not start shift.' });
    } finally {
      setBusy(false);
    }
  };

  const handleEndShift = async () => {
    if (busy) return;
    setBusy(true);
    try {
      const res = await api.post('/attendance/end-shift');
      setMsg({ type: 'success', text: `Shift ended. Logout timestamp recorded at ${toIST(res.data?.logout_time)}.` });
      await loadData();
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Could not end shift.' });
    } finally {
      setBusy(false);
    }
  };

  const handleBreakToggle = async () => {
    try {
      if (session?.active_break) {
        await api.post('/attendance/break/end');
        setMsg({ type: 'success', text: 'Break ended.' });
      } else {
        await api.post('/attendance/break/start', {});
        setMsg({ type: 'success', text: 'Break started.' });
      }
      loadData();
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Break action failed.' });
    }
  };

  const handleSubmitProductivity = async (e) => {
    e.preventDefault();
    if (!selectedProject || completedCount === '') return;
    try {
      await api.post('/productivity/submit', {
        project_id: Number(selectedProject),
        reporting_period: period,
        completed_count: Number(completedCount),
      });
      setCompletedCount('');
      setMsg({ type: 'success', text: `Productivity recorded for ${period}.` });
      loadData();
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Submission failed.' });
    }
  };

  if (loading) return <div className="p-8 text-slate-500">Loading dashboard...</div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Welcome, {dash?.full_name}</h1>
          <p className="text-sm text-slate-500">
            Status: <span className="font-semibold text-blue-600">{dash?.attendance_status}</span>
            {session?.active && session.session?.project_name && (
              <> · Active Project: <span className="font-semibold text-slate-800">{session.session.project_name}</span></>
            )}
            {session?.active && session.session?.login_time && (
              <> · Login: <span className="font-semibold text-slate-800">{toIST(session.session.login_time)}</span></>
            )}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {!session?.active ? (
            <>
              <select
                value={selectedProject}
                onChange={(e) => setSelectedProject(e.target.value)}
                className="px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
              >
                {projects.length === 0 ? (
                  <option value="">No assigned projects</option>
                ) : (
                  projects.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))
                )}
              </select>
              <button
                onClick={handleStartShift}
                disabled={projects.length === 0}
                className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 disabled:bg-slate-400 text-white rounded-lg text-sm font-semibold cursor-pointer"
              >
                <Play className="w-4 h-4" /> Start Shift
              </button>
            </>
          ) : (
            <>
              <button
                onClick={handleBreakToggle}
                disabled={busy}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold cursor-pointer disabled:opacity-50 ${
                  session.active_break
                    ? 'bg-amber-600 hover:bg-amber-700 text-white'
                    : 'bg-amber-100 hover:bg-amber-200 text-amber-800'
                }`}
              >
                <Coffee className="w-4 h-4" />
                {session.active_break ? 'End Break' : 'Start Break'}
              </button>
              <button
                onClick={handleEndShift}
                disabled={busy}
                className="flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg text-sm font-semibold cursor-pointer disabled:opacity-50"
              >
                <Square className="w-4 h-4" /> {busy ? 'Working...' : 'End Shift'}
              </button>
            </>
          )}
        </div>
      </div>

      {msg.text && (
        <div
          className={`p-3 rounded-lg text-sm border ${
            msg.type === 'error'
              ? 'bg-red-50 border-red-200 text-red-700'
              : 'bg-emerald-50 border-emerald-200 text-emerald-700'
          }`}
        >
          {msg.text}
        </div>
      )}

      {/* Top Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard title="Today's Target" value={dash?.daily_target?.toLocaleString() || 0} icon={Target} color="blue" />
        <StatCard title="Completed Images" value={dash?.completed_images?.toLocaleString() || 0} icon={CheckCircle2} color="emerald" />
        <StatCard title="Remaining Images" value={dash?.remaining_images?.toLocaleString() || 0} icon={Target} color="amber" />
        <StatCard title="Completion %" value={`${dash?.completion_percentage || 0}%`} icon={CheckCircle2} color="indigo" />
        <StatCard title="Working Hours" value={`${dash?.working_hours || 0}h`} icon={Clock} color="slate" />
      </div>

      {/* Progress Bar */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
        <div className="flex justify-between text-sm font-medium mb-2">
          <span className="text-slate-700">Daily Target Progress</span>
          <span className="text-blue-600 font-semibold">{dash?.completion_percentage || 0}%</span>
        </div>
        <div className="w-full h-3 bg-slate-100 rounded-full overflow-hidden">
          <div
            className="h-full bg-blue-600 transition-all duration-300"
            style={{ width: `${Math.min(100, dash?.completion_percentage || 0)}%` }}
          />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Submit Hourly Productivity */}
        <form onSubmit={handleSubmitProductivity} className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
          <h2 className="text-base font-bold text-slate-900">Submit Hourly Productivity</h2>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Project</label>
            <select
              value={selectedProject}
              onChange={(e) => setSelectedProject(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
            >
              {projects.length === 0 ? (
                <option value="">No assigned projects</option>
              ) : (
                projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))
              )}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Reporting Period</label>
            <select
              value={period}
              onChange={(e) => setPeriod(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
            >
              {PERIODS.map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Completed Images</label>
            <input
              type="number"
              min="0"
              required
              value={completedCount}
              onChange={(e) => setCompletedCount(e.target.value)}
              placeholder="e.g. 500"
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={projects.length === 0}
            className="w-full py-2.5 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-400 text-white font-semibold rounded-lg text-sm cursor-pointer"
          >
            Submit Hourly Count
          </button>
        </form>

        {/* Hourly Chart */}
        <div className="lg:col-span-2 bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
          <h2 className="text-base font-bold text-slate-900 mb-4">Today's Hourly Productivity</h2>
          {dash?.hourly_breakdown?.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-sm text-slate-400">
              No productivity data recorded today.
            </div>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={dash?.hourly_breakdown || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="period" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="completed" fill="#2563eb" name="Completed" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="target" fill="#cbd5e1" name="Target" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function StatCard({ title, value, icon: Icon, color }) {
  const colors = {
    blue: 'bg-blue-50 text-blue-600',
    emerald: 'bg-emerald-50 text-emerald-600',
    amber: 'bg-amber-50 text-amber-600',
    indigo: 'bg-indigo-50 text-indigo-600',
    slate: 'bg-slate-100 text-slate-700',
  };
  return (
    <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
      <div>
        <div className="text-xs font-medium text-slate-500">{title}</div>
        <div className="text-2xl font-bold text-slate-900 mt-1">{value}</div>
      </div>
      <div className={`p-3 rounded-lg ${colors[color]}`}>
        <Icon className="w-5 h-5" />
      </div>
    </div>
  );
}
