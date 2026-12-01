import { useState } from 'react';
import { Activity, ExternalLink, Maximize2 } from 'lucide-react';

export default function Observability() {
  const [fullscreen, setFullscreen] = useState(false);

  if (fullscreen) {
    return (
      <div className="fixed inset-0 z-[100] bg-black">
        <div className="absolute top-4 right-6 flex gap-4">
          <button 
            onClick={() => setFullscreen(false)}
            className="bg-neutral-900 border border-neutral-700 hover:bg-neutral-800 text-white px-4 py-2 rounded-md text-sm font-semibold transition-colors"
          >
            Exit Fullscreen
          </button>
        </div>
        <iframe 
          src="http://localhost:3000/?orgId=1&theme=dark" 
          className="w-full h-full border-0"
          title="Grafana Fullscreen"
        />
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-in fade-in max-w-7xl mx-auto">
      <header className="mb-6 flex justify-between items-end">
        <div>
          <h2 className="text-xl font-semibold text-white tracking-tight flex items-center gap-2">
            <Activity className="text-blue-500" size={20} /> Observability Mesh
          </h2>
          <p className="text-neutral-400 mt-1 text-sm">Real-time telemetry and metrics from your discovered cloud fleet.</p>
        </div>
        
        <div className="flex gap-3">
          <button 
            onClick={() => setFullscreen(true)}
            className="bg-black border border-neutral-800 hover:bg-neutral-900 text-white px-3 py-2 rounded-md text-xs font-semibold flex items-center gap-2 transition-colors"
          >
            <Maximize2 size={14} /> Fullscreen
          </button>
          <a 
            href="http://localhost:3000" 
            target="_blank" 
            rel="noopener noreferrer"
            className="bg-white hover:bg-neutral-200 text-black px-4 py-2 rounded-md text-xs font-semibold flex items-center gap-2 transition-colors"
          >
            Open in Grafana <ExternalLink size={14} />
          </a>
        </div>
      </header>

      <div className="grid grid-cols-1 gap-6">
        {/* Core Metrics Iframe */}
        <div className="bg-neutral-950 border border-neutral-800 rounded-lg p-2 h-[600px] shadow-2xl relative overflow-hidden group">
          <div className="absolute inset-0 bg-gradient-to-b from-transparent via-transparent to-black/20 pointer-events-none"></div>
          
          {/* 
            Note: We use localhost:3000 because your original sre-main docker-compose 
            runs Grafana on port 3000. This embeds it seamlessly into the enterprise UI. 
            The theme=dark parameter ensures it matches our Vercel styling.
          */}
          <iframe 
            src="http://localhost:3000/?orgId=1&theme=dark&kiosk" 
            className="w-full h-full border-0 rounded-md bg-[#111217]"
            title="Grafana Metrics"
          />
        </div>
      </div>
    </div>
  );
}
