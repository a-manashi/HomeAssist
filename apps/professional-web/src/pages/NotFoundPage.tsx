import { Link } from 'react-router-dom'

export function NotFoundPage() {
  return (
    <div className="mx-auto flex max-w-lg flex-col items-center px-4 py-24 text-center">
      <p className="text-sm font-medium text-brand-700">404</p>
      <h1 className="mt-2 text-3xl font-semibold text-graphite-900">
        Page not found
      </h1>
      <p className="mt-3 text-graphite-600">
        The page you requested does not exist in the professional portal.
      </p>
      <Link
        to="/"
        className="mt-8 rounded-xl bg-brand-700 px-5 py-2.5 text-sm font-medium text-white hover:bg-brand-800"
      >
        Back to home
      </Link>
    </div>
  )
}
