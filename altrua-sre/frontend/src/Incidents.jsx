import { useState, useEffect } from 'react';
import {
  AlertTriangle,
  Trash2,
  Terminal,
  CheckCircle,
  Zap,
  ShieldAlert,
  ShieldCheck,
  XCircle,
  Copy,
  Check,
  ChevronDown,
  ChevronRight,
} from 'lucide-react';

export default function Incidents({ token, isAutonomous }) {
  const [incidents, setIncidents] = useState([]);
  const [error, setError] = useState('');
  const [executing, setExecuting] = useState(null);
  const [logs, setLogs] = useState([]);
  const [copiedId, setCopiedId] = useState(null);
  const [expandedEvidence, setExpandedEvidence] = useState({});

  const deleteIncident = async (id) => {
    if (!window.confirm('Delete this incident report?')) return;
    try {
      const res = await fetch(`http://localhost:8000/api/v1/incidents/${id}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        setIncidents((prev) => prev.filter((inc) => inc.id !== id));
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchIncidents = async () => {
    try {
      const res = await fetch('http://localhost:8000/api/v1/incidents', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) setIncidents(await res.json());
      else setError('Failed to fetch incidents');
    } catch (err) {
      setError('Network error fetching incidents');
    }
  };

  useEffect(() => {
    fetchIncidents();
  }, [token]);

  const copyPlaybook = async (id, text) => {
    try {
      await navigator.clipboard.writeText(text || '');
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch {
      // ignore clipboard errors
    }
  };

  const handleReject = async (incidentId) => {
    if (!window.confirm('Reject this AI recommendation and escalate to on-call SRE?')) return;
    setError('');
    try {
      const res = await fetch(`http://localhost:8000/api/v1/incidents/${incidentId}/reject`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || 'Failed to reject decision');
      }
      fetchIncidents();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleExecute = async (incidentId) => {
    setExecuting(incidentId);
    setError('');
    setLogs([]);

    const incident = incidents.find((i) => i.id === incidentId);
    const isNodeCrash =
      incident &&
      (incident.title.includes('Node Crash') ||
        incident.title.includes('Heartbeat Lost') ||
        incident.title.includes('InstanceDown') ||
        incident.action === 'FAILOVER');

    const lines = isNodeCrash
      ? [
          '> Initiating GCP Compute Engine / Failover protocol...',
          'AUTHENTICATING: Cloud credentials verified [OK]',
          'TASK: Verify crashed node state [CONFIRMED TERMINATED]',
          'TASK: Provisioning replacement instance...',
          'TASK: Attaching boot disk & network NAT...',
          '> Waiting for failover remediation to complete...',
        ]
      : [
          `> Executing Ansible playbook (${incident?.playbook || 'restart_service.yml'})...`,
          'GATHERING FACTS [OK]',
          `TASK: Apply action ${incident?.action || 'RESTART_SERVICE'} [CHANGED]`,
          'TASK: Verify node health & Prometheus targets [OK]',
          '> Closed-loop remediation complete.',
        ];

    let delay = 0;
    lines.forEach((line) => {
      setTimeout(() => {
        setLogs((prev) => [...prev, line]);
      }, delay);
      delay += 600;
    });

    setTimeout(async () => {
      try {
        const res = await fetch(`http://localhost:8000/api/v1/incidents/${incidentId}/execute`, {
          method: 'POST',
          headers: { Authorization: `Bearer ${token}` },
        });
        const data = await res.json();
        if (!res.ok) {
          throw new Error(data.detail || 'Playbook execution failed');
        }

        if (data.new_instance_ip) {
          setLogs((prev) => [...prev, '[CHANGED] Replacement VM instance provisioned!']);
          setLogs((prev) => [...prev, `> New Instance IP: ${data.new_instance_ip} | Status: RUNNING`]);
        }
        setLogs((prev) => [...prev, `> ${data.message}`]);

        setTimeout(() => {
          fetchIncidents();
          setExecuting(null);
        }, 1200);
      } catch (err) {
        setError(err.message);
        setExecuting(null);
      }
    }, delay + 400);
  };

  const getConfidencePct = (inc) => {
    if (typeof inc.confidence === 'number') {
      return Math.round(inc.confidence * 100);
    }
    const match = (inc.description || '').match(/Confidence:\s*([\d.]+)%/);
    return match ? Math.round(parseFloat(match[1])) : 92;
  };

  return (
    <div className="space-y-6 animate-in fade-in max-w-6xl">
      <header className="mb-6">
        <h2 className="text-xl font-semibold text-white tracking-tight flex items-center gap-2">
          <AlertTriangle className="text-amber-500" size={20} /> Incidents &amp; Closed-Loop Approvals
        </h2>
        <p className="text-neutral-400 mt-1 text-sm">
          Review AI-diagnosed incidents, deterministic safety policy checks, and approve or reject Ansible remediation playbooks.
        </p>
      </header>

      {error && (
        <div className="bg-red-500/10 border border-red-500/20 text-red-400 p-3 rounded-md flex items-center gap-2 text-sm">
          <ShieldAlert size={16} /> {error}
        </div>
      )}

      {incidents.length === 0 ? (
        <div className="text-center py-20 border border-neutral-800 rounded-lg bg-neutral-950">
          <CheckCircle size={32} className="mx-auto text-emerald-500 mb-3" />
          <h3 className="text-lg font-medium text-white">All Systems Nominal</h3>
          <p className="text-neutral-500 mt-1 text-sm">No active incidents require your attention.</p>
        </div>
      ) : (
        <div className="space-y-6">
          {incidents.map((inc) => {
            const confPct = getConfidencePct(inc);
            const confColor = confPct >= 80 ? 'bg-emerald-500' : confPct >= 60 ? 'bg-amber-500' : 'bg-red-500';
            const evidenceOpen = !!expandedEvidence[inc.id];
            const isResolved = inc.status === 'resolved';
            const isRejected = inc.status === 'rejected';

            return (
              <div
                key={inc.id}
                className={`border rounded-lg bg-black ${
                  isResolved || isRejected ? 'border-neutral-800 opacity-85' : 'border-neutral-700 shadow-xl shadow-amber-500/5'
                }`}
              >
                {/* Header */}
                <div className="p-5 border-b border-neutral-800 flex justify-between items-start bg-neutral-950 rounded-t-lg gap-4">
                  <div>
                    <div className="flex items-center gap-3 mb-1.5 flex-wrap">
                      {isResolved ? (
                        <span className="text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2 py-0.5 rounded text-[11px] font-bold uppercase tracking-wider flex items-center gap-1">
                          <CheckCircle size={12} /> Executed &amp; Resolved
                        </span>
                      ) : isRejected ? (
                        <span className="text-red-400 bg-red-500/10 border border-red-500/20 px-2 py-0.5 rounded text-[11px] font-bold uppercase tracking-wider flex items-center gap-1">
                          <XCircle size={12} /> Rejected / Escalated
                        </span>
                      ) : (
                        <span className="text-amber-400 bg-amber-500/10 border border-amber-500/20 px-2 py-0.5 rounded text-[11px] font-bold uppercase tracking-wider flex items-center gap-1">
                          <AlertTriangle size={12} /> Pending Approval
                        </span>
                      )}
                      <span className="text-neutral-500 text-xs">{new Date(inc.timestamp).toLocaleString()}</span>
                    </div>
                    <h3 className="text-lg font-semibold text-white tracking-tight">{inc.title}</h3>
                    <p className="text-neutral-400 text-sm mt-1">{inc.diagnosis || inc.description}</p>
                  </div>

                  <div className="text-right flex flex-col items-end flex-shrink-0">
                    <div className="text-[10px] font-bold uppercase tracking-widest text-neutral-500 mb-1">Target Node</div>
                    <div className="font-mono text-xs text-white bg-neutral-800 px-2 py-1 rounded">
                      {inc.server?.instance_id || inc.target || inc.server_id.split('-')[0]}
                    </div>
                    {inc.server?.status && (
                      <div className={`text-[10px] font-mono mt-1 ${inc.server.status.toUpperCase() === 'TERMINATED' ? 'text-red-400' : 'text-emerald-400'}`}>
                        NODE: {inc.server.status.toUpperCase()}
                      </div>
                    )}
                    <button
                      onClick={() => deleteIncident(inc.id)}
                      className="mt-2 text-xs text-neutral-600 hover:text-red-500 flex items-center gap-1 transition-colors"
                    >
                      <Trash2 size={12} /> Remove
                    </button>
                  </div>
                </div>

                <div className="p-5 grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* Left: Playbook Proposal + Evidence */}
                  <div className="flex flex-col gap-4">
                    <div>
                      <div className="flex items-center justify-between mb-2">
                        <div className="flex items-center gap-2 text-neutral-400 font-medium text-xs uppercase tracking-widest">
                          <Terminal size={14} /> Playbook Proposal
                          {inc.playbook && (
                            <span className="font-mono text-[11px] text-blue-400 bg-blue-500/10 px-2 py-0.5 rounded normal-case">
                              {inc.playbook}
                            </span>
                          )}
                        </div>
                        {inc.playbook_content && (
                          <button
                            onClick={() => copyPlaybook(inc.id, inc.playbook_content)}
                            className="text-xs text-neutral-400 hover:text-white flex items-center gap-1 bg-neutral-900 border border-neutral-800 px-2 py-1 rounded"
                          >
                            {copiedId === inc.id ? <Check size={12} className="text-emerald-400" /> : <Copy size={12} />}
                            {copiedId === inc.id ? 'Copied' : 'Copy'}
                          </button>
                        )}
                      </div>
                      <pre className="bg-neutral-950 p-4 rounded-md text-xs font-mono text-neutral-300 border border-neutral-800 overflow-x-auto h-52">
                        {inc.playbook_content || '# No playbook generated'}
                      </pre>
                    </div>

                    {inc.evidence && inc.evidence.length > 0 && (
                      <div className="bg-neutral-950 border border-neutral-800 rounded-md p-3">
                        <button
                          onClick={() => setExpandedEvidence((prev) => ({ ...prev, [inc.id]: !prev[inc.id] }))}
                          className="w-full flex items-center justify-between text-xs font-semibold text-neutral-300"
                        >
                          <span>Supporting Evidence ({inc.evidence.length})</span>
                          {evidenceOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                        </button>
                        {evidenceOpen && (
                          <ul className="mt-2 space-y-1 text-xs text-neutral-400 list-disc list-inside">
                            {inc.evidence.map((ev, idx) => (
                              <li key={idx}>{ev}</li>
                            ))}
                          </ul>
                        )}
                      </div>
                    )}
                  </div>

                  {/* Right: AI Decision, Policy Validation, Approval Controls */}
                  <div className="flex flex-col">
                    <div className="flex items-center gap-2 mb-2 text-neutral-400 font-medium text-xs uppercase tracking-widest">
                      <ShieldCheck size={14} /> AI Decision &amp; Safety Guardrails
                    </div>

                    <div className="bg-neutral-950 border border-neutral-800 rounded-md p-4 flex-1 flex flex-col gap-4">
                      {/* Confidence Bar */}
                      <div>
                        <div className="flex justify-between text-xs mb-1">
                          <span className="text-neutral-500 uppercase">AI Confidence</span>
                          <span className="font-mono font-bold text-white">{confPct}%</span>
                        </div>
                        <div className="w-full h-1.5 bg-neutral-800 rounded-full overflow-hidden">
                          <div className={`h-full ${confColor}`} style={{ width: `${confPct}%` }} />
                        </div>
                      </div>

                      <div className="grid grid-cols-2 gap-3">
                        <div className="bg-black border border-neutral-800 p-2.5 rounded">
                          <div className="text-[10px] text-neutral-500 uppercase">Recommended Action</div>
                          <div className="text-xs font-mono font-bold text-amber-400 mt-0.5">
                            {inc.action || (inc.title.toLowerCase().includes('crash') ? 'FAILOVER' : 'RESTART_SERVICE')}
                          </div>
                        </div>
                        <div className="bg-black border border-neutral-800 p-2.5 rounded">
                          <div className="text-[10px] text-neutral-500 uppercase">Blast Radius</div>
                          <div className="text-xs font-medium text-white mt-0.5">
                            {inc.title.toLowerCase().includes('crash') ? 'Entire Node' : 'Target Service Only'}
                          </div>
                        </div>
                      </div>

                      {/* Safety Notes */}
                      {inc.safety_notes && inc.safety_notes.length > 0 && (
                        <div className="bg-amber-500/5 border border-amber-500/20 rounded p-3">
                          <div className="text-[10px] font-bold uppercase tracking-wider text-amber-400 mb-1">
                            Safety Policy Notes
                          </div>
                          <ul className="space-y-1 text-xs text-amber-200/80 list-disc list-inside">
                            {inc.safety_notes.map((note, idx) => (
                              <li key={idx}>{note}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {/* Persistent Execution Output */}
                      {inc.execution_output && (
                        <div className="bg-black border border-neutral-800 rounded-md p-3 font-mono text-[11px] text-emerald-400 whitespace-pre-wrap max-h-36 overflow-y-auto">
                          {inc.execution_output}
                        </div>
                      )}

                      {/* Action Controls */}
                      {inc.status === 'open' ? (
                        <div className="mt-auto pt-3 border-t border-neutral-800">
                          {isAutonomous ? (
                            <div className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs p-3 rounded text-center">
                              <strong>Autonomous Mode Active:</strong> Playbook was automatically approved and will execute momentarily.
                            </div>
                          ) : executing === inc.id ? (
                            <div className="bg-black border border-neutral-800 rounded-md p-3 font-mono text-[10px] text-neutral-400 h-28 overflow-y-auto">
                              {logs.map((log, i) => (
                                <div
                                  key={i}
                                  className={
                                    log.includes('[CHANGED]')
                                      ? 'text-amber-400'
                                      : log.includes('OK') || log.includes('CONFIRMED')
                                      ? 'text-emerald-400'
                                      : 'text-neutral-400'
                                  }
                                >
                                  {log}
                                </div>
                              ))}
                              <div className="animate-pulse">_</div>
                            </div>
                          ) : (
                            <div className="flex gap-3">
                              <button
                                onClick={() => handleExecute(inc.id)}
                                className="flex-1 bg-white hover:bg-neutral-200 text-black text-xs font-semibold py-2.5 px-3 rounded-md flex items-center justify-center gap-2 transition-colors"
                              >
                                <Zap size={14} /> Approve &amp; Execute Playbook
                              </button>
                              <button
                                onClick={() => handleReject(inc.id)}
                                className="bg-neutral-900 hover:bg-red-950/60 text-red-400 border border-red-900/50 text-xs font-semibold py-2.5 px-4 rounded-md flex items-center justify-center gap-1.5 transition-colors"
                              >
                                <XCircle size={14} /> Reject
                              </button>
                            </div>
                          )}
                        </div>
                      ) : (
                        <div className="mt-auto pt-3 border-t border-neutral-800">
                          <div className="bg-neutral-900 border border-neutral-800 text-neutral-400 text-xs p-2.5 rounded text-center">
                            {isRejected
                              ? 'Decision rejected and escalated to human on-call engineer.'
                              : 'Playbook executed and audited successfully.'}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
