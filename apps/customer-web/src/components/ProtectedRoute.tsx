import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { Loading } from '@/components/Loading'
import { useAuthStore } from '@/store/auth-store'

interface ProtectedRouteProps {
  requiredRoles?: string[]
}

export function ProtectedRoute({ requiredRoles }: ProtectedRouteProps) {
  const location = useLocation()
  const { accessToken, user, bootstrapped } = useAuthStore()

  if (!bootstrapped) {
    return <Loading label="Checking session…" />
  }

  if (!accessToken || !user) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: location.pathname, reason: 'auth_required' }}
      />
    )
  }

  if (
    requiredRoles &&
    requiredRoles.length > 0 &&
    !requiredRoles.some((role) => user.roles.includes(role))
  ) {
    return <Navigate to="/access-denied" replace />
  }

  return <Outlet />
}
