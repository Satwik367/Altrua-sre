import { useState, useEffect, useCallback } from 'react';
import { AlertTriangle, Terminal, CheckCircle, Zap, ShieldAlert, ShieldCheck, Brain, RefreshCw, BookOpen, History } from 'lucide-react';
import { API_BASE } from './config';

const API = `${API_BASE}/api/v1`;

// Plain-language labels for where a recommendation came from
const SOURCE_LABEL = {
  llm: 'Local LLM',
  mock: 'Mock mode (no model called)',
  runbook: 'Runbook rule (LLM offline)',
  none: 'No analysis available',
};

// Plain-language labels for how an approved incident was carried out
const MODE_LABEL = {
  gcp: 'Real change on Google Cloud',
  ansible: 'Playbook run with Ansible',
  simulated: 'Simulation only: nothing was run on the server',
  acknowledged: 'Closed after manual review (no automated action)',
};

const MANUAL_ACTIONS = ['ESCALATE', 'INVESTIGATE', 'NO_ACTION'];

function AiStatusBanner({ status }) {
  if (!status) return null;
  const tone = status.mode === 'llm'
    ? 'border-emerald-500/20 bg-emerald-500/10 text-emerald-300'
    : status.mode === 'mock'
      ? 'border-amber-500/20 bg-amber-500/10 text-amber-300'
      : 'border-neutral-700 bg-neutral-900 text-neutral-300';
  const text = status.mode === 'llm'
    ? `AI engine connected: ${status.ollama_model} through Ollama.`
    : status.mode === 'mock'
      ? 'MOCK MODE: canned demo answers are shown. No language model is being called.'
      : `LLM offline (Ollama not reachable at ${status.ollama_host}). Recommendations come from the matching runbook.`;
  return (
    <div className={`border rounded-md p-3 text-xs flex flex-wrap items-center gap-x-4 gap-y-1 ${tone}`}>
      <span className="flex items-center gap-2 font-medium"><Brain size={14} /> {text}</span>
      <span className="text-neutral-400">Runbooks indexed: {status.runbooks_indexed} ({status.runbook_sections} sections)</span>
      <span className="text-neutral-400">
        Remediation: {status.execution_mode === 'ansible' ? 'Ansible over SSH' : 'simulate (node crash still creates a real GCP VM)'}
      </span>
    </div>
  );
}

function Field({ label, children }) {
  return (
    <div>
      <div className="text-xs text-neutral-500 uppercase">{label}</div>
      <div className="text-sm font-medium text-white break-words">{children}</div>
    </div>
  );
}

