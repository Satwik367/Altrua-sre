import { useState, useEffect } from 'react';
import Login from './Login';
import CloudFleet from './CloudFleet';
import IamRoles from './IamRoles';
import Settings from './Settings';
import Incidents from './Incidents';
import { API_BASE } from './config';
import Chaos from './Chaos';
import Observability from './Observability';
import { LogOut, LayoutGrid, Terminal, Shield, Settings as SettingsIcon, AlertCircle, Zap, Activity, Lock } from 'lucide-react';

function Dashboard({ onLogout, token }) {
  const [activeTab, setActiveTab] = useState('incidents');
  const [stats, setStats] = useState({ nodes: 0, incidents: 0, resolved: 0 });
  const [showLocked, setShowLocked] = useState(false);
  
  // Hardcoded to false for Review 2 (Copilot only)
  const isAutonomous = false;

  useEffect(() => {
    if (activeTab === 'overview' || activeTab === 'incidents') {
      fetch(`${API_BASE}/api/v1/cloud/servers`, {
        headers: { "Authorization": `Bearer ${token}` }
      })
      .then(res => res.json())
      .then(data => setStats(s => ({ ...s, nodes: data.length })))
      .catch(err => console.error(err));
      
      fetch(`${API_BASE}/api/v1/incidents`, {
        headers: { "Authorization": `Bearer ${token}` }
      })
      .then(res => res.json())
      .then(data => {
        const active = data.filter(i => i.status === 'open').length;
        const resolved = data.filter(i => i.status === 'resolved').length;
        setStats(s => ({ ...s, incidents: active, resolved: resolved }));
      })
      .catch(err => console.error(err));
    }
  }, [activeTab, token]);

  const navClass = (tabId) => 
    `text-sm font-medium transition-colors px-1 py-4 border-b-2 ${
      activeTab === tabId 
        ? "border-white text-white" 
        : "border-transparent text-neutral-400 hover:text-white"
    }`;

  const handleToggleClick = () => {
    setShowLocked(true);
    setTimeout(() => setShowLocked(false), 3000);
  };

  return (
    <div className="min-h-screen bg-black text-neutral-200 font-sans">
      {/* Vercel Style Top Navigation */}
      <nav className="border-b border-neutral-800 bg-black sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16 items-center">
            
            {/* Left: Logo & Breadcrumb */}
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 bg-white text-black rounded-md flex items-center justify-center font-bold">
                  <Zap size={18} />
                </div>
                <span className="font-semibold text-white tracking-tight">Altrua SRE</span>
              </div>
              <span className="text-neutral-700 text-lg">/</span>
              <span className="text-sm font-medium bg-neutral-900 px-2 py-1 rounded text-neutral-300 border border-neutral-800">
                Enterprise Prod
              </span>
            </div>

            {/* Right: Autonomy Teaser Toggle & Profile */}
            <div className="flex items-center gap-6">
              <div className="relative">
                <div 
                  className="flex items-center gap-3 bg-neutral-900 border border-neutral-800 rounded-full px-3 py-1.5 cursor-pointer hover:border-neutral-700 transition-colors" 
                  onClick={handleToggleClick}
                >
                  <span className="text-xs font-semibold text-white">Copilot</span>
                  
                  <button className="w-10 h-5 rounded-full relative bg-neutral-700 cursor-not-allowed">
                    <div className="w-3.5 h-3.5 bg-white rounded-full absolute top-[3px] left-[3px]" />
                  </button>
                  
                  <span className="text-xs font-semibold text-neutral-500 flex items-center gap-1">
                    <Lock size={10} /> Autonomous
                  </span>
                </div>

                {showLocked && (
                  <div className="absolute top-full right-0 mt-2 w-56 bg-neutral-800 border border-neutral-700 rounded-md shadow-2xl p-3 z-50 animate-in fade-in slide-in-from-top-2">
                    <div className="flex items-start gap-2">
                      <Lock size={14} className="text-blue-400 mt-0.5 flex-shrink-0" />
                      <div>
                        <p className="text-xs font-semibold text-white">Coming in Phase 3</p>
                        <p className="text-[10px] text-neutral-400 mt-1">Full Autonomous Agent execution is currently locked. Demonstrating Copilot Mode for Review 2.</p>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              <div className="h-5 w-px bg-neutral-800"></div>
              
              <button onClick={onLogout} className="text-neutral-400 hover:text-white transition-colors" title="Sign Out">
                <LogOut size={18} />
              </button>
            </div>
          </div>
        </div>
        
        {/* Sub-Navigation Tabs */}
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex gap-8 overflow-x-auto">
          <button onClick={() => setActiveTab('overview')} className={navClass('overview')}>Overview</button>
          <button onClick={() => setActiveTab('observability')} className={navClass('observability')}>Observability</button>
          <button onClick={() => setActiveTab('incidents')} className={navClass('incidents')}>Incidents & Audits</button>
          <button onClick={() => setActiveTab('chaos')} className={navClass('chaos')}>Chaos Injector</button>
          <button onClick={() => setActiveTab('cloud')} className={navClass('cloud')}>Infrastructure</button>
          <button onClick={() => setActiveTab('iam')} className={navClass('iam')}>IAM & Security</button>
          <button onClick={() => setActiveTab('settings')} className={navClass('settings')}>Settings</button>
        </div>
      </nav>

      {/* Main Content Area */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
        
        {activeTab === 'overview' && (
          <div className="space-y-6 animate-in fade-in duration-500">
            <h2 className="text-xl font-semibold text-white tracking-tight">System Overview</h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-neutral-950 border border-neutral-800 p-6 rounded-lg">
                <h3 className="text-neutral-400 text-xs font-medium uppercase tracking-wider mb-2">Total Managed Nodes</h3>
                <p className="text-3xl font-semibold text-white">{stats.nodes}</p>
              </div>
              <div className="bg-neutral-950 border border-neutral-800 p-6 rounded-lg">
                <h3 className="text-neutral-400 text-xs font-medium uppercase tracking-wider mb-2">Active Incidents</h3>
                <p className="text-3xl font-semibold text-amber-500">{stats.incidents}</p>
              </div>
              <div className="bg-neutral-950 border border-neutral-800 p-6 rounded-lg">
                <h3 className="text-neutral-400 text-xs font-medium uppercase tracking-wider mb-2">Incidents Resolved</h3>
                <p className="text-3xl font-semibold text-emerald-500">{stats.resolved}</p>
              </div>
            </div>
            
            <div className="bg-neutral-950 border border-neutral-800 rounded-lg p-8 text-center mt-8">
              <Activity size={32} className="mx-auto text-neutral-600 mb-4" />
              <h3 className="text-lg font-semibold text-white mb-2">System Telemetry Active</h3>
              <p className="text-neutral-500 text-sm">Navigate to the Observability tab to view live Prometheus and Grafana metrics.</p>
            </div>
          </div>
        )}

        {activeTab === 'observability' && <Observability />}
        {activeTab === 'incidents' && <Incidents token={token} isAutonomous={isAutonomous} />}
        {activeTab === 'cloud' && <CloudFleet token={token} />}
        {activeTab === 'iam' && <IamRoles token={token} />}
        {activeTab === 'settings' && <Settings token={token} />}
        {activeTab === 'chaos' && <Chaos token={token} />}
      </main>
    </div>
  );
}

export default function App() {
  const [token, setToken] = useState(localStorage.getItem('token'));

  const handleLogin = (newToken) => {
    localStorage.setItem('token', newToken);
    setToken(newToken);
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setToken(null);
  };

  if (!token) {
    return <Login onLogin={handleLogin} />;
  }

  return <Dashboard onLogout={handleLogout} token={token} />;
}
