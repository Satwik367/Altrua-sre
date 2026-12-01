import { useState, useEffect } from 'react';
import { Users, Shield, Plus, Trash2, ShieldAlert } from 'lucide-react';
import { API_BASE } from './config';

export default function IamRoles({ token }) {
  const [users, setUsers] = useState([]);
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('operator');
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const fetchUsers = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/v1/users`, {
        headers: { "Authorization": `Bearer ${token}` }
      });
      if (res.ok) setUsers(await res.json());
      else setError("Insufficient permissions to view IAM Roles.");
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, [token]);

  const handleAddUser = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    
    try {
      const res = await fetch(`${API_BASE}/api/v1/users`, {
        method: "POST",
        headers: { 
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify({ email, password, full_name: fullName, role })
      });
      
      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail || "Failed to create user");
      }
      
      setEmail('');
      setFullName('');
      setPassword('');
      fetchUsers();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (userId) => {
    if (!confirm("Are you sure you want to revoke this user's access?")) return;
    
    try {
      const res = await fetch(`${API_BASE}/api/v1/users/${userId}`, {
        method: "DELETE",
        headers: { "Authorization": `Bearer ${token}` }
      });
      if (!res.ok) throw new Error("Failed to delete user");
      fetchUsers();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6 animate-in fade-in max-w-6xl">
      <header className="mb-6">
        <h2 className="text-xl font-semibold text-white tracking-tight flex items-center gap-2">
          <Users className="text-blue-500" size={20} /> Identity & Access Management
        </h2>
        <p className="text-neutral-400 mt-1 text-sm">Manage user roles and permissions across your enterprise fleet.</p>
      </header>

      {error && (
        <div className="bg-red-500/10 border border-red-500/20 text-red-400 p-3 rounded-md flex items-center gap-2 text-sm">
          <ShieldAlert size={16} /> {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* ADD USER FORM */}
        <div className="bg-neutral-950 border border-neutral-800 rounded-lg p-5 lg:col-span-1 h-fit">
          <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2 border-b border-neutral-800 pb-3">
            <Plus size={16} className="text-neutral-500" /> Provision New User
          </h3>

          <form onSubmit={handleAddUser} className="space-y-4">
            <div>
              <label className="block text-neutral-400 text-xs font-semibold uppercase tracking-wider mb-2">Full Name</label>
              <input 
                type="text" required placeholder="Jane Doe"
                className="w-full bg-black border border-neutral-800 text-white rounded-md p-2.5 text-sm focus:border-white focus:outline-none placeholder-neutral-700"
                value={fullName} onChange={(e) => setFullName(e.target.value)}
              />
            </div>
            
            <div>
              <label className="block text-neutral-400 text-xs font-semibold uppercase tracking-wider mb-2">Email Address</label>
              <input 
                type="email" required placeholder="jane@altrua.local"
                className="w-full bg-black border border-neutral-800 text-white rounded-md p-2.5 text-sm focus:border-white focus:outline-none placeholder-neutral-700"
                value={email} onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div>
              <label className="block text-neutral-400 text-xs font-semibold uppercase tracking-wider mb-2">Temporary Password</label>
              <input 
                type="password" required placeholder="••••••••"
                className="w-full bg-black border border-neutral-800 text-white rounded-md p-2.5 text-sm focus:border-white focus:outline-none placeholder-neutral-700"
                value={password} onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            <div>
              <label className="block text-neutral-400 text-xs font-semibold uppercase tracking-wider mb-2">IAM Role</label>
              <select 
                className="w-full bg-black border border-neutral-800 text-white rounded-md p-2.5 text-sm focus:border-white focus:outline-none"
                value={role} onChange={(e) => setRole(e.target.value)}
              >
                <option value="admin">Administrator (Full Access)</option>
                <option value="operator">Operator (Execution Only)</option>
                <option value="viewer">Viewer (Read Only)</option>
              </select>
            </div>

            <button 
              type="submit" disabled={saving}
              className="w-full bg-white hover:bg-neutral-200 text-black font-semibold py-2.5 rounded-md flex items-center justify-center gap-2 mt-4 text-sm transition-colors disabled:opacity-50"
            >
              <Shield size={16} /> {saving ? "Provisioning..." : "Provision User"}
            </button>
          </form>
        </div>

        {/* LIST USERS */}
        <div className="bg-neutral-950 border border-neutral-800 rounded-lg p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2 border-b border-neutral-800 pb-3">
            <Shield size={16} className="text-emerald-500" /> Active Personnel
          </h3>
          
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-neutral-800 text-[10px] uppercase tracking-widest text-neutral-500">
                  <th className="py-2 px-3 font-semibold">User</th>
                  <th className="py-2 px-3 font-semibold">Role</th>
                  <th className="py-2 px-3 font-semibold">Status</th>
                  <th className="py-2 px-3 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map(u => (
                  <tr key={u.id} className="border-b border-neutral-800/50 hover:bg-neutral-900 transition-colors">
                    <td className="py-3 px-3">
                      <div className="text-sm font-medium text-white">{u.full_name}</div>
                      <div className="text-xs text-neutral-500">{u.email}</div>
                    </td>
                    <td className="py-3 px-3">
                      <span className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-widest border
                        ${u.role === 'admin' ? 'bg-neutral-900 border-neutral-700 text-white' : 
                          u.role === 'operator' ? 'bg-neutral-900 border-neutral-800 text-neutral-300' : 
                          'bg-black border-neutral-800 text-neutral-500'}`}>
                        {u.role}
                      </span>
                    </td>
                    <td className="py-3 px-3">
                      <span className="flex items-center gap-1.5 text-[10px] uppercase font-bold text-emerald-500">
                        <div className="w-1.5 h-1.5 bg-emerald-500 rounded-full"></div> Active
                      </span>
                    </td>
                    <td className="py-3 px-3 text-right">
                      <button 
                        onClick={() => handleDelete(u.id)}
                        className="text-neutral-500 hover:text-red-400 transition-colors p-1.5"
                        title="Revoke Access"
                      >
                        <Trash2 size={16} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
