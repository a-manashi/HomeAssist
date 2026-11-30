import { FormEvent, useEffect, useState } from 'react'
import { createArea, deleteArea, listAreas } from '@/features/catalog/api'
import type { ServiceArea } from '@/features/catalog/types'

function slugify(value: string): string {
  return value
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
}

export function AreasPage() {
  const [rows, setRows] = useState<ServiceArea[]>([])
  const [name, setName] = useState('')
  const [postal, setPostal] = useState('')
  const [error, setError] = useState<string | null>(null)

  async function load() {
    const res = await listAreas({ page: 1 })
    setRows(res.data)
  }

  useEffect(() => {
    void load().catch(() => setError('Failed to load areas'))
  }, [])

  async function onCreate(event: FormEvent) {
    event.preventDefault()
    try {
      await createArea({
        name,
        slug: slugify(name),
        city: 'Kolkata',
        state: 'West Bengal',
        country: 'India',
        postal_code: postal || null,
        is_active: true,
      })
      setName('')
      setPostal('')
      await load()
    } catch {
      setError('Could not create area')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-graphite-900">Service Areas</h1>
        <p className="mt-1 text-sm text-graphite-600">
          Kolkata localities used to filter catalogue availability.
        </p>
      </div>
      {error ? <p className="text-sm text-red-700">{error}</p> : null}
      <form
        onSubmit={onCreate}
        className="grid gap-3 rounded-2xl border bg-white p-5 sm:grid-cols-3"
      >
        <input
          className="rounded-xl border px-3 py-2 text-sm"
          placeholder="Area name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
        />
        <input
          className="rounded-xl border px-3 py-2 text-sm"
          placeholder="PIN (optional)"
          value={postal}
          onChange={(e) => setPostal(e.target.value)}
        />
        <button
          type="submit"
          className="rounded-xl bg-brand-700 px-4 py-2 text-sm font-semibold text-white"
        >
          Create area
        </button>
      </form>
      <div className="overflow-hidden rounded-2xl border bg-white">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-graphite-50 text-graphite-600">
            <tr>
              <th className="px-4 py-3">Name</th>
              <th className="px-4 py-3">City</th>
              <th className="px-4 py-3">PIN</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id} className="border-t">
                <td className="px-4 py-3">{row.name}</td>
                <td className="px-4 py-3">{row.city}</td>
                <td className="px-4 py-3">{row.postal_code ?? '—'}</td>
                <td className="px-4 py-3">{row.is_active ? 'Active' : 'Inactive'}</td>
                <td className="px-4 py-3">
                  <button
                    type="button"
                    className="text-red-700"
                    onClick={() => {
                      if (window.confirm('Deactivate area?')) {
                        void deleteArea(row.id).then(load)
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
