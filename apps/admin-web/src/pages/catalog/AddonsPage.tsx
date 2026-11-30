import { useEffect, useState } from 'react'
import { deleteAddon, listAddons } from '@/features/catalog/api'
import type { Addon } from '@/features/catalog/types'

export function AddonsPage() {
  const [rows, setRows] = useState<Addon[]>([])
  const [error, setError] = useState<string | null>(null)

  async function load() {
    const res = await listAddons({ page: 1 })
    setRows(res.data)
  }

  useEffect(() => {
    void load().catch(() => setError('Failed to load add-ons'))
  }, [])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-graphite-900">Add-ons</h1>
        <p className="mt-1 text-sm text-graphite-600">
          Optional fixed-price add-ons. Create them from a service editor.
        </p>
      </div>
      {error ? <p className="text-sm text-red-700">{error}</p> : null}
      <div className="overflow-hidden rounded-2xl border bg-white">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-graphite-50 text-graphite-600">
            <tr>
              <th className="px-4 py-3">Name</th>
              <th className="px-4 py-3">Service</th>
              <th className="px-4 py-3">Price</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id} className="border-t">
                <td className="px-4 py-3">{row.name}</td>
                <td className="px-4 py-3">#{row.service_id}</td>
                <td className="px-4 py-3">₹{row.price}</td>
                <td className="px-4 py-3">{row.is_active ? 'Active' : 'Inactive'}</td>
                <td className="px-4 py-3">
                  <button
                    type="button"
                    className="text-red-700"
                    onClick={() => {
                      if (window.confirm('Deactivate add-on?')) {
                        void deleteAddon(row.id).then(load)
                      }
                    }}
                  >
                    Deactivate
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
