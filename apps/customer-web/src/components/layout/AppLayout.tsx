import { Home } from 'lucide-react'
import { Link, Outlet, useNavigate } from 'react-router-dom'
import { logout } from '@/lib/auth-api'
import { useAuthStore } from '@/store/auth-store'

export function AppLayout() {
  const navigate = useNavigate()
  const user = useAuthStore((s) => s.user)
  const clearSession = useAuthStore((s) => s.clearSession)

  async function onLogout() {
    try {
      await logout()
    } catch {
      // still clear local session
    }
    clearSession()
    navigate('/login')
  }

  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b border-graphite-200 bg-white">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link to="/" className="flex items-center gap-2 text-brand-800">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-700 text-white">
              <Home className="h-5 w-5" aria-hidden />
            </span>
            <span className="text-lg font-semibold tracking-tight">
              HomeAssist
            </span>
          </Link>
          <div className="flex items-center gap-3">
            <Link
              to="/services"
              className="text-sm text-graphite-700 hover:text-brand-800"
            >
              Services
            </Link>
            <span className="rounded-full bg-brand-50 px-3 py-1 text-xs font-medium text-brand-800">
              Customer Portal
            </span>
            {user ? (
              <>
                <Link
                  to="/profile"
                  className="text-sm text-graphite-700 hover:text-brand-800"
                >
                  Profile
                </Link>
                <Link
                  to="/addresses"
                  className="text-sm text-graphite-700 hover:text-brand-800"
                >
                  Addresses
                </Link>
                <button
                  type="button"
                  onClick={() => void onLogout()}
                  className="text-sm font-medium text-graphite-700 hover:text-brand-800"
                >
                  Log out
                </button>
              </>
            ) : (
              <Link
                to="/login"
                className="text-sm font-medium text-brand-800 hover:underline"
              >
                Sign in
              </Link>
            )}
          </div>
        </div>
      </header>
      <main className="flex-1">
        <Outlet />
      </main>
      <footer className="border-t border-graphite-200 bg-white py-6 text-center text-sm text-graphite-500">
        HomeAssist · Kolkata · Phase 3 catalogue
      </footer>
    </div>
  )
}
