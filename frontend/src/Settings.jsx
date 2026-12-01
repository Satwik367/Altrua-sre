import { useState, useEffect } from 'react';
import { Settings as SettingsIcon, User, Shield, Bell, Save, CheckCircle } from 'lucide-react';
import { API_BASE } from './config';

export default function Settings({ token }) {
  const [activeTab, setActiveTab] = useState('profile');
  const [profile, setProfile] = useState({ full_name: '', email: '' });
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const [error, setError] = useState('');

  // Load the signed-in user's real profile
  useEffect(() => {
    fetch(`${API_BASE}/api/v1/users/me`, { headers: { "Authorization": `Bearer ${token}` } })
      .then(res => res.ok ? res.json() : Promise.reject())
      .then(data => setProfile({ full_name: data.full_name || '', email: data.email, role: data.role }))
      .catch(() => setError('Could not load your profile'));
  }, [token]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    setError('');
    try {
      const res = await fetch(`${API_BASE}/api/v1/users/me`, {
        method: "PATCH",
        headers: { "Authorization": `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ full_name: profile.full_name })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Could not save');
      setProfile(p => ({ ...p, full_name: data.full_name }));
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (err) {
      setError(err.message);
    }
    setSaving(false);
  };

  return (
    <div className="space-y-6 animate-in fade-in max-w-6xl">
      <header className="mb-6">
        <h2 className="text-xl font-semibold text-white tracking-tight flex items-center gap-2">
          <SettingsIcon className="text-neutral-400" size={20} /> Platform Settings
        </h2>
        <p className="text-neutral-400 mt-1 text-sm">Configure your enterprise environment and preferences.</p>
      </header>

      <div className="flex flex-col md:flex-row gap-8">
        {/* Settings Navigation */}
        <div className="w-full md:w-56 space-y-1">
          <button 
            onClick={() => setActiveTab('profile')}
            className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-md text-sm font-medium transition-colors ${
              activeTab === 'profile' ? 'bg-neutral-900 text-white' : 'text-neutral-400 hover:text-white hover:bg-neutral-900/50'
            }`}
          >
            <User size={16} /> My Profile
          </button>
          <button 
            onClick={() => setActiveTab('security')}
            className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-md text-sm font-medium transition-colors ${
              activeTab === 'security' ? 'bg-neutral-900 text-white' : 'text-neutral-400 hover:text-white hover:bg-neutral-900/50'
            }`}
          >
            <Shield size={16} /> Security
          </button>
          <button 
            onClick={() => setActiveTab('notifications')}
            className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-md text-sm font-medium transition-colors ${
              activeTab === 'notifications' ? 'bg-neutral-900 text-white' : 'text-neutral-400 hover:text-white hover:bg-neutral-900/50'
            }`}
          >
            <Bell size={16} /> Notifications
          </button>
        </div>

        {/* Settings Content */}
        <div className="flex-1 bg-neutral-950 border border-neutral-800 rounded-lg p-6 h-fit">
          {activeTab === 'profile' && (
            <form onSubmit={handleSave} className="space-y-6 max-w-lg">
              <h3 className="text-sm font-semibold text-white mb-6 border-b border-neutral-800 pb-3">Profile Information</h3>
              
              <div>
                <label className="block text-neutral-400 text-xs font-semibold uppercase tracking-wider mb-2">Full Name</label>
                <input 
                  type="text" 
                  className="w-full bg-black border border-neutral-800 text-white rounded-md p-2.5 text-sm focus:border-white focus:outline-none"
                  value={profile.full_name}
                  onChange={(e) => setProfile({...profile, full_name: e.target.value})}
                />
              </div>
              
              <div>
                <label className="block text-neutral-400 text-xs font-semibold uppercase tracking-wider mb-2">Email Address</label>
                <input 
                  type="email" disabled
                  className="w-full bg-neutral-900 border border-neutral-800 text-neutral-500 rounded-md p-2.5 text-sm cursor-not-allowed"
                  value={profile.email}
                />
                <p className="text-xs text-neutral-500 mt-2">Role: {profile.role || 'unknown'}. The email address is your login name and cannot be changed here.</p>
              </div>

              <div className="pt-4 flex items-center gap-4">
                <button 
                  type="submit" 
                  disabled={saving}
                  className="bg-white hover:bg-neutral-200 text-black font-semibold py-2 px-6 rounded-md flex items-center gap-2 transition-colors disabled:opacity-50 text-sm"
                >
                  <Save size={16} /> {saving ? "Saving..." : "Save Changes"}
                </button>
                
                {error && <span className="text-red-400 text-xs font-medium">{error}</span>}
                {saved && (
                  <span className="flex items-center gap-2 text-emerald-500 text-xs font-medium">
                    <CheckCircle size={14} /> Saved Successfully
                  </span>
                )}
              </div>
            </form>
          )}

          {activeTab === 'security' && (
            <div className="space-y-6 max-w-lg">
              <h3 className="text-sm font-semibold text-white mb-6 border-b border-neutral-800 pb-3">Two-Factor Authentication (2FA)</h3>
              <p className="text-neutral-400 text-xs">Two-factor authentication is planned for a later phase and is not available yet.</p>
              <button disabled className="bg-neutral-900 text-neutral-500 font-semibold py-2 px-6 rounded-md border border-neutral-800 text-sm cursor-not-allowed">
                Enable 2FA (coming later)
              </button>
            </div>
          )}

          {activeTab === 'notifications' && (
            <div className="space-y-6 max-w-lg">
              <h3 className="text-sm font-semibold text-white mb-6 border-b border-neutral-800 pb-3">Alert Routing</h3>
              <p className="text-neutral-400 text-xs">Email notifications are planned for a later phase. These options are shown as a preview and are not saved.</p>
              
              <label className="flex items-center gap-3 cursor-pointer">
                <input type="checkbox" disabled className="w-4 h-4 rounded border-neutral-700 bg-black" />
                <span className="text-neutral-500 text-sm">Email me when a P1 Incident occurs</span>
              </label>
              
              <label className="flex items-center gap-3 cursor-pointer">
                <input type="checkbox" disabled className="w-4 h-4 rounded border-neutral-700 bg-black" />
                <span className="text-neutral-500 text-sm">Email me when an AI Playbook requires approval</span>
              </label>

              <div className="pt-4">
                <button disabled className="bg-neutral-900 text-neutral-500 font-semibold py-2 px-6 rounded-md flex items-center gap-2 border border-neutral-800 text-sm cursor-not-allowed">
                  <Save size={16} /> Update Preferences (coming later)
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
