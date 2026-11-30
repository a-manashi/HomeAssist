import { useAuthStore } from '@/store/auth-store'

export function StatusPage() {
  const user = useAuthStore((s) => s.user)
  if (!user) return null

  return (
    <div className="mx-auto max-w-2xl px-4 py-10 sm:px-6">
      <h1 className="text-2xl font-semibold text-graphite-900">Account status</h1>
      <dl className="mt-6 space-y-3 rounded-2xl border border-graphite-200 bg-white p-5 text-sm">
        <div className="flex justify-between gap-4">
          <dt className="text-graphite-500">Status</dt>
          <dd className="font-medium text-graphite-900">{user.status}</dd>
        </div>
        <div className="flex justify-between gap-4">
          <dt className="text-graphite-500">Roles</dt>
          <dd className="font-medium text-graphite-900">
            {user.roles.join(', ')}
          </dd>
        </div>
        <div className="flex justify-between gap-4">
          <dt className="text-graphite-500">Phone verified</dt>
          <dd className="font-medium text-graphite-900">
            {user.is_phone_verified ? 'Yes' : 'No'}
          </dd>
        </div>
        <div className="flex justify-between gap-4">
          <dt className="text-graphite-500">Last login</dt>
          <dd className="font-medium text-graphite-900">
            {user.last_login_at ?? '—'}
          </dd>
        </div>
      </dl>
      <p className="mt-4 text-sm text-graphite-600">
        KYC, skills, and availability arrive in later phases.
      </p>
    </div>
  )
}
