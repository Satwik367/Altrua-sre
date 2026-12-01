import os

filepath = r"C:\Users\ARITRA\Downloads\aether-enterprise\frontend\src\Chaos.jsx"

with open(filepath, "r", encoding="utf-8") as f:
    content = f.read()

target = '<div className="flex flex-col gap-3">'
new_button = """<div className="flex flex-col gap-3">
            <div className="bg-neutral-950 border border-neutral-800 rounded-lg p-5 flex items-start justify-between">
              <div className="flex gap-4">
                <div className="mt-1 p-2 bg-red-500/10 text-red-500 rounded-md">
                  <Skull size={20} />
                </div>
                <div>
                  <h4 className="text-white font-medium text-sm">Total Node Crash</h4>
                  <p className="text-neutral-500 text-xs mt-1 max-w-xs">Simulates complete hardware failure. AI must provision a brand new replacement instance.</p>
                </div>
              </div>
              <button 
                onClick={() => handleInject('node_crash', 'Total Node Crash')}
                disabled={injecting !== null}
                className="bg-neutral-900 border border-red-900/50 hover:bg-red-900/30 hover:border-red-500/50 text-red-400 text-xs font-semibold px-4 py-2 rounded-md transition-colors disabled:opacity-50"
              >
                {injecting === 'node_crash' ? "Injecting..." : "Inject Fault"}
              </button>
            </div>
"""

if target in content and "Total Node Crash" not in content:
    content = content.replace(target, new_button)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print("Successfully injected the Total Node Crash button!")
else:
    print("Button already exists or target not found.")