export default function Incidents({ token, isAutonomous }) {
  const [incidents, setIncidents] = useState([]);
  const [auditLog, setAuditLog] = useState([]);
  const [aiStatus, setAiStatus] = useState(null);
  const [error, setError] = useState('');
  const [executing, setExecuting] = useState(null);
  const [runLogs, setRunLogs] = useState({}); // incident id -> lines returned by the backend

  const headers = { "Authorization": `Bearer ${token}` };

  const fetchIncidents = useCallback(async () => {
    try {
      const res = await fetch(`${API}/incidents/`, { headers: { "Authorization": `Bearer ${token}` } });
      if (res.ok) setIncidents(await res.json());
      else setError("Failed to fetch incidents");
    } catch (err) {
      setError("Network error fetching incidents");
    }
  }, [token]);

  const fetchAudit = useCallback(async () => {
    try {
      const res = await fetch(`${API}/incidents/audit`, { headers: { "Authorization": `Bearer ${token}` } });
      if (res.ok) setAuditLog(await res.json());
    } catch (err) { /* audit list is optional */ }
  }, [token]);

  useEffect(() => {
    fetchIncidents();
    fetchAudit();
    fetch(`${API}/ai/status`, { headers: { "Authorization": `Bearer ${token}` } })
      .then(res => res.ok ? res.json() : null)
      .then(setAiStatus)
      .catch(() => setAiStatus(null));
  }, [token, fetchIncidents, fetchAudit]);

  // While any incident is still being analysed, refresh every 3 seconds
  const anyPending = incidents.some(i => i.analysis_status === 'pending');
  useEffect(() => {
    if (!anyPending) return;
    const timer = setInterval(fetchIncidents, 3000);
    return () => clearInterval(timer);
  }, [anyPending, fetchIncidents]);

  const handleExecute = async (incidentId) => {
    setExecuting(incidentId);
    setError('');
    try {
      const res = await fetch(`${API}/incidents/${incidentId}/execute`, { method: "POST", headers });
      const data = await res.json();
      if (!res.ok) {
        setError(data.detail || "The request was rejected");
      } else {
        // Show exactly what the backend did
        setRunLogs(prev => ({ ...prev, [incidentId]: [...(data.log || []), `> ${data.message}`] }));
        if (!data.success) setError(data.message);
      }
    } catch (err) {
      setError("Network error while executing");
    }
    await fetchIncidents();
    fetchAudit();
    setExecuting(null);
  };

  const handleReanalyze = async (incidentId) => {
    setError('');
    try {
      const res = await fetch(`${API}/incidents/${incidentId}/analyze`, { method: "POST", headers });
      if (!res.ok) {
        const data = await res.json();
        setError(data.detail || "Could not start the analysis");
      }
    } catch (err) {
      setError("Network error while starting the analysis");
    }
    fetchIncidents();
  };

  const severityBadge = (inc) => {
    if (inc.status === 'resolved') {
      return (
        <span className="text-emerald-500 text-xs font-bold uppercase tracking-widest flex items-center gap-1">
          <CheckCircle size={12} /> Resolved
        </span>
      );
    }
    const critical = (inc.severity || 'critical') === 'critical';
    return (
      <span className={`${critical ? 'text-red-500' : 'text-amber-500'} text-xs font-bold uppercase tracking-widest flex items-center gap-1`}>
        <AlertTriangle size={12} /> {inc.severity || 'critical'}
      </span>
    );
  };

  return (
    <div className="space-y-6 animate-in fade-in max-w-6xl">
      <header className="mb-6">
        <h2 className="text-xl font-semibold text-white tracking-tight flex items-center gap-2">
          <AlertTriangle className="text-amber-500" size={20} /> Incidents & Audit Log
        </h2>
        <p className="text-neutral-400 mt-1 text-sm">Each incident is analysed (runbook search, local LLM, safety check). Review the proposed playbook and approve the fix.</p>
      </header>

      <AiStatusBanner status={aiStatus} />

      {error && (
        <div className="bg-red-500/10 border border-red-500/20 text-red-400 p-3 rounded-md flex items-center gap-2 text-sm">
          <ShieldAlert size={16} /> {error}
        </div>
      )}

      {incidents.length === 0 ? (
        <div className="text-center py-20 border border-neutral-800 rounded-lg bg-neutral-950">
          <CheckCircle size={32} className="mx-auto text-emerald-500 mb-3" />
          <h3 className="text-lg font-medium text-white">All Systems Nominal</h3>
          <p className="text-neutral-500 mt-1 text-sm">No incidents yet. Alerts from Prometheus and Chaos Injector tests appear here.</p>
        </div>
      ) : (
        <div className="space-y-6">
          {incidents.map(inc => {
            const pending = inc.analysis_status === 'pending';
            const legacy = !inc.analysis_status;
            const manual = MANUAL_ACTIONS.includes(inc.action);
            const lines = runLogs[inc.id] || inc.execution_log || [];
            return (
            <div key={inc.id} className={`border rounded-lg bg-black ${inc.status === 'resolved' ? 'border-neutral-800 opacity-70' : 'border-neutral-700 shadow-xl shadow-amber-500/5'}`}>

              {/* Header */}
              <div className="p-5 border-b border-neutral-800 flex justify-between items-start bg-neutral-950 rounded-t-lg">
                <div>
                  <div className="flex items-center gap-3 mb-1 flex-wrap">
                    {severityBadge(inc)}
                    {inc.origin && (
                      <span className="text-[10px] font-bold uppercase tracking-widest text-neutral-400 bg-neutral-800 px-2 py-0.5 rounded">
                        {inc.origin === 'chaos' ? 'Chaos test' : 'Prometheus alert'}
                      </span>
                    )}
                    <span className="text-neutral-500 text-xs">
                      {new Date(inc.timestamp + (String(inc.timestamp).endsWith('Z') ? '' : 'Z')).toLocaleString()}
                    </span>
                  </div>
                  <h3 className="text-lg font-semibold text-white tracking-tight">{inc.title}</h3>
                  <p className="text-neutral-400 text-sm mt-1">{inc.description}</p>
                </div>

                <div className="text-right shrink-0 ml-4">
                  <div className="text-[10px] font-bold uppercase tracking-widest text-neutral-500 mb-1">Target Node</div>
                  <div className="font-mono text-xs text-white bg-neutral-800 px-2 py-1 rounded">
                    {inc.server?.instance_id || (inc.server_id ? inc.server_id.split("-")[0] : 'unknown')}
                  </div>
                </div>
              </div>

              <div className="p-5 grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Playbook */}
                <div>
                  <div className="flex items-center gap-2 mb-2 text-neutral-400 font-medium text-xs uppercase tracking-widest">
                    <Terminal size={14} /> Playbook Proposal {inc.playbook_name && inc.playbook_name !== 'none' ? `(${inc.playbook_name})` : ''}
                  </div>
                  <pre className="bg-neutral-950 p-4 rounded-md text-xs font-mono text-neutral-300 border border-neutral-800 overflow-auto h-64 whitespace-pre">
                    {pending ? 'Waiting for the analysis to finish...' : (inc.playbook_content || 'No playbook: this incident needs a human engineer.')}
                  </pre>
                </div>

                {/* AI analysis and approval */}
                <div className="flex flex-col">
                  <div className="flex items-center gap-2 mb-2 text-neutral-400 font-medium text-xs uppercase tracking-widest">
                    <ShieldCheck size={14} /> AI Analysis & Safety Check
                  </div>

                  <div className="bg-neutral-950 border border-neutral-800 rounded-md p-4 flex-1 flex flex-col">
                    {pending ? (
                      <div className="flex items-center gap-3 text-sm text-neutral-300 py-6">
                        <RefreshCw size={16} className="animate-spin text-blue-400" />
                        Analysing: runbook search, LLM diagnosis, safety check...
                      </div>
                    ) : legacy ? (
                      <p className="text-sm text-neutral-400 py-2">
                        This incident was created before the AI integration. Its playbook is a fixed template and it has no AI analysis.
                      </p>
                    ) : (
                      <>
                        <div className="grid grid-cols-2 gap-4 mb-4">
                          <Field label="Recommended action">{inc.action || 'n/a'}</Field>
                          <Field label="Confidence">
                            {inc.confidence != null ? `${(inc.confidence * 100).toFixed(0)}%` : <span className="text-neutral-400">n/a (no LLM answer)</span>}
                          </Field>
                          <Field label="Source">
                            <span className={inc.analysis_source === 'llm' ? 'text-emerald-400' : 'text-amber-400'}>
                              {SOURCE_LABEL[inc.analysis_source] || inc.analysis_source}
                              {inc.analysis_model ? ` (${inc.analysis_model})` : ''}
                            </span>
                          </Field>
                          <Field label="Safety check">
                            {inc.validation_approved === false
                              ? <span className="text-red-400">Rejected, escalated to human</span>
                              : <span className="text-emerald-400">Passed</span>}
                          </Field>
                          <Field label="Human approval">{inc.approval_required === false ? 'Not required' : 'Required'}</Field>
                          <Field label="Analysis time">
                            {inc.analysis_ms != null ? `${inc.analysis_ms >= 1000 ? (inc.analysis_ms / 1000).toFixed(1) + ' s' : inc.analysis_ms.toFixed(0) + ' ms'}` : 'n/a'}
                            {inc.rag_ms != null && <span className="text-neutral-500 font-normal"> (runbook search {inc.rag_ms.toFixed(1)} ms)</span>}
                          </Field>
                        </div>

                        {inc.diagnosis && (
                          <div className="mb-3">
                            <div className="text-xs text-neutral-500 uppercase mb-1">Diagnosis</div>
                            <p className="text-sm text-neutral-300">{inc.diagnosis}</p>
                          </div>
                        )}

                        {inc.runbook_sources?.length > 0 && (
                          <div className="mb-3">
                            <div className="text-xs text-neutral-500 uppercase mb-1 flex items-center gap-1"><BookOpen size={12} /> Runbooks retrieved</div>
                            <div className="flex flex-wrap gap-2">
                              {inc.runbook_sources.map((s, i) => (
                                <span key={i} className="font-mono text-[11px] text-neutral-300 bg-neutral-800 px-2 py-0.5 rounded">{s}</span>
                              ))}
                            </div>
                          </div>
                        )}

                        {inc.evidence?.length > 0 && (
                          <div className="mb-3">
                            <div className="text-xs text-neutral-500 uppercase mb-1">Evidence</div>
                            <ul className="text-xs text-neutral-400 list-disc pl-4 space-y-0.5">
                              {inc.evidence.map((e, i) => <li key={i}>{e}</li>)}
                            </ul>
                          </div>
                        )}

                        {(inc.validation_reasons?.length > 0 || inc.safety_notes?.length > 0) && (
                          <div className="mb-3">
                            <div className="text-xs text-neutral-500 uppercase mb-1">Safety notes</div>
                            <ul className="text-xs list-disc pl-4 space-y-0.5">
                              {inc.validation_reasons.map((r, i) => (
                                <li key={`v${i}`} className={r.startsWith('REJECTED') ? 'text-red-400' : 'text-amber-400'}>{r}</li>
                              ))}
                              {inc.safety_notes.map((n, i) => <li key={`s${i}`} className="text-neutral-400">{n}</li>)}
                            </ul>
                          </div>
                        )}
                      </>
                    )}

                    {/* Execution log returned by the backend */}
                    {lines.length > 0 && (
                      <div className="bg-black border border-neutral-800 rounded-md p-3 font-mono text-[11px] text-neutral-400 max-h-40 overflow-y-auto mb-3">
                        {lines.map((log, i) => (
                          <div key={i} className={log.includes('[CHANGED]') ? 'text-amber-400' : log.includes('[OK]') || log.includes('ok=') ? 'text-emerald-400' : log.toLowerCase().includes('fail') ? 'text-red-400' : 'text-neutral-400'}>
                            {log}
                          </div>
                        ))}
                      </div>
                    )}

                    {inc.status === 'open' ? (
                      <div className="mt-auto pt-4 border-t border-neutral-800 space-y-2">
                        {isAutonomous ? (
                          <div className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs p-3 rounded text-center">
                            <strong>Autonomous Mode Active:</strong> Playbook was automatically approved and will execute momentarily.
                          </div>
                        ) : executing === inc.id ? (
                          <div className="flex items-center justify-center gap-2 text-sm text-neutral-300 py-2.5">
                            <RefreshCw size={16} className="animate-spin" /> Executing... (creating a cloud VM can take up to a minute)
                          </div>
                        ) : (
                          <>
                            <button
                              onClick={() => handleExecute(inc.id)}
                              disabled={pending}
                              className="w-full bg-white hover:bg-neutral-200 text-black text-sm font-semibold py-2.5 rounded-md flex items-center justify-center gap-2 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
                            >
                              <Zap size={16} /> {manual ? 'Acknowledge & Close (no automated action)' : 'Approve & Execute Playbook'}
                            </button>
                            {!pending && !legacy && inc.analysis_source !== 'llm' && (
                              <button
                                onClick={() => handleReanalyze(inc.id)}
                                className="w-full text-neutral-400 hover:text-white text-xs py-1.5 flex items-center justify-center gap-2"
                              >
                                <RefreshCw size={12} /> Re-analyse with the LLM
                              </button>
                            )}
                          </>
                        )}
                      </div>
                    ) : (
                      <div className="mt-auto pt-4 border-t border-neutral-800">
                        <div className="bg-neutral-900 border border-neutral-800 text-neutral-400 text-xs p-3 rounded text-center">
                          {inc.execution_mode
                            ? <>{MODE_LABEL[inc.execution_mode] || inc.execution_mode}{inc.resolved_by ? ` · approved by ${inc.resolved_by}` : ''}</>
                            : 'Resolved (before execution tracking was added).'}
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

      {/* Audit log */}
      <div className="border border-neutral-800 rounded-lg bg-neutral-950 p-5">
        <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2 border-b border-neutral-800 pb-3">
          <History size={16} className="text-blue-500" /> Audit Log (last {Math.min(auditLog.length, 15)} actions)
        </h3>
        {auditLog.length === 0 ? (
          <p className="text-neutral-600 text-xs italic">No actions recorded yet.</p>
        ) : (
          <div className="space-y-1 font-mono text-xs">
            {auditLog.slice(0, 15).map(a => (
              <div key={a.id} className="grid grid-cols-12 gap-2 text-neutral-400">
                <span className="col-span-3 text-neutral-500">{new Date(a.timestamp + (String(a.timestamp).endsWith('Z') ? '' : 'Z')).toLocaleString()}</span>
                <span className="col-span-3 text-neutral-300 truncate">{a.user}</span>
                <span className="col-span-4 text-white truncate">{a.action}</span>
                <span className="col-span-2 truncate">{a.target_server}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
