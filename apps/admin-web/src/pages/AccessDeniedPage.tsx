import { Link } from 'react-router-dom'

export function AccessDeniedPage() {
  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <div className="max-w-md text-center">
        <h1 className="text-2xl font-semibold text-graphite-900">Access denied</h1>
        <p className="mt-3 text-sm text-graphite-600">
          Admin console requires ADMIN or SUPER_ADMIN. Create a super admin with
          the trusted CLI.
        </p>
        <Link
          to="/login"
          className="mt-6 inline-block text-sm font-medium text-brand-700 hover:underline"
        >
          Back to login
        </Link>
      </div>
    </div>
  )
}
