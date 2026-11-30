import { FormEvent, useEffect, useState } from 'react'
import {
  createCategory,
  deleteCategory,
  listCategories,
  updateCategory,
} from '@/features/catalog/api'
import type { Category } from '@/features/catalog/types'

function slugify(value: string): string {
  return value
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
}

export function CategoriesPage() {
  const [rows, setRows] = useState<Category[]>([])
  const [q, setQ] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [name, setName] = useState('')
  const [slug, setSlug] = useState('')
  const [busy, setBusy] = useState(false)

  async function load() {
    setError(null)
    try {
      const res = await listCategories({ q: q || undefined, page: 1 })
      setRows(res.data)
    } catch {
      setError('Failed to load categories')
    }
  }

  useEffect(() => {
    void load()
  }, [])

  async function onCreate(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await createCategory({
        name,
        slug: slug || slugify(name),
        is_active: true,
        display_order: rows.length + 1,
      })
      setName('')
      setSlug('')
      await load()
    } catch {
      setError('Could not create category (check unique slug)')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-graphite-900">Categories</h1>
        <p className="mt-1 text-sm text-graphite-600">
          Manage top-level service categories.
        </p>
      </div>

      {error ? (
        <p className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </p>
      ) : null}

      <form
        onSubmit={onCreate}
        className="grid gap-3 rounded-2xl border border-graphite-200 bg-white p-5 sm:grid-cols-3"
      >
        <input
          className="rounded-xl border border-graphite-200 px-3 py-2 text-sm"
          placeholder="Name"
          value={name}
          onChange={(e) => {
            setName(e.target.value)
            setSlug(slugify(e.target.value))
          }}
          required
        />
        <input
          className="rounded-xl border border-graphite-200 px-3 py-2 text-sm"
          placeholder="Slug"
          value={slug}
          onChange={(e) => setSlug(e.target.value)}
          required
        />
        <button
          type="submit"
          disabled={busy}
          className="rounded-xl bg-brand-700 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-800 disabled:opacity-60"
        >
          Create category
        </button>
      </form>

      <div className="flex gap-2">
        <input
          className="w-full max-w-sm rounded-xl border border-graphite-200 px-3 py-2 text-sm"
          placeholder="Search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <button
          type="button"
          onClick={() => void load()}
          className="rounded-xl border border-graphite-200 px-4 py-2 text-sm"
        >
          Search
        </button>
      </div>

      <div className="overflow-hidden rounded-2xl border border-graphite-200 bg-white">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-graphite-50 text-graphite-600">
            <tr>
              <th className="px-4 py-3 font-medium">Name</th>
              <th className="px-4 py-3 font-medium">Slug</th>
              <th className="px-4 py-3 font-medium">Status</th>
              <th className="px-4 py-3 font-medium">Actions</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id} className="border-t border-graphite-100">
                <td className="px-4 py-3">{row.name}</td>
                <td className="px-4 py-3 text-graphite-600">{row.slug}</td>
                <td className="px-4 py-3">
                  {row.is_active ? 'Active' : 'Inactive'}
                </td>
                <td className="px-4 py-3 space-x-2">
                  <button
                    type="button"
                    className="text-brand-700"
                    onClick={() =>
                      void updateCategory(row.id, {
                        is_active: !row.is_active,
                      }).then(load)
                    }
                  >
                    {row.is_active ? 'Deactivate' : 'Activate'}
                  </button>
                  <button
                    type="button"
                    className="text-red-700"
                    onClick={() => {
                      if (window.confirm('Deactivate or delete this category?')) {
                        void deleteCategory(row.id).then(load)
                      }
                    }}
                  >
                    Remove
                  </button>
                </td>
              </tr>
            ))}
            {rows.length === 0 ? (
              <tr>
                <td className="px-4 py-8 text-graphite-500" colSpan={4}>
                  No categories yet.
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </div>
  )
}
