file_path = r'E:\altrua-sre\frontend\src\Incidents.jsx'
with open(file_path, 'r') as f: content = f.read()
content = content.replace('import { AlertTriangle', 'import { AlertTriangle, Trash2')
fetch_func = '  const fetchIncidents = async () => {'
delete_func = '''  const deleteIncident = async (id) => {
    if (!window.confirm('Delete this incident report?')) return;
    try {
      const res = await fetch(http://localhost:8000/api/v1/incidents/, {
        method: 'DELETE',
        headers: { 'Authorization': Bearer  }
      });
      if (res.ok) {
        setIncidents(incidents.filter(inc => inc.id !== id));
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchIncidents = async () => {'''
content = content.replace(fetch_func, delete_func.replace('', '{id}').replace('', '{token}'))

target_node_old = '''                <div className="text-right">
                  <div className="text-[10px] font-bold uppercase tracking-widest text-neutral-500 mb-1">Target Node</div>
                  <div className="font-mono text-xs text-white bg-neutral-800 px-2 py-1 rounded">
                    {inc.server?.instance_id || inc.server_id.split("-")[0]}
                  </div>
                </div>'''

target_node_new = '''                <div className="text-right flex flex-col items-end">
                  <div className="text-[10px] font-bold uppercase tracking-widest text-neutral-500 mb-1">Target Node</div>
                  <div className="font-mono text-xs text-white bg-neutral-800 px-2 py-1 rounded">
                    {inc.server?.instance_id || inc.server_id.split("-")[0]}
                  </div>
                  <button onClick={() => deleteIncident(inc.id)} className="mt-3 text-xs text-neutral-600 hover:text-red-500 flex items-center gap-1 transition-colors">
                    <Trash2 size={12} /> Remove
                  </button>
                </div>'''
content = content.replace(target_node_old, target_node_new)
with open(file_path, 'w') as f: f.write(content)
print('Updated Incidents.jsx')
