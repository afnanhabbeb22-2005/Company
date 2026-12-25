import React, { useEffect, useState } from 'react';
import { Download, FileBarChart } from 'lucide-react';
import api from '../api/client';
import { SectionHero, Panel } from '../components/Visual';

export default function ReportsPage() {
  const [rows, setRows] = useState([]);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const loadReports = () => {
    api.get('/reports/summary', {
      params: { start_date: startDate || undefined, end_date: endDate || undefined },
    }).then((res) => setRows(res.data));
  };

  useEffect(() => {
    loadReports();
  }, [startDate, endDate]);

  const downloadFile = async (type) => {
    const res = await api.get(`/reports/export/${type}`, {
      params: { start_date: startDate || undefined, end_date: endDate || undefined },
      responseType: 'blob',
    });
    const ext = type === 'excel' ? 'xlsx' : type;
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `workforce_report.${ext}`);
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  return (
    <div className="space-y-6">
      <SectionHero
        title="Reports & Exports"
        subtitle="Download attendance and productivity reports as CSV, Excel, or PDF"
        variant="reports"
      >
        <div className="flex flex-wrap gap-2">
          <button onClick={() => downloadFile('csv')} className="flex items-center gap-1.5 px-3 py-2 bg-slate-800 text-white rounded-lg text-xs font-semibold cursor-pointer hover:bg-slate-900 transition-colors">
            <Download className="w-3.5 h-3.5" /> CSV
          </button>
          <button onClick={() => downloadFile('excel')} className="flex items-center gap-1.5 px-3 py-2 bg-emerald-600 text-white rounded-lg text-xs font-semibold cursor-pointer hover:bg-emerald-700 transition-colors">
            <Download className="w-3.5 h-3.5" /> Excel (.xlsx)
          </button>
          <button onClick={() => downloadFile('pdf')} className="flex items-center gap-1.5 px-3 py-2 bg-red-600 text-white rounded-lg text-xs font-semibold cursor-pointer hover:bg-red-700 transition-colors">
            <Download className="w-3.5 h-3.5" /> PDF
          </button>
        </div>
      </SectionHero>

      <div className="flex flex-wrap gap-3">
        <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} className="px-3 py-2 bg-white border rounded-lg text-sm" />
        <input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} className="px-3 py-2 bg-white border rounded-lg text-sm" />
      </div>

      <Panel title="Report Data" subtitle="Attendance and productivity rows for the selected range" icon={FileBarChart} variant="reports">
        {rows.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">No report data available.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Employee</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Hours</th>
                  <th className="px-4 py-3">Images / Target</th>
                  <th className="px-4 py-3">Achievement</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map((r, i) => (
                  <tr key={i} className="hover:bg-slate-50">
                    <td className="px-4 py-3">{r.date}</td>
                    <td className="px-4 py-3 font-medium">{r.employee_name} ({r.employee_code})</td>
                    <td className="px-4 py-3">{r.status}</td>
                    <td className="px-4 py-3">{r.work_hours}h</td>
                    <td className="px-4 py-3">{r.completed_images.toLocaleString()} / {r.daily_target.toLocaleString()}</td>
                    <td className="px-4 py-3 font-semibold text-blue-600">{r.achievement_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </div>
  );
}
