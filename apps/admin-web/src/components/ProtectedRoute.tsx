import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { Loading } from '@/components/Loading'
import { useAuthStore } from '@/store/auth-store'

const ADMIN_ROLES = ['ADMIN', 'SUPER_ADMIN']

export function ProtectedRoute() {
  const location = useLocation()
  const { accessToken, user, bootstrapped } = useAuthStore()

  if (!bootstrapped) {
    return <Loading label="Checking session…" />
  }

  if (!accessToken || !user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  if (!ADMIN_ROLES.some((role) => user.roles.includes(role))) {
    return <Navigate to="/access-denied" replace />
  }

  return <Outlet />
}
