import { Link } from 'react-router-dom'

export function AccessDeniedPage() {
  return (
    <div className="mx-auto max-w-md px-4 py-20 text-center">
      <h1 className="text-2xl font-semibold text-graphite-900">Access denied</h1>
      <p className="mt-3 text-sm text-graphite-600">
        This portal is only for registered professionals. Public self-signup as
        a professional is not available.
      </p>
      <Link
        to="/"
        className="mt-6 inline-block text-sm font-medium text-brand-700 hover:underline"
      >
        Back to home
      </Link>
    </div>
  )
}
