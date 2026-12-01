
import re
file_path = r"E:\altrua-sre\frontend\src\Incidents.jsx"
with open(file_path, "r") as f: content = f.read()

# The corruption is everything from line 10 up to "    try {" (line 30 or something)
content = re.sub(r"\{token}.*?\{token}\n\s*try \{", "  const deleteIncident = async (id) => {\n    if (!window.confirm(\"Delete this incident report?\")) return;\n    try {\n      const res = await fetch(`http://localhost:8000/api/v1/incidents/${id}`, {\n        method: \"DELETE\",\n        headers: { \"Authorization\": `Bearer ${token}` }\n      });\n      if (res.ok) {\n        setIncidents(incidents.filter(inc => inc.id !== id));\n      }\n    } catch (e) {\n      console.error(e);\n    }\n  };\n\n  const fetchIncidents = async () => {\n    try {", content, flags=re.DOTALL)

with open(file_path, "w") as f: f.write(content)
print("Fixed Incidents.jsx corruption")

