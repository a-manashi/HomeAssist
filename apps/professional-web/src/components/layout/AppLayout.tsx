import { Briefcase } from 'lucide-react'
import { Link, Outlet } from 'react-router-dom'

export function AppLayout() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b border-graphite-200 bg-white">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link to="/" className="flex items-center gap-2 text-brand-800">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-700 text-white">
              <Briefcase className="h-5 w-5" aria-hidden />
            </span>
            <span className="text-lg font-semibold tracking-tight">
              HomeAssist
            </span>
          </Link>
          <span className="rounded-full bg-brand-50 px-3 py-1 text-xs font-medium text-brand-800">
            Professional Portal
          </span>
        </div>
      </header>
      <main className="flex-1">
        <Outlet />
      </main>
      <footer className="border-t border-graphite-200 bg-white py-6 text-center text-sm text-graphite-500">
        HomeAssist Professionals · Kolkata · Phase 1 foundation
      </footer>
    </div>
  )
}
