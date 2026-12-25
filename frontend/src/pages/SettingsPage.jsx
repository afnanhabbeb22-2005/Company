import React, { useEffect, useState } from 'react';
import { Settings, History } from 'lucide-react';
import api from '../api/client';
import { toISTString } from '../utils/time';
import { SectionHero, Panel } from '../components/Visual';

export default function SettingsPage() {
  const [settings, setSettings] = useState(null);
  const [logs, setLogs] = useState([]);
  const [msg, setMsg] = useState('');

  useEffect(() => {
    api.get('/admin/settings').then((r) => setSettings(r.data));
    api.get('/admin/audit-logs?limit=50').then((r) => setLogs(r.data));
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    await api.put('/admin/settings', settings);
    setMsg('Company settings saved.');
  };

  if (!settings) return <div className="p-8 text-slate-500">Loading settings...</div>;

  return (
    <div className="space-y-8">
      <SectionHero
        title="Company Settings & Audit Logs"
        subtitle="Configure working hours, grace periods, defaults, and review the audit trail"
        variant="settings"
      />

      {msg && <div className="p-3 bg-emerald-50 text-emerald-700 rounded-lg text-sm">{msg}</div>}

      <Panel title="Company Settings" subtitle="Working hours, grace periods, and default targets" icon={Settings} variant="settings">
        <form onSubmit={handleSave} className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Company Name</label>
          <input value={settings.company_name} onChange={(e) => setSettings({ ...settings, company_name: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Work Start Time</label>
          <input type="time" value={settings.work_start_time} onChange={(e) => setSettings({ ...settings, work_start_time: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Work End Time</label>
          <input type="time" value={settings.work_end_time} onChange={(e) => setSettings({ ...settings, work_end_time: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Grace Period (minutes)</label>
          <input type="number" value={settings.grace_period_minutes} onChange={(e) => setSettings({ ...settings, grace_period_minutes: Number(e.target.value) })} className="w-full px-3 py-2 border rounded-lg text-sm" />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Default Daily Target</label>
          <input type="number" value={settings.default_daily_target} onChange={(e) => setSettings({ ...settings, default_daily_target: Number(e.target.value) })} className="w-full px-3 py-2 border rounded-lg text-sm" />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Permitted Break (minutes)</label>
          <input type="number" value={settings.permitted_break_minutes} onChange={(e) => setSettings({ ...settings, permitted_break_minutes: Number(e.target.value) })} className="w-full px-3 py-2 border rounded-lg text-sm" />
        </div>
        <div className="md:col-span-3 flex justify-end">
          <button type="submit" className="px-5 py-2 bg-blue-600 text-white font-semibold rounded-lg text-sm cursor-pointer">
            Save Settings
          </button>
        </div>
      </form>
      </Panel>

      <Panel title="Recent Audit Logs" subtitle="Latest system and access events" icon={History} variant="analytics">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-600 border-b">
              <tr>
                <th className="px-4 py-2.5">Timestamp</th>
                <th className="px-4 py-2.5">Action</th>
                <th className="px-4 py-2.5">Entity</th>
                <th className="px-4 py-2.5">IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-2.5 text-slate-500">{toISTString(l.created_at)}</td>
                  <td className="px-4 py-2.5 font-semibold text-slate-800">{l.action}</td>
                  <td className="px-4 py-2.5 text-slate-600">{l.entity_type} #{l.entity_id}</td>
                  <td className="px-4 py-2.5 text-slate-500">{l.ip_address || '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  );
}
