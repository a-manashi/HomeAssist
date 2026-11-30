import { useNavigate } from 'react-router-dom'
import { logout } from '@/lib/auth-api'
import { useAuthStore } from '@/store/auth-store'

export function Header() {
  const navigate = useNavigate()
  const user = useAuthStore((s) => s.user)
  const clearSession = useAuthStore((s) => s.clearSession)

  async function onLogout() {
    try {
      await logout()
    } catch {
      // ignore
    }
    clearSession()
    navigate('/login')
  }

  return (
    <header className="flex h-16 items-center justify-between border-b border-graphite-200 bg-white px-6">
      <div>
        <h1 className="text-sm font-semibold text-graphite-900">
          Operations overview
        </h1>
        <p className="text-xs text-graphite-500">
          Phase 2 · user management and authentication
        </p>
      </div>
      <div className="flex items-center gap-3">
        {user ? (
          <span className="text-xs text-graphite-600">{user.phone_number}</span>
        ) : null}
        <button
          type="button"
          onClick={() => void onLogout()}
          className="rounded-full bg-graphite-100 px-3 py-1 text-xs font-medium text-graphite-700 hover:bg-graphite-200"
        >
          Log out
        </button>
      </div>
    </header>
  )
}
