import { BrowserRouter, NavLink, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import CreaturesPage from './pages/CreaturesPage';
import MapsPage from './pages/MapsPage';
import EncountersPage from './pages/EncountersPage';

const qc = new QueryClient();

const NAV: { to: string; label: string; icon: string }[] = [
  { to: '/creatures', label: 'Creatures', icon: '⚔️' },
  { to: '/maps', label: 'Maps', icon: '🗺️' },
  { to: '/encounters', label: 'Encounters', icon: '🎲' },
];

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <div className="min-h-screen bg-gray-900 text-white flex">
          {/* Sidebar */}
          <nav className="w-52 bg-gray-950 border-r border-gray-800 flex flex-col">
            <div className="px-5 py-6 border-b border-gray-800">
              <h1 className="text-amber-400 font-bold text-lg leading-tight">⚔ D&D</h1>
              <p className="text-gray-500 text-xs mt-0.5">Combat Simulator</p>
            </div>
            <div className="flex flex-col gap-1 p-3 flex-1">
              {NAV.map(n => (
                <NavLink
                  key={n.to}
                  to={n.to}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                      isActive
                        ? 'bg-amber-900/40 text-amber-300 font-medium'
                        : 'text-gray-400 hover:text-white hover:bg-gray-800'
                    }`
                  }
                >
                  <span>{n.icon}</span>
                  {n.label}
                </NavLink>
              ))}
            </div>
            <div className="px-5 py-4 border-t border-gray-800 text-xs text-gray-600">
              D&D 5E rules engine
            </div>
          </nav>

          {/* Main content */}
          <main className="flex-1 overflow-auto">
            <Routes>
              <Route path="/" element={<EncountersPage />} />
              <Route path="/creatures" element={<CreaturesPage />} />
              <Route path="/maps" element={<MapsPage />} />
              <Route path="/encounters" element={<EncountersPage />} />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
