file_path = r'E:\altrua-sre\frontend\src\CloudFleet.jsx'
with open(file_path, 'r') as f: content = f.read()

import_line = "import { Server, Key, Plus, ExternalLink, Activity } from 'lucide-react';"
content = content.replace(import_line, "import { Server, Key, Plus, ExternalLink, Activity, Trash2 } from 'lucide-react';")

fetch_servers = "  const fetchServers = async () => {"
delete_server = '''  const deleteServer = async (id) => {
    if (!window.confirm('Remove this server?')) return;
    try {
      const res = await fetch(http://localhost:8000/api/v1/cloud/servers/, {
        method: 'DELETE',
        headers: { 'Authorization': Bearer  }
      });
      if (res.ok) fetchServers();
    } catch (e) {
      console.error(e);
    }
  };

  const fetchServers = async () => {'''
content = content.replace(fetch_servers, delete_server.replace('', '{id}').replace('', '{token}'))

status_old = '''                    <span className="flex items-center gap-1.5 text-[10px] uppercase font-bold text-emerald-500">
                      <div className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-pulse"></div> {server.status}
                    </span>'''
status_new = '''                    <div className="flex items-center gap-4">
                      <span className={lex items-center gap-1.5 text-[10px] uppercase font-bold }>
                        <div className={w-1.5 h-1.5 rounded-full }></div> {server.status}
                      </span>
                      <button onClick={() => deleteServer(server.id)} className="text-neutral-500 hover:text-red-500" title="Remove Server">
                        <Trash2 size={14} />
                      </button>
                    </div>'''
content = content.replace(status_old, status_new)
with open(file_path, 'w') as f: f.write(content)
print('Updated CloudFleet.jsx')
