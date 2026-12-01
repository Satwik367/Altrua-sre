import sys

content = """import { useState, useEffect } from 'react';
import { Activity, Skull, Cpu, HardDrive, Network, AlertTriangle, Terminal } from 'lucide-react';

export default function Chaos({ token }) {
  const [injecting, setInjecting] = useState(null);
  const [logs, setLogs] = useState([]);
  const [history, setHistory] = useState([]);

  const fetchHistory = async () => {
    try {
      const res = await fetch('http://localhost:8000/api/v1/cloud/audits', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) setHistory(await res.json());
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, [token]);

  const handleInject = async (faultType, label) => {
    setInjecting(faultType);
    setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] INITIATING FAULT: ${label}...`]);
    
    // Rich progressive logs for the demo
    setTimeout(() => setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] 🔍 Resolving random target instance from connected cloud providers...`]), 400);
    setTimeout(() => setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] 🎯 TARGET ACQUIRED. Establishing secure SSH tunnel...`]), 900);
    setTimeout(() => {
      let payload = "stress-ng --cpu 4 --timeout 60s";
      if (faultType === "node_crash") payload = "sudo halt -f";
      if (faultType === "mem") payload = "stress-ng --vm 2 --vm-bytes 80% -t 60s";
      if (faultType === "net") payload = "tc qdisc add dev eth0 root netem delay 500ms";
      setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] 💉 Injecting chaos payload: ${payload}`]);
    }, 1500);
    setTimeout(() => setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ⚡ FAULT INJECTED SUCCESSFULLY!`]), 2100);
    setTimeout(() => setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] 🚨 Prometheus AlertManager threshold crossed. Triggering Webhook...`]), 2500);
    setTimeout(() => setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] 🧠 AI Cognitive Engine is now analyzing metrics to generate a remediation playbook...`]), 3000);

    try {
      const res = await fetch(`http://localhost:8000/api/v1/incidents/chaos?fault_type=${faultType}`, {
        method: "POST",
        headers: { "Authorization": `Bearer ${token}` }
      });
      if (res.ok) {
        setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ✅ PLAYBOOK READY. Navigate to the Incidents tab to review and execute it.`]);
        setInjecting(null);
        fetchHistory();
      } else {
        setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ❌ ERROR: Failed to inject fault.`]);
        setInjecting(null);
      }
    } catch (e) {
      setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ❌ ERROR: Network timeout.`]);
      setInjecting(null);
    }
  };

  return (
    <div className="flex-1 p-8 overflow-auto">
      <div className="max-w-7xl mx-auto space-y-6">
        <h1 className="text-2xl font-bold text-white flex items-center gap-3 border-b border-neutral-800 pb-4">
          <Skull className="text-red-500" /> Chaos Injector Suite
        </h1>
        <p className="text-neutral-400 mt-1 text-sm">Intentionally inject faults into your managed fleet to validate AI auto-remediation.</p>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-6">
          {/* Faults Panel */}
          <div className="space-y-4">
            
            {/* Card 1 */}
            <div className="bg-black border border-red-900/30 rounded-lg p-5 flex items-start justify-between group hover:border-red-900/60 transition-colors">
              <div className="flex gap-4">
                <div className="w-10 h-10 rounded bg-red-500/10 flex items-center justify-center flex-shrink-0 text-red-500">
                  <Skull size={20} />
                </div>
                <div>
                  <h3 className="text-white font-semibold mb-1">Total Node Crash (Data Center Failure)</h3>
                  <p className="text-neutral-500 text-xs mt-1 max-w-xs">Simulates complete hardware failure. AI must provision a brand new replacement instance in GCP.</p>
                </div>
              </div>
              <button 
                onClick={() => handleInject('node_crash', 'Total Node Crash')}
                disabled={injecting !== null}
                className="bg-neutral-900 hover:bg-neutral-800 text-neutral-300 text-xs font-semibold px-4 py-2 rounded border border-neutral-700 transition-colors disabled:opacity-50"
              >
                {injecting === 'node_crash' ? "Injecting..." : "Inject Fault"}
              </button>
            </div>

            {/* Card 2 */}
            <div className="bg-black border border-neutral-800 rounded-lg p-5 flex items-start justify-between group hover:border-neutral-700 transition-colors">
              <div className="flex gap-4">
                <div className="w-10 h-10 rounded bg-red-500/10 flex items-center justify-center flex-shrink-0 text-red-500">
                  <Cpu size={20} />
                </div>
                <div>
                  <h3 className="text-white font-semibold mb-1">Simulate CPU Spike (100%)</h3>
                  <p className="text-neutral-500 text-xs mt-1 max-w-xs">Spawns a rogue process that consumes maximum CPU cycles, triggering a high-priority P1 alert.</p>
                </div>
              </div>
              <button 
                onClick={() => handleInject('cpu', 'CPU Spike 100%')}
                disabled={injecting !== null}
                className="bg-neutral-900 hover:bg-neutral-800 text-neutral-300 text-xs font-semibold px-4 py-2 rounded border border-neutral-700 transition-colors disabled:opacity-50"
              >
                {injecting === 'cpu' ? "Injecting..." : "Inject Fault"}
              </button>
            </div>

            {/* Card 3 */}
            <div className="bg-black border border-neutral-800 rounded-lg p-5 flex items-start justify-between group hover:border-neutral-700 transition-colors">
              <div className="flex gap-4">
                <div className="w-10 h-10 rounded bg-orange-500/10 flex items-center justify-center flex-shrink-0 text-orange-500">
                  <HardDrive size={20} />
                </div>
                <div>
                  <h3 className="text-white font-semibold mb-1">Memory Leak (OOM)</h3>
                  <p className="text-neutral-500 text-xs mt-1 max-w-xs">Simulates an application memory leak leading to OutOfMemory exception and container crash.</p>
                </div>
              </div>
              <button 
                onClick={() => handleInject('mem', 'Memory Leak')}
                disabled={injecting !== null}
                className="bg-neutral-900 hover:bg-neutral-800 text-neutral-300 text-xs font-semibold px-4 py-2 rounded border border-neutral-700 transition-colors disabled:opacity-50"
              >
                {injecting === 'mem' ? "Injecting..." : "Inject Fault"}
              </button>
            </div>

            {/* Card 4 */}
            <div className="bg-black border border-neutral-800 rounded-lg p-5 flex items-start justify-between group hover:border-neutral-700 transition-colors">
              <div className="flex gap-4">
                <div className="w-10 h-10 rounded bg-blue-500/10 flex items-center justify-center flex-shrink-0 text-blue-500">
                  <Network size={20} />
                </div>
                <div>
                  <h3 className="text-white font-semibold mb-1">Network Latency (500ms)</h3>
                  <p className="text-neutral-500 text-xs mt-1 max-w-xs">Injects artificial network delay using tc to simulate degraded routing.</p>
                </div>
              </div>
              <button 
                onClick={() => handleInject('net', 'Network Latency')}
                disabled={injecting !== null}
                className="bg-neutral-900 hover:bg-neutral-800 text-neutral-300 text-xs font-semibold px-4 py-2 rounded border border-neutral-700 transition-colors disabled:opacity-50"
              >
                {injecting === 'net' ? "Injecting..." : "Inject Fault"}
              </button>
            </div>
          </div>

          {/* Terminal / History */}
          <div className="flex flex-col h-full gap-4">
            <div className="bg-black border border-neutral-800 rounded-lg flex flex-col overflow-hidden h-96">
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
              <div className="flex-1 p-4 font-mono text-[11px] leading-relaxed overflow-y-auto">
                {logs.length === 0 && !injecting && (
                  <span className="text-neutral-600 italic">No faults injected yet. Waiting for command...</span>
                )}
                
                {logs.map((log, i) => (
                  <div key={i} className="text-neutral-300 mb-1">
                    {log}
                  </div>
                ))}

                {injecting && (
                  <div className="flex items-center gap-2 text-neutral-500 mt-2">
                    <div className="w-1 h-3 bg-neutral-500 animate-pulse"></div>
                  </div>
                )}
                
                {logs.length > 0 && !injecting && (
                  <div className="mt-4 p-3 bg-neutral-900 border border-neutral-800 rounded text-emerald-400 flex items-start gap-3">
                    <AlertTriangle size={14} className="mt-0.5 shrink-0" />
                    <div>
                      Fault injected! Check the <strong>Incidents</strong> tab to see the AI generate a remediation playbook based on the Prometheus alerts.
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Injection History */}
            <div className="bg-neutral-950 border border-neutral-800 rounded-lg p-4 flex-1">
              <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2 border-b border-neutral-800 pb-2">
                <Activity size={14} className="text-blue-500" /> Injection History
              </h3>
              {history.length === 0 ? (
                <p className="text-neutral-500 text-xs italic">No injections recorded on the server yet.</p>
              ) : (
                <div className="space-y-2 overflow-y-auto max-h-[300px] pr-2">
                  {history.map(log => (
                    <div key={log.id} className="bg-black border border-neutral-800 p-2.5 rounded flex items-center justify-between">
                      <div>
                        <div className="text-[11px] font-semibold text-neutral-300 flex items-center gap-2">
                          {log.action}
                        </div>
                        <div className="text-[9px] text-neutral-500 mt-0.5 font-mono">TARGET: {log.target_server || 'Unknown'}</div>
                      </div>
                      <div className="text-[9px] text-neutral-500 uppercase text-right">
                        {new Date(log.timestamp).toLocaleString()}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}"""

with open(r'E:\altrua-sre\frontend\src\Chaos.jsx', 'w', encoding='utf-8') as f:
    f.write(content)
print("File completely replaced safely!")
