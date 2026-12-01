import { useState } from 'react';
import { Activity, Skull, Cpu, HardDrive, Network, AlertTriangle, Terminal } from 'lucide-react';
import { API_BASE } from './config';

export default function Chaos({ token }) {
  const [injecting, setInjecting] = useState(null);
  const [logs, setLogs] = useState([]);

  const stamp = () => `[${new Date().toLocaleTimeString()}]`;

  const handleInject = async (faultType, label) => {
    setInjecting(faultType);
    setLogs(prev => [...prev, `${stamp()} REQUEST: ${label}`]);

    try {
      const res = await fetch(`${API_BASE}/api/v1/incidents/chaos?fault_type=${faultType}`, {
        method: "POST",
        headers: { "Authorization": `Bearer ${token}` }
      });
      const data = await res.json();

      if (!res.ok) {
        setLogs(prev => [...prev, `${stamp()} ERROR: ${data.detail || 'The fault could not be injected.'}`]);
        setInjecting(null);
        return;
      }

      // Everything below is what the backend really did
      setLogs(prev => [
        ...prev,
        `${stamp()} ALERT CREATED: ${data.alert_name} (${data.severity}) for ${data.server?.instance_id || 'server'} ${data.server?.public_ip ? '(' + data.server.public_ip + ')' : ''}`,
        `${stamp()} Test alert sent to the AI pipeline: runbook search, LLM, safety check.`,
        `${stamp()} SUCCESS: incident opened. Review it in the Incidents tab.`,
      ]);
      setInjecting(null);
    } catch(err) {
      setLogs(prev => [...prev, `${stamp()} ERROR: Network error.`]);
      setInjecting(null);
    }
  };

  return (
    <div className="space-y-8 animate-in fade-in duration-500 max-w-5xl">
      <header>
        <h2 className="text-xl font-semibold text-white tracking-tight flex items-center gap-2">
          <Skull className="text-red-500" /> Chaos Injector Suite
        </h2>
        <p className="text-neutral-400 mt-1 text-sm">Create test alerts for your managed fleet to exercise diagnosis and remediation. The alerts are synthetic test data unless real load is enabled on the backend (CHAOS_REAL).</p>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        
        {/* Faults Panel */}
        <div className="space-y-4">
          <div className="bg-neutral-950 border border-red-900/30 rounded-lg p-5 flex items-start justify-between">
            <div className="flex gap-4">
              <div className="mt-1 p-2 bg-red-500/20 text-red-500 rounded-md">
                <Skull size={20} />
              </div>
              <div>
                <h4 className="text-white font-medium text-sm">Total Node Crash (Data Center Failure)</h4>
                <p className="text-neutral-500 text-xs mt-1 max-w-xs">Test alert for a node that stopped answering. When approved, a real replacement instance is created in GCP.</p>
              </div>
            </div>
            <button 
              onClick={() => handleInject('node_crash', 'Total Node Crash')}
              disabled={injecting !== null}
              className="bg-neutral-900 border border-red-900/50 hover:bg-red-900/80 hover:border-red-500/50 text-red-400 hover:text-white text-xs font-semibold px-4 py-2 rounded-md transition-colors disabled:opacity-50"
            >
              {injecting === 'node_crash' ? "Injecting..." : "Inject Fault"}
            </button>
          </div>

          <div className="bg-neutral-950 border border-neutral-800 rounded-lg p-5 flex items-start justify-between">
            <div className="flex gap-4">
              <div className="mt-1 p-2 bg-red-500/10 text-red-500 rounded-md">
                <Cpu size={20} />
              </div>
              <div>
                <h4 className="text-white font-medium text-sm">Simulate CPU Spike (100%)</h4>
                <p className="text-neutral-500 text-xs mt-1 max-w-xs">Test alert for CPU usage above 95%. With CHAOS_REAL enabled, stress-ng loads the server for 120 seconds.</p>
              </div>
            </div>
            <button 
              onClick={() => handleInject('cpu', 'CPU Spike 100%')}
              disabled={injecting !== null}
              className="bg-neutral-900 border border-neutral-700 hover:bg-neutral-800 text-white text-xs font-semibold px-4 py-2 rounded-md transition-colors disabled:opacity-50"
            >
              {injecting === 'cpu' ? "Injecting..." : "Inject Fault"}
            </button>
          </div>

          <div className="bg-neutral-950 border border-neutral-800 rounded-lg p-5 flex items-start justify-between">
            <div className="flex gap-4">
              <div className="mt-1 p-2 bg-orange-500/10 text-orange-500 rounded-md">
                <HardDrive size={20} />
              </div>
              <div>
                <h4 className="text-white font-medium text-sm">Memory Leak (OOM)</h4>
                <p className="text-neutral-500 text-xs mt-1 max-w-xs">Test alert for memory usage above 95% with OOM-killer log lines.</p>
              </div>
            </div>
            <button 
              onClick={() => handleInject('mem', 'Memory Leak')}
              disabled={injecting !== null}
              className="bg-neutral-900 border border-neutral-700 hover:bg-neutral-800 text-white text-xs font-semibold px-4 py-2 rounded-md transition-colors disabled:opacity-50"
            >
              {injecting === 'mem' ? "Injecting..." : "Inject Fault"}
            </button>
          </div>

          <div className="bg-neutral-950 border border-neutral-800 rounded-lg p-5 flex items-start justify-between">
            <div className="flex gap-4">
              <div className="mt-1 p-2 bg-blue-500/10 text-blue-500 rounded-md">
                <Network size={20} />
              </div>
              <div>
                <h4 className="text-white font-medium text-sm">Network Latency (500ms)</h4>
                <p className="text-neutral-500 text-xs mt-1 max-w-xs">Test alert for p99 latency above 2 s. With CHAOS_REAL enabled, tc adds 500 ms of delay.</p>
              </div>
            </div>
            <button 
              onClick={() => handleInject('net', 'Network Latency')}
              disabled={injecting !== null}
              className="bg-neutral-900 border border-neutral-700 hover:bg-neutral-800 text-white text-xs font-semibold px-4 py-2 rounded-md transition-colors disabled:opacity-50"
            >
              {injecting === 'net' ? "Injecting..." : "Inject Fault"}
            </button>
          </div>
        </div>

        {/* Execution Logs */}
        <div className="bg-black border border-neutral-800 rounded-lg flex flex-col overflow-hidden">
          <div className="border-b border-neutral-800 bg-neutral-950 px-4 py-3 flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-semibold text-neutral-400">
              <Terminal size={14} /> Chaos Engineering Log
            </div>
            <div className="flex gap-1.5">
              <div className="w-2.5 h-2.5 rounded-full bg-neutral-700"></div>
              <div className="w-2.5 h-2.5 rounded-full bg-neutral-700"></div>
              <div className="w-2.5 h-2.5 rounded-full bg-neutral-700"></div>
            </div>
          </div>
          <div className="p-4 flex-1 font-mono text-xs text-neutral-300 space-y-2 h-[300px] overflow-y-auto">
            {logs.length === 0 ? (
              <span className="text-neutral-600 italic">No faults injected yet. Waiting for command...</span>
            ) : (
              logs.map((log, i) => (
                <div key={i} className={`${log.includes('ERROR') ? 'text-red-400' : log.includes('ALERT') ? 'text-amber-400' : log.includes('SUCCESS') ? 'text-emerald-400 font-bold' : 'text-neutral-400'}`}>
                  {log}
                </div>
              ))
            )}
            {injecting && (
              <div className="text-neutral-500 animate-pulse">_</div>
            )}
          </div>
        </div>
        
      </div>
      
      {logs.some(l => l.includes('SUCCESS')) && !injecting && (
        <div className="bg-blue-500/10 border border-blue-500/20 rounded-lg p-4 flex items-center gap-3">
          <AlertTriangle size={18} className="text-blue-400" />
          <p className="text-sm text-blue-200">
            Test alert created. Open the <strong>Incidents</strong> tab to see the analysis and the proposed playbook.
          </p>
        </div>
      )}
    </div>
  );
}
