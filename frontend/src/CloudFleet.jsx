import { useState, useEffect } from 'react';
import { Cloud, Key, CheckCircle, Plus, AlertTriangle, Server, ExternalLink } from 'lucide-react';
import { API_BASE } from './config';

export default function CloudFleet({ token }) {
  const [credentials, setCredentials] = useState([]);
  const [servers, setServers] = useState([]);
  const [provider, setProvider] = useState('gcp');
  const [accessKey, setAccessKey] = useState('');
  const [secretKey, setSecretKey] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const fetchData = async () => {
    try {
      const credRes = await fetch(`${API_BASE}/api/v1/cloud/credentials`, {
        headers: { "Authorization": `Bearer ${token}` }
      });
      if (credRes.ok) setCredentials(await credRes.json());
      
      const servRes = await fetch(`${API_BASE}/api/v1/cloud/servers`, {
        headers: { "Authorization": `Bearer ${token}` }
      });
      if (servRes.ok) setServers(await servRes.json());
    } catch (err) {
      console.error("Failed to fetch cloud data", err);
    }
  };

  useEffect(() => {
    fetchData();
  }, [token]);

  const handleAddCredential = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    
    try {
      const res = await fetch(`${API_BASE}/api/v1/cloud/credentials`, {
        method: "POST",
        headers: { 
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify({ provider, access_key: accessKey, secret_key: secretKey })
      });
      
      if (!res.ok) {
        if (res.status === 403) throw new Error("Permission Denied: Admins Only");
        throw new Error("Failed to save credentials");
      }
      
      setAccessKey('');
      setSecretKey('');
      fetchData(); // Refreshes both creds and auto-discovered servers
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 animate-in fade-in max-w-6xl">
      <header className="mb-6">
        <h2 className="text-xl font-semibold text-white tracking-tight flex items-center gap-2">
          <Cloud className="text-blue-500" size={20} /> Infrastructure & Cloud Fleet
        </h2>
        <p className="text-neutral-400 mt-1 text-sm">Connect a Google Cloud account for automatic discovery. Other providers currently add demo servers.</p>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* ADD CREDENTIALS FORM */}
        <div className="bg-neutral-950 border border-neutral-800 rounded-lg p-5 h-fit">
          <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2 border-b border-neutral-800 pb-3">
            <Key size={16} className="text-neutral-500" /> Add Cloud Credentials
          </h3>
          
          {error && (
            <div className="bg-red-500/10 border border-red-500/20 text-red-400 p-3 rounded-md text-xs mb-4 flex items-center gap-2">
              <AlertTriangle size={14} /> {error}
            </div>
          )}

          <form onSubmit={handleAddCredential} className="space-y-4">
            <div>
              <label className="block text-neutral-400 text-xs font-semibold uppercase tracking-wider mb-2">Cloud Provider</label>
              <select 
                className="w-full bg-black border border-neutral-800 text-white rounded-md p-2.5 text-sm focus:border-white focus:outline-none"
                value={provider}
                onChange={(e) => setProvider(e.target.value)}
              >
                <option value="gcp">Google Cloud Platform (GCP) - live discovery</option>
                <option value="aws">Amazon Web Services (AWS) - demo data</option>
                <option value="oci">Oracle Cloud (OCI) - demo data</option>
                <option value="azure">Microsoft Azure - demo data</option>
                <option value="digitalocean">DigitalOcean - demo data</option>
              </select>
              {provider === 'gcp' ? (
                <p className="text-xs text-emerald-500 mt-2 flex items-center gap-1">
                  <CheckCircle size={12} /> Real discovery. Enter the Project ID as the key and paste the service-account JSON as the secret.
                </p>
              ) : (
                <p className="text-xs text-amber-500 mt-2 flex items-center gap-1">
                  <AlertTriangle size={12} /> Not connected to this provider yet: three sample servers are added for demonstration.
                </p>
              )}
            </div>

            <div>
              <label className="block text-neutral-400 text-xs font-semibold uppercase tracking-wider mb-2">{provider === 'gcp' ? 'Project ID' : 'Access Key / Client ID'}</label>
              <input 
                type="text" required placeholder={provider === 'gcp' ? 'my-project-id' : 'AKIAIOSFODNN7EXAMPLE'}
                className="w-full bg-black border border-neutral-800 text-white rounded-md p-2.5 text-sm font-mono focus:border-white focus:outline-none placeholder-neutral-700"
                value={accessKey} onChange={(e) => setAccessKey(e.target.value)}
              />
            </div>

            <div>
              <label className="block text-neutral-400 text-xs font-semibold uppercase tracking-wider mb-2">{provider === 'gcp' ? 'Service-account key (JSON)' : 'Secret Key'}</label>
              <input 
                type="password" required placeholder="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
                className="w-full bg-black border border-neutral-800 text-white rounded-md p-2.5 text-sm font-mono focus:border-white focus:outline-none placeholder-neutral-700"
                value={secretKey} onChange={(e) => setSecretKey(e.target.value)}
              />
            </div>

            <button 
              type="submit" disabled={saving}
              className="w-full bg-white hover:bg-neutral-200 text-black font-semibold py-2.5 rounded-md flex items-center justify-center gap-2 transition-colors disabled:opacity-50 mt-2 text-sm"
            >
              <Plus size={16} /> {saving ? "Saving..." : "Connect Cloud"}
            </button>
          </form>
        </div>

        {/* LIST SERVER & CREDENTIALS */}
        <div className="flex flex-col gap-6">
          <div className="bg-neutral-950 border border-neutral-800 rounded-lg p-5">
            <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2 border-b border-neutral-800 pb-3">
              <Server size={16} className="text-emerald-500" /> Discovered Fleet
            </h3>
            
            {servers.length === 0 ? (
              <div className="text-center py-6 border border-neutral-800 rounded-md bg-black">
                <p className="text-neutral-500 text-xs">No servers discovered. Add credentials to scan.</p>
              </div>
            ) : (
              <div className="space-y-2 max-h-64 overflow-y-auto pr-2">
                {servers.map(server => (
                  <div key={server.id} className="bg-black border border-neutral-800 p-3 rounded-md flex items-center justify-between">
                    <div>
                      <div className="font-mono text-xs text-white flex items-center gap-2">
                        {server.instance_id}
                        <ExternalLink size={12} className="text-neutral-600 hover:text-white cursor-pointer" />
                      </div>
                      <div className="text-[10px] text-neutral-500 mt-0.5">IP: {server.public_ip}</div>
                    </div>
                    <span className={`flex items-center gap-1.5 text-[10px] uppercase font-bold ${String(server.status).toUpperCase() === 'RUNNING' ? 'text-emerald-500' : 'text-neutral-500'}`}>
                      <div className={`w-1.5 h-1.5 rounded-full ${String(server.status).toUpperCase() === 'RUNNING' ? 'bg-emerald-500 animate-pulse' : 'bg-neutral-600'}`}></div> {server.status}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
          
          <div className="bg-neutral-950 border border-neutral-800 rounded-lg p-5">
            <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2 border-b border-neutral-800 pb-3">
              <CheckCircle size={16} className="text-blue-500" /> Connected Accounts
            </h3>
            {credentials.length === 0 ? (
              <p className="text-neutral-600 text-xs italic">No active connections</p>
            ) : (
              <div className="space-y-2">
                {credentials.map(cred => (
                  <div key={cred.id} className="bg-black border border-neutral-800 p-3 rounded-md flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <span className="uppercase text-[10px] font-bold text-white bg-neutral-800 px-2 py-0.5 rounded">{cred.provider}</span>
                      <span className="text-neutral-400 font-mono text-xs">{cred.access_key}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
