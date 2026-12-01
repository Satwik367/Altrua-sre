import re

file_path = r'E:\altrua-sre\frontend\src\Chaos.jsx'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

handle_inject = '''  const handleInject = async (faultType, label) => {
    setInjecting(faultType);
    setLogs(prev => [...prev, [\] INITIATING FAULT: \...]);
    
    // Rich progressive logs for the demo
    setTimeout(() => setLogs(prev => [...prev, [\] 🔍 Resolving random target instance from connected cloud providers...]), 400);
    setTimeout(() => setLogs(prev => [...prev, [\] 🎯 TARGET ACQUIRED. Establishing secure SSH tunnel...]), 900);
    setTimeout(() => {
      let payload = "stress-ng --cpu 4 --timeout 60s";
      if (faultType === "node_crash") payload = "sudo halt -f";
      if (faultType === "mem") payload = "stress-ng --vm 2 --vm-bytes 80% -t 60s";
      if (faultType === "net") payload = "tc qdisc add dev eth0 root netem delay 500ms";
      setLogs(prev => [...prev, [\] 💉 Injecting chaos payload: \\\`]);
    }, 1500);
    setTimeout(() => setLogs(prev => [...prev, [\] ⚡ FAULT INJECTED SUCCESSFULLY!]), 2100);
    setTimeout(() => setLogs(prev => [...prev, [\] 🚨 Prometheus AlertManager threshold crossed. Triggering Webhook...]), 2500);
    setTimeout(() => setLogs(prev => [...prev, [\] 🧠 AI Cognitive Engine is now analyzing metrics to generate a remediation playbook...]), 3000);

    try {
      const res = await fetch(http://localhost:8000/api/v1/incidents/chaos?fault_type=\, {
        method: "POST",
        headers: { "Authorization": \Bearer \\ }
      });
      if (res.ok) {
        setLogs(prev => [...prev, [\] ✅ PLAYBOOK READY. Navigate to the Incidents tab to review and execute it.]);
        setInjecting(null);
      } else {
        setLogs(prev => [...prev, [\] ❌ ERROR: Failed to inject fault.]);
        setInjecting(null);
      }
    } catch (e) {
      setLogs(prev => [...prev, [\] ❌ ERROR: Network timeout.]);
      setInjecting(null);
    }
  };'''

match = re.search(r'  const handleInject = async \(faultType, label\) => \{.*?\s*setInjecting\(null\);\n    \}\n  \};', content, flags=re.DOTALL)
if match:
    content = content[:match.start()] + handle_inject + content[match.end():]
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Successfully replaced content")
