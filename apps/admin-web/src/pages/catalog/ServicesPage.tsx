import { FormEvent, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Pagination } from '@/components/Pagination'
import {
  createService,
  deleteService,
  listServices,
  listSubcategories,
  updateService,
} from '@/features/catalog/api'
import type { ServiceListItem, Subcategory } from '@/features/catalog/types'

const PAGE_SIZE = 20

function slugify(value: string): string {
  return value
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
}

export function ServicesPage() {
  const [rows, setRows] = useState<ServiceListItem[]>([])
  const [subs, setSubs] = useState<Subcategory[]>([])
  const [name, setName] = useState('')
  const [subcategoryId, setSubcategoryId] = useState<number | ''>('')
  const [everywhere, setEverywhere] = useState(true)
  const [q, setQ] = useState('')
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const [error, setError] = useState<string | null>(null)

  async function load(nextPage = page) {
    const [services, subcategories] = await Promise.all([
      listServices({ q: q || undefined, page: nextPage }),
      listSubcategories({ page: 1 }),
    ])
    setRows(services.data)
    setTotal(services.meta?.total ?? services.data.length)
    setSubs(subcategories.data)
    setPage(nextPage)
  }

  useEffect(() => {
    void load(1).catch(() => setError('Failed to load services'))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function onCreate(event: FormEvent) {
    event.preventDefault()
    if (subcategoryId === '') return
    try {
      setError(null)
      await createService({
        subcategory_id: subcategoryId,
        name,
        slug: slugify(name),
        short_description: name,
        is_active: true,
        is_published: false,
        available_everywhere: everywhere,
      })
      setName('')
      await load(1)
    } catch {
      setError('Could not create service')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-graphite-900">Services</h1>
        <p className="mt-1 text-sm text-graphite-600">
          Draft, publish, and feature catalogue services.
        </p>
      </div>
      {error ? <p className="text-sm text-red-700">{error}</p> : null}

      <form
        onSubmit={onCreate}
        className="grid gap-3 rounded-2xl border border-graphite-200 bg-white p-5 lg:grid-cols-4"
      >
        <select
          className="rounded-xl border border-graphite-200 px-3 py-2 text-sm"
          value={subcategoryId}
          onChange={(e) =>
            setSubcategoryId(e.target.value ? Number(e.target.value) : '')
          }
          required
        >
          <option value="">Subcategory</option>
          {subs.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </select>
        <input
          className="rounded-xl border border-graphite-200 px-3 py-2 text-sm lg:col-span-2"
          placeholder="Service name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
        />
        <label className="flex items-center gap-2 text-sm lg:col-span-4">
          <input
            type="checkbox"
            checked={everywhere}
            onChange={(e) => setEverywhere(e.target.checked)}
          />
          Available everywhere (required for public discovery unless areas are
          assigned on the edit page)
        </label>
        <button
          type="submit"
          className="rounded-xl bg-brand-700 px-4 py-2 text-sm font-semibold text-white"
        >
          Create draft
        </button>
      </form>

      <div className="flex gap-2">
        <input
          className="w-full max-w-sm rounded-xl border border-graphite-200 px-3 py-2 text-sm"
          placeholder="Search services"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <button
          type="button"
          className="rounded-xl border px-4 py-2 text-sm"
          onClick={() => void load(1)}
        >
          Search
        </button>
      </div>

      <div className="overflow-hidden rounded-2xl border border-graphite-200 bg-white">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-graphite-50 text-graphite-600">
            <tr>
              <th className="px-4 py-3">Service</th>
              <th className="px-4 py-3">Pricing</th>
              <th className="px-4 py-3">Flags</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id} className="border-t border-graphite-100">
                <td className="px-4 py-3">
                  <div className="font-medium">{row.name}</div>
                  <div className="text-xs text-graphite-500">{row.slug}</div>
                </td>
                <td className="px-4 py-3">{row.pricing?.label ?? '—'}</td>
                <td className="px-4 py-3 text-xs">
                  {row.is_published ? 'Published' : 'Draft'} ·{' '}
                  {row.is_active ? 'Active' : 'Inactive'}
                  {row.is_featured ? ' · Featured' : ''}
                </td>
                <td className="space-x-2 px-4 py-3">
                  <Link className="text-brand-700" to={`/catalog/services/${row.id}`}>
                    Edit
                  </Link>
                  <button
                    type="button"
                    className="text-brand-700"
                    onClick={() =>
                      void updateService(row.id, {
                        is_published: !row.is_published,
                      })
                        .then(() => load(page))
                        .catch(() =>
                          setError(
                            'Publish failed — ensure active pricing and area coverage exist',
                          ),
                        )
                    }
                  >
                    {row.is_published ? 'Unpublish' : 'Publish'}
                  </button>
                  <button
                    type="button"
                    className="text-red-700"
                    onClick={() => {
                      if (window.confirm('Deactivate this service?')) {
                        void deleteService(row.id).then(() => load(page))
                      }
                    }}
                  >
                    Deactivate
                  </button>
                </td>
              </tr>
            ))}
            {rows.length === 0 ? (
              <tr>
                <td className="px-4 py-8 text-graphite-500" colSpan={4}>
                  No services on this page.
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
      <Pagination
        page={page}
        pageSize={PAGE_SIZE}
        total={total}
        onChange={(next) => void load(next)}
      />
    </div>
  )
}
