import { FormEvent, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listUsers } from '@/lib/auth-api'
import type { AuthUser } from '@/store/auth-store'

export function UsersPage() {
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const [rows, setRows] = useState<AuthUser[]>([])
  const [total, setTotal] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const pageSize = 20

  async function load(nextPage = page, nextQ = q, nextStatus = status) {
    setError(null)
    try {
      const result = await listUsers({
        q: nextQ || undefined,
        status: nextStatus || undefined,
        page: nextPage,
        page_size: pageSize,
      })
      setRows(result.rows)
      setTotal(result.meta?.total ?? result.rows.length)
      setPage(nextPage)
    } catch {
      setError('Failed to load users.')
    }
  }

  useEffect(() => {
    void load(1)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function onSearch(event: FormEvent) {
    event.preventDefault()
    void load(1)
  }

  const totalPages = Math.max(1, Math.ceil(total / pageSize))

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-graphite-200 bg-white p-6 shadow-sm">
        <h2 className="text-2xl font-semibold text-graphite-900">Users</h2>
        <p className="mt-2 text-sm text-graphite-600">
          Search accounts and manage status. Admin bootstrap is CLI-only.
        </p>
        <form onSubmit={onSearch} className="mt-6 flex flex-wrap gap-3">
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Phone, name, or email"
            className="min-w-[220px] flex-1 rounded-xl border border-graphite-300 px-3 py-2 text-sm"
          />
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="rounded-xl border border-graphite-300 px-3 py-2 text-sm"
          >
            <option value="">All statuses</option>
            <option value="ACTIVE">ACTIVE</option>
            <option value="PENDING">PENDING</option>
            <option value="SUSPENDED">SUSPENDED</option>
            <option value="BLOCKED">BLOCKED</option>
            <option value="DEACTIVATED">DEACTIVATED</option>
          </select>
          <button
            type="submit"
            className="rounded-xl bg-brand-700 px-4 py-2 text-sm font-semibold text-white"
          >
            Search
          </button>
        </form>
      </section>

      {error ? <p className="text-sm text-red-600">{error}</p> : null}

      <div className="overflow-hidden rounded-2xl border border-graphite-200 bg-white">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-graphite-50 text-graphite-600">
            <tr>
              <th className="px-4 py-3 font-medium">ID</th>
              <th className="px-4 py-3 font-medium">Phone</th>
              <th className="px-4 py-3 font-medium">Name</th>
              <th className="px-4 py-3 font-medium">Status</th>
              <th className="px-4 py-3 font-medium">Roles</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id} className="border-t border-graphite-100">
                <td className="px-4 py-3">
                  <Link
                    to={`/users/${row.id}`}
                    className="font-medium text-brand-800 hover:underline"
                  >
                    {row.id}
                  </Link>
                </td>
                <td className="px-4 py-3">{row.phone_number}</td>
                <td className="px-4 py-3">{row.full_name ?? '—'}</td>
                <td className="px-4 py-3">{row.status}</td>
                <td className="px-4 py-3">{row.roles.join(', ')}</td>
              </tr>
            ))}
            {rows.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-graphite-500">
                  No users found.
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>

      <div className="flex items-center justify-between text-sm">
        <p className="text-graphite-500">
          Page {page} of {totalPages} · {total} total
        </p>
        <div className="flex gap-2">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => void load(page - 1)}
            className="rounded-xl border border-graphite-300 px-3 py-1.5 disabled:opacity-40"
          >
            Previous
          </button>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => void load(page + 1)}
            className="rounded-xl border border-graphite-300 px-3 py-1.5 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  )
}
