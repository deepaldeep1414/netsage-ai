import { useEffect, useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import CommandPalette from './CommandPalette'

const links = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/cases/new', label: 'New Case' },
  { to: '/cases', label: 'All Cases' },
  { to: '/responsible-ai-log', label: 'Responsible AI Log' },
]

export default function Layout() {
  const [paletteOpen, setPaletteOpen] = useState(false)
  const navigate = useNavigate()

  // Global Ctrl+K / Cmd+K shortcut
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault()
        setPaletteOpen((o) => !o)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  return (
    <div className="min-h-screen flex flex-col bg-ink bg-grid-pattern">
      {/* Ambient hero glow */}
      <div className="fixed inset-0 bg-hero-gradient pointer-events-none" aria-hidden />

      {/* Command Palette */}
      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />

      {/* Glassmorphism header */}
      <header
        className="sticky top-0 z-50 border-b border-brand-500/10"
        style={{ background: 'rgba(8,12,24,0.75)', backdropFilter: 'blur(20px) saturate(180%)' }}
      >
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between gap-4">
          {/* Logo */}
          <div className="flex items-center gap-3 flex-shrink-0">
            <div
              className="h-9 w-9 rounded-xl flex items-center justify-center font-black text-white text-base select-none cursor-pointer"
              style={{
                background: 'linear-gradient(135deg, #6366f1 0%, #4f46e5 50%, #a855f7 100%)',
                boxShadow: '0 0 20px rgba(99,102,241,0.5), 0 2px 8px rgba(0,0,0,0.4)',
              }}
              onClick={() => navigate('/')}
            >
              N
            </div>
            <div>
              <div className="font-bold text-sm tracking-tight text-white leading-tight">NetSage AI</div>
              <div className="text-[10px] text-brand-300/70 leading-tight tracking-wide">Cisco troubleshooting · MVP</div>
            </div>
          </div>

          {/* Nav */}
          <nav className="flex items-center gap-1 flex-1 justify-center">
            {links.map((l) => (
              <NavLink
                key={l.to}
                to={l.to}
                end={l.end}
                className={({ isActive }) =>
                  `px-3.5 py-2 rounded-lg text-sm font-medium transition-all duration-200 whitespace-nowrap ${
                    isActive
                      ? 'nav-active'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-white/5'
                  }`
                }
              >
                {l.label}
              </NavLink>
            ))}
          </nav>

          {/* Search trigger */}
          <button
            id="open-command-palette"
            onClick={() => setPaletteOpen(true)}
            className="flex-shrink-0 flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm text-slate-500 transition-all duration-200 hover:text-slate-300"
            style={{ background: 'rgba(99,102,241,0.06)', border: '1px solid rgba(99,102,241,0.15)' }}
            title="Search (Ctrl+K)"
          >
            <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-4.35-4.35M17 11A6 6 0 1 1 5 11a6 6 0 0 1 12 0z" />
            </svg>
            <span className="hidden sm:inline text-xs">Search</span>
            <kbd className="hidden sm:inline text-[10px] bg-white/5 border border-white/8 rounded px-1 py-0.5">⌃K</kbd>
          </button>
        </div>
      </header>

      {/* Main content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-8 animate-fade-in">
        <Outlet />
      </main>

      {/* Footer */}
      <footer
        className="border-t border-brand-500/10 py-3 text-xs text-slate-600"
        style={{ background: 'rgba(8,12,24,0.9)' }}
      >
        <div className="max-w-7xl mx-auto px-4 flex items-center justify-between gap-4">
          <span className="inline-flex items-center gap-2">
            <span
              style={{ width: '6px', height: '6px', background: 'rgb(99,102,241)', display: 'inline-block', borderRadius: '50%', flexShrink: 0 }}
            />
            NetSage AI v4.2 — AI output is advisory only and requires human review before it is treated as final.
          </span>
          <span className="hidden sm:inline-flex items-center gap-3 text-slate-700 flex-shrink-0">
            <span className="flex items-center gap-1">
              <kbd className="bg-white/5 border border-white/8 rounded px-1.5 py-0.5">⌃K</kbd> search
            </span>
            <span className="flex items-center gap-1">
              <kbd className="bg-white/5 border border-white/8 rounded px-1.5 py-0.5">Esc</kbd> close
            </span>
          </span>
        </div>
      </footer>
    </div>
  )
}
