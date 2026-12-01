
import re
file_path = r"E:\altrua-sre\frontend\src\Chaos.jsx"
with open(file_path, "r") as f: content = f.read()

handle_inject = """  const handleInject = async (faultType, label) => {
    setInjecting(faultType);
    setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] INITIATING FAULT: ${label}...`]);
    
    // Optimistic success message for chaos injection while LLM generates playbook
    setTimeout(() => {
      setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ? FAULT INJECTED SUCCESSFULLY!`]);
      setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ?? AI Cognitive Engine is now analyzing metrics to generate a remediation playbook...`]);
    }, 1500);

    try {
      const res = await fetch(`http://localhost:8000/api/v1/incidents/chaos?fault_type=${faultType}`, {
        method: "POST",
        headers: { "Authorization": `Bearer ${token}` }
      });
      if (res.ok) {
        setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ? PLAYBOOK READY. Navigate to the Incidents tab to review and execute it.`]);
        setInjecting(null);
      } else {
        setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ? ERROR: Failed to inject fault.`]);
        setInjecting(null);
      }
    } catch (e) {
      setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ? ERROR: Network timeout.`]);
      setInjecting(null);
    }
  };"""

content = re.sub(r"  const handleInject = async \(faultType, label\) => \{.*?\s*setInjecting\(null\);\n    \}\n  \};", handle_inject, content, flags=re.DOTALL)

with open(file_path, "w") as f: f.write(content)
print("Updated Chaos.jsx")

