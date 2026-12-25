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
import { Users, UserCheck, UserX, LogOut, Image, Target } from 'lucide-react';
import api from '../api/client';
import { toISTTime } from '../utils/time';

export default function ManagementDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/productivity/management-dashboard')
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-8 text-slate-500">Loading management dashboard...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Management Overview</h1>
        <p className="text-sm text-slate-500">Real-time workforce attendance and productivity metrics</p>
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card title="Total Employees" value={data?.total_employees || 0} icon={Users} />
        <Card title="Present Today" value={data?.present_today || 0} icon={UserCheck} />
        <Card title="Currently Working" value={data?.currently_working || 0} icon={UserCheck} />
        <Card title="Absent Today" value={data?.absent_today || 0} icon={UserX} />
        <Card title="Logged Out" value={data?.logged_out_today || 0} icon={LogOut} />
        <Card title="Images Completed Today" value={(data?.total_images_today || 0).toLocaleString()} icon={Image} />
        <Card title="Total Daily Target" value={(data?.total_daily_target || 0).toLocaleString()} icon={Target} />
        <Card title="Target Achievement" value={`${data?.target_achievement_percentage || 0}%`} icon={Target} />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
          <h2 className="text-base font-bold text-slate-900 mb-4">Hourly Productivity Trend</h2>
          {data?.hourly_trend?.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-sm text-slate-400">
              No productivity data available today.
            </div>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data?.hourly_trend || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="period" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="completed" fill="#2563eb" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
          <h2 className="text-base font-bold text-slate-900 mb-4">Project-Wise Productivity</h2>
          {data?.project_productivity?.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-sm text-slate-400">
              No project productivity recorded today.
            </div>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data?.project_productivity || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="project" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="completed" fill="#0f172a" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Real-time Monitoring Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200">
          <h2 className="text-base font-bold text-slate-900">Real-Time Employee Monitoring</h2>
        </div>
        {data?.monitoring_table?.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No employee records found. Add employees in the Employees section.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
                <tr>
                  <th className="px-6 py-3">Employee</th>
                  <th className="px-6 py-3">Project</th>
                  <th className="px-6 py-3">Login Time</th>
                  <th className="px-6 py-3">Images</th>
                  <th className="px-6 py-3">Target</th>
                  <th className="px-6 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.monitoring_table.map((row) => (
                  <tr key={row.employee_id} className="hover:bg-slate-50">
                    <td className="px-6 py-3 font-medium text-slate-900">
                      {row.employee_name} <span className="text-xs text-slate-400">({row.employee_code})</span>
                    </td>
                    <td className="px-6 py-3 text-slate-600">{row.project}</td>
                    <td className="px-6 py-3 text-slate-600">
                      {row.login_time ? toISTTime(row.login_time) : '-'}
                    </td>
                    <td className="px-6 py-3 font-semibold text-slate-900">{row.images_completed.toLocaleString()}</td>
                    <td className="px-6 py-3 text-slate-600">{row.daily_target.toLocaleString()}</td>
                    <td className="px-6 py-3">
                      <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-blue-50 text-blue-700">
                        {row.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function Card({ title, value, icon: Icon }) {
  return (
    <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
      <div>
        <div className="text-xs font-medium text-slate-500">{title}</div>
        <div className="text-2xl font-bold text-slate-900 mt-1">{value}</div>
      </div>
      <div className="p-3 rounded-lg bg-slate-100 text-slate-700">
        <Icon className="w-5 h-5" />
      </div>
    </div>
  );
}
