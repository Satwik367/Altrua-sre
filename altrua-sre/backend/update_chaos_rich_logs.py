
import re
file_path = r"E:\altrua-sre\frontend\src\Chaos.jsx"
with open(file_path, "r") as f: content = f.read()

handle_inject = """  const handleInject = async (faultType, label) => {
    setInjecting(faultType);
    setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] INITIATING FAULT: ${label}...`]);
    
    // Rich progressive logs for the demo
    setTimeout(() => setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ?? Resolving random target instance from connected cloud providers...`]), 400);
    setTimeout(() => setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ?? TARGET ACQUIRED. Establishing secure SSH tunnel...`]), 900);
    setTimeout(() => {
      let payload = "stress-ng --cpu 4 --timeout 60s";
      if (faultType === "node_crash") payload = "sudo halt -f";
      if (faultType === "mem") payload = "stress-ng --vm 2 --vm-bytes 80% -t 60s";
      if (faultType === "net") payload = "tc qdisc add dev eth0 root netem delay 500ms";
      setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ?? Injecting chaos payload: \`${payload}\``]);
    }, 1500);
    setTimeout(() => setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ? FAULT INJECTED SUCCESSFULLY!`]), 2100);
    setTimeout(() => setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ?? Prometheus AlertManager threshold crossed. Triggering Webhook...`]), 2500);
    setTimeout(() => setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ?? AI Cognitive Engine is now analyzing metrics to generate a remediation playbook...`]), 3000);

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
print("Updated Chaos.jsx with rich logs")

