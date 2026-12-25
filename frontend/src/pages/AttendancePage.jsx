import React, { useEffect, useState } from 'react';
import api from '../api/client';

export default function AttendancePage() {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/attendance/history')
      .then((res) => setRecords(res.data))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Attendance History</h1>
        <p className="text-sm text-slate-500">Server-recorded login, logout, and working hours</p>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading attendance records...</div>
        ) : records.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">No attendance records found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
                <tr>
                  <th className="px-6 py-3">Date</th>
                  <th className="px-6 py-3">Employee</th>
                  <th className="px-6 py-3">Status</th>
                  <th className="px-6 py-3">Login Time</th>
                  <th className="px-6 py-3">Logout Time</th>
                  <th className="px-6 py-3">Work Hours</th>
                  <th className="px-6 py-3">Break (min)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {records.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50">
                    <td className="px-6 py-3 font-medium text-slate-900">{r.date}</td>
                    <td className="px-6 py-3">{r.employee_name} ({r.employee_code})</td>
                    <td className="px-6 py-3">
                      <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-blue-50 text-blue-700">
                        {r.status}
                      </span>
                    </td>
                    <td className="px-6 py-3 text-slate-600">{r.login_time ? new Date(r.login_time).toLocaleTimeString() : '-'}</td>
                    <td className="px-6 py-3 text-slate-600">{r.logout_time ? new Date(r.logout_time).toLocaleTimeString() : '-'}</td>
                    <td className="px-6 py-3 font-medium">{r.total_work_hours}h</td>
                    <td className="px-6 py-3 text-slate-600">{r.total_break_minutes}m</td>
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
