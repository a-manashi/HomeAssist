import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  getLoginHistory,
  getUser,
  updateUserStatus,
  type LoginHistoryRow,
} from '@/lib/auth-api'
import type { AuthUser } from '@/store/auth-store'

const STATUSES = [
  'ACTIVE',
  'PENDING',
  'SUSPENDED',
  'BLOCKED',
  'DEACTIVATED',
] as const

export function UserDetailPage() {
  const { userId } = useParams()
  const id = Number(userId)
  const [user, setUser] = useState<AuthUser | null>(null)
  const [history, setHistory] = useState<LoginHistoryRow[]>([])
  const [status, setStatus] = useState('ACTIVE')
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)

  useEffect(() => {
    if (!Number.isFinite(id)) return
    void (async () => {
      try {
        const [detail, hist] = await Promise.all([
          getUser(id),
          getLoginHistory(id),
        ])
        setUser(detail)
        setStatus(detail.status)
        setHistory(hist.rows)
      } catch {
        setError('Failed to load user.')
      }
    })()
  }, [id])

  async function onStatusChange() {
    if (!user) return
    if (
      !window.confirm(
        `Change status for user #${user.id} from ${user.status} to ${status}?`,
      )
    ) {
      return
    }
    setError(null)
    setMessage(null)
    try {
      const updated = await updateUserStatus(user.id, status)
      setUser(updated)
      setMessage('Status updated.')
    } catch {
      setError('Could not update status.')
    }
  }

  if (error && !user) {
    return <p className="text-sm text-red-600">{error}</p>
  }
  if (!user) {
    return <p className="text-sm text-graphite-500">Loading…</p>
  }

  return (
    <div className="space-y-6">
      <div>
        <Link to="/users" className="text-sm text-brand-700 hover:underline">
          ← Back to users
        </Link>
        <h2 className="mt-3 text-2xl font-semibold text-graphite-900">
          User #{user.id}
        </h2>
      </div>

      <section className="rounded-2xl border border-graphite-200 bg-white p-6 shadow-sm">
        <dl className="grid gap-3 text-sm sm:grid-cols-2">
          <div>
            <dt className="text-graphite-500">Phone</dt>
            <dd className="font-medium">{user.phone_number}</dd>
          </div>
          <div>
            <dt className="text-graphite-500">Name</dt>
            <dd className="font-medium">{user.full_name ?? '—'}</dd>
          </div>
          <div>
            <dt className="text-graphite-500">Email</dt>
            <dd className="font-medium">{user.email ?? '—'}</dd>
          </div>
          <div>
            <dt className="text-graphite-500">Roles</dt>
            <dd className="font-medium">{user.roles.join(', ')}</dd>
          </div>
          <div>
            <dt className="text-graphite-500">Current status</dt>
            <dd className="font-medium">{user.status}</dd>
          </div>
        </dl>

        <div className="mt-6 flex flex-wrap items-end gap-3">
          <label className="text-sm">
            New status
            <select
              value={status}
              onChange={(e) => setStatus(e.target.value)}
              className="mt-1 block rounded-xl border border-graphite-300 px-3 py-2"
            >
              {STATUSES.map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            onClick={() => void onStatusChange()}
            className="rounded-xl bg-brand-700 px-4 py-2 text-sm font-semibold text-white"
          >
            Update status
          </button>
        </div>
        {message ? <p className="mt-3 text-sm text-brand-700">{message}</p> : null}
        {error ? <p className="mt-3 text-sm text-red-600">{error}</p> : null}
      </section>

      <section className="rounded-2xl border border-graphite-200 bg-white p-6 shadow-sm">
        <h3 className="text-lg font-semibold text-graphite-900">Login history</h3>
        <div className="mt-4 overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="text-graphite-500">
              <tr>
                <th className="py-2 pr-4 font-medium">When</th>
                <th className="py-2 pr-4 font-medium">Event</th>
                <th className="py-2 pr-4 font-medium">Result</th>
                <th className="py-2 pr-4 font-medium">IP</th>
                <th className="py-2 font-medium">Reason</th>
              </tr>
            </thead>
            <tbody>
              {history.map((row) => (
                <tr key={row.id} className="border-t border-graphite-100">
                  <td className="py-2 pr-4">{row.created_at ?? '—'}</td>
                  <td className="py-2 pr-4">{row.event_type}</td>
                  <td className="py-2 pr-4">
                    {row.success ? 'success' : 'failed'}
                  </td>
                  <td className="py-2 pr-4">{row.ip_address ?? '—'}</td>
                  <td className="py-2">{row.failure_reason ?? '—'}</td>
                </tr>
              ))}
              {history.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-6 text-graphite-500">
                    No login events yet.
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
