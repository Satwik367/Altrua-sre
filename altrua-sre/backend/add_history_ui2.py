import re

file_path = r'E:\altrua-sre\frontend\src\Chaos.jsx'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Add useEffect and state
imports_target = "import { useState } from 'react';"
imports_replacement = "import { useState, useEffect } from 'react';"
content = content.replace(imports_target, imports_replacement)

state_target = "const [injecting, setInjecting] = useState(null);"
state_replacement = """const [injecting, setInjecting] = useState(null);
  const [history, setHistory] = useState([]);

  const fetchHistory = async () => {
    try {
      const res = await fetch('http://localhost:8000/api/v1/cloud/audits', {
        headers: { 'Authorization': \Bearer \\ }
      });
      if (res.ok) setHistory(await res.json());
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, [token]);"""
content = content.replace(state_target, state_replacement)

# Refresh history when injection finishes
handle_inject_target = "setInjecting(null);\n      }"
handle_inject_replacement = "setInjecting(null);\n        fetchHistory();\n      }"
content = content.replace(handle_inject_target, handle_inject_replacement)

# Render history table below the terminal
terminal_end_target = "          </div>\n        </div>\n      </div>\n    </div>\n  );\n}"
history_jsx = """          </div>
          
          {/* Injection History */}
          <div className="mt-6 bg-neutral-950 border border-neutral-800 rounded-lg p-5">
            <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2 border-b border-neutral-800 pb-3">
              <Activity size={16} className="text-blue-500" /> Injection History (Audit Log)
            </h3>
            {history.length === 0 ? (
              <p className="text-neutral-500 text-xs italic">No injections recorded.</p>
            ) : (
              <div className="space-y-2 max-h-48 overflow-y-auto pr-2">
                {history.map(log => (
                  <div key={log.id} className="bg-black border border-neutral-800 p-3 rounded-md flex items-center justify-between">
                    <div>
                      <div className="text-xs font-semibold text-white flex items-center gap-2">
                        {log.action}
                      </div>
                      <div className="text-[10px] text-neutral-500 mt-1 font-mono">TARGET: {log.target_server || 'Unknown'}</div>
                    </div>
                    <div className="text-[10px] text-neutral-500 uppercase">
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
  );
}"""
content = content.replace(terminal_end_target, history_jsx)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print("Updated Chaos.jsx with history panel")
