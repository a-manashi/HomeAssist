import { FormEvent, useEffect, useState } from 'react'
import {
  createSubcategory,
  deleteSubcategory,
  listCategories,
  listSubcategories,
} from '@/features/catalog/api'
import type { Category, Subcategory } from '@/features/catalog/types'

function slugify(value: string): string {
  return value
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
}

export function SubcategoriesPage() {
  const [categories, setCategories] = useState<Category[]>([])
  const [rows, setRows] = useState<Subcategory[]>([])
  const [categoryId, setCategoryId] = useState<number | ''>('')
  const [name, setName] = useState('')
  const [error, setError] = useState<string | null>(null)

  async function load() {
    const [cats, subs] = await Promise.all([
      listCategories({ page: 1 }),
      listSubcategories({
        category_id: categoryId === '' ? undefined : categoryId,
        page: 1,
      }),
    ])
    setCategories(cats.data)
    setRows(subs.data)
  }

  useEffect(() => {
    void load().catch(() => setError('Failed to load subcategories'))
  }, [categoryId])

  async function onCreate(event: FormEvent) {
    event.preventDefault()
    if (categoryId === '') return
    try {
      await createSubcategory({
        category_id: categoryId,
        name,
        slug: slugify(name),
        is_active: true,
      })
      setName('')
      await load()
    } catch {
      setError('Could not create subcategory')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-graphite-900">Subcategories</h1>
        <p className="mt-1 text-sm text-graphite-600">
          Organize services under categories.
        </p>
      </div>
      {error ? <p className="text-sm text-red-700">{error}</p> : null}

      <form
        onSubmit={onCreate}
        className="grid gap-3 rounded-2xl border border-graphite-200 bg-white p-5 sm:grid-cols-3"
      >
        <select
          className="rounded-xl border border-graphite-200 px-3 py-2 text-sm"
          value={categoryId}
          onChange={(e) =>
            setCategoryId(e.target.value ? Number(e.target.value) : '')
          }
          required
        >
          <option value="">Select category</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        <input
          className="rounded-xl border border-graphite-200 px-3 py-2 text-sm"
          placeholder="Subcategory name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
        />
        <button
          type="submit"
          className="rounded-xl bg-brand-700 px-4 py-2 text-sm font-semibold text-white"
        >
          Create
        </button>
      </form>

      <div className="overflow-hidden rounded-2xl border border-graphite-200 bg-white">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-graphite-50 text-graphite-600">
            <tr>
              <th className="px-4 py-3">Name</th>
              <th className="px-4 py-3">Category</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id} className="border-t border-graphite-100">
                <td className="px-4 py-3">{row.name}</td>
                <td className="px-4 py-3">{row.category_name ?? row.category_id}</td>
                <td className="px-4 py-3">{row.is_active ? 'Active' : 'Inactive'}</td>
                <td className="px-4 py-3">
                  <button
                    type="button"
                    className="text-red-700"
                    onClick={() => {
                      if (window.confirm('Deactivate subcategory?')) {
                        void deleteSubcategory(row.id).then(load)
                      }
                    }}
                  >
                    Remove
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
