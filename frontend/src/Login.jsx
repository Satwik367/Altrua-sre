import { useState } from 'react';
import { Shield, ArrowRight, Zap } from 'lucide-react';
import { API_BASE } from './config';

export default function Login({ onLogin }) {
  const [email, setEmail] = useState('admin@altrua.local');
  const [password, setPassword] = useState('admin123');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const formData = new URLSearchParams();
      formData.append('username', email);
      formData.append('password', password);

      const res = await fetch(`${API_BASE}/api/v1/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: formData
      });
      
      const data = await res.json();
      
      if (!res.ok) {
        throw new Error(data.detail || "Login failed");
      }
      
      onLogin(data.access_token);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-black flex flex-col items-center justify-center p-4 font-sans text-neutral-200">
      
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <div className="w-12 h-12 bg-white text-black rounded-lg flex items-center justify-center mx-auto mb-4">
            <Zap size={24} />
          </div>
          <h1 className="text-2xl font-semibold text-white tracking-tight">Altrua SRE</h1>
          <p className="text-neutral-500 mt-2 text-sm">Enterprise Observability & AI Remediation</p>
        </div>

        <div className="bg-neutral-950 border border-neutral-800 rounded-xl p-8">
          {error && (
            <div className="bg-red-500/10 border border-red-500/20 text-red-400 p-3 rounded-md text-sm mb-6 text-center">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-neutral-400 uppercase tracking-wider mb-2">Email</label>
              <input 
                type="email" 
                required 
                className="w-full bg-black border border-neutral-800 text-white rounded-md p-3 text-sm focus:border-white focus:outline-none transition-colors placeholder-neutral-600"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="admin@altrua.local"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-neutral-400 uppercase tracking-wider mb-2">Password</label>
              <input 
                type="password" 
                required 
                className="w-full bg-black border border-neutral-800 text-white rounded-md p-3 text-sm focus:border-white focus:outline-none transition-colors"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            <button 
              type="submit" 
              disabled={loading}
              className="w-full bg-white hover:bg-neutral-200 text-black font-semibold py-3 rounded-md flex items-center justify-center gap-2 transition-colors mt-2 disabled:opacity-50 text-sm"
            >
              {loading ? "Authenticating..." : "Sign In"} <ArrowRight size={16} />
            </button>
          </form>
        </div>
        
        <p className="text-center text-xs text-neutral-600 mt-8">
          Altrua SRE Enterprise MVP v1.0
        </p>
      </div>
    </div>
  );
}
