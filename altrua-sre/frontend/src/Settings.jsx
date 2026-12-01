import { useState, useEffect } from 'react';
import { Settings as SettingsIcon, User, Shield, Bell, Save, CheckCircle } from 'lucide-react';

export default function Settings({ token }) {
  const [activeTab, setActiveTab] = useState('profile');
  const [profile, setProfile] = useState({ full_name: '', email: '' });
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    fetch('http://localhost:8000/api/v1/users/me', {
      headers: { "Authorization": `Bearer ${token}` }
    })
    .then(res => res.json())
    .then(data => {
      if (data && data.email) {
        setProfile({ full_name: data.full_name, email: data.email });
      }
    })
    .catch(err => console.error("Failed to fetch profile", err));
  }, [token]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    
    try {
      const res = await fetch('http://localhost:8000/api/v1/users/me', {
        method: 'PUT',
        headers: { 
          "Authorization": `Bearer ${token}`,
          "Content-Type": "application/json"
        },
        body: JSON.stringify(profile)
      });
      
      if (res.ok) {
        setSaved(true);
        setTimeout(() => setSaved(false), 3000);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setSaving(false);
    }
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
                <p className="text-xs text-neutral-500 mt-2">Contact IT support to change your enterprise email address.</p>
              </div>

              <div className="pt-4 flex items-center gap-4">
                <button 
                  type="submit" 
                  disabled={saving}
                  className="bg-white hover:bg-neutral-200 text-black font-semibold py-2 px-6 rounded-md flex items-center gap-2 transition-colors disabled:opacity-50 text-sm"
                >
                  <Save size={16} /> {saving ? "Saving..." : "Save Changes"}
                </button>
                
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
              <p className="text-neutral-400 text-xs">Enhance your account security by enabling two-factor authentication.</p>
              <button className="bg-neutral-900 hover:bg-neutral-800 text-white font-semibold py-2 px-6 rounded-md transition-colors border border-neutral-700 text-sm">
                Enable 2FA
              </button>
            </div>
          )}

          {activeTab === 'notifications' && (
            <div className="space-y-6 max-w-lg">
              <h3 className="text-sm font-semibold text-white mb-6 border-b border-neutral-800 pb-3">Alert Routing</h3>
              
              <label className="flex items-center gap-3 cursor-pointer">
                <input type="checkbox" defaultChecked className="w-4 h-4 rounded border-neutral-700 text-white focus:ring-white focus:ring-offset-black bg-black" />
                <span className="text-neutral-300 text-sm">Email me when a P1 Incident occurs</span>
              </label>
              
              <label className="flex items-center gap-3 cursor-pointer">
                <input type="checkbox" defaultChecked className="w-4 h-4 rounded border-neutral-700 text-white focus:ring-white focus:ring-offset-black bg-black" />
                <span className="text-neutral-300 text-sm">Email me when an AI Playbook requires approval</span>
              </label>

              <div className="pt-4">
                <button className="bg-white hover:bg-neutral-200 text-black font-semibold py-2 px-6 rounded-md flex items-center gap-2 transition-colors text-sm">
                  <Save size={16} /> Update Preferences
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
