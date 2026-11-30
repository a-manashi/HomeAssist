import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Pagination } from '@/components/Pagination'
import {
  fetchAreas,
  fetchCategories,
  fetchServices,
  searchServices,
  type Area,
  type Category,
  type ServiceCard,
} from '@/features/catalog/api'

const PAGE_SIZE = 12

export function ServicesPage() {
  const [params, setParams] = useSearchParams()
  const [categories, setCategories] = useState<Category[]>([])
  const [areas, setAreas] = useState<Area[]>([])
  const [services, setServices] = useState<ServiceCard[]>([])
  const [total, setTotal] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [searchInput, setSearchInput] = useState(params.get('q') ?? '')
  const requestId = useRef(0)

  const q = params.get('q') ?? ''
  const category = params.get('category') ?? ''
  const subcategory = params.get('subcategory') ?? ''
  const area = params.get('area') ?? ''
  const page = Math.max(1, Number(params.get('page') ?? '1') || 1)

  const queryKey = useMemo(
    () => `${q}|${category}|${subcategory}|${area}|${page}`,
    [q, category, subcategory, area, page],
  )

  useEffect(() => {
    void Promise.all([fetchCategories(), fetchAreas()])
      .then(([cats, areaRes]) => {
        setCategories(cats.data)
        setAreas(areaRes.data)
      })
      .catch(() => setError('Failed to load filters'))
  }, [])

  useEffect(() => {
    setSearchInput(q)
  }, [q])

  useEffect(() => {
    const handle = window.setTimeout(() => {
      const next = new URLSearchParams(params)
      if (searchInput) next.set('q', searchInput)
      else next.delete('q')
      if ((params.get('q') ?? '') !== searchInput) {
        next.delete('page')
        setParams(next)
      }
    }, 300)
    return () => window.clearTimeout(handle)
    // eslint-disable-next-line react-hooks/exhaustive-deps -- debounce search text only
  }, [searchInput])

  useEffect(() => {
    const current = ++requestId.current
    setLoading(true)
    setError(null)
    const loader = q
      ? searchServices({
          q,
          area: area || undefined,
          category: category || undefined,
          subcategory: subcategory || undefined,
          page,
          page_size: PAGE_SIZE,
        })
      : fetchServices({
          category: category || undefined,
          subcategory: subcategory || undefined,
          area: area || undefined,
          page,
          page_size: PAGE_SIZE,
        })
    void loader
      .then((res) => {
        if (current !== requestId.current) return
        setServices(res.data)
        setTotal(res.meta?.total ?? res.data.length)
      })
      .catch(() => {
        if (current !== requestId.current) return
        setError('Failed to load services')
        setServices([])
        setTotal(0)
      })
      .finally(() => {
        if (current === requestId.current) setLoading(false)
      })
  }, [queryKey, q, category, subcategory, area, page])

  function updateFilter(key: string, value: string) {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key === 'category') next.delete('subcategory')
    next.delete('page')
    setParams(next)
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-10 sm:px-6">
      <div>
        <h1 className="text-3xl font-semibold text-graphite-900">Services</h1>
        <p className="mt-2 text-graphite-600">
          Browse HomeAssist catalogue offerings in Kolkata. Booking comes in a
          later phase. “All service areas” shows services available everywhere
          or linked to at least one active area.
        </p>
      </div>

      <div className="grid gap-3 rounded-2xl border border-graphite-200 bg-white p-4 sm:grid-cols-3">
        <input
          className="rounded-xl border border-graphite-200 px-3 py-2 text-sm"
          placeholder="Search services"
          value={searchInput}
          onChange={(e) => setSearchInput(e.target.value)}
        />
        <select
          className="rounded-xl border border-graphite-200 px-3 py-2 text-sm"
          value={category}
          onChange={(e) => updateFilter('category', e.target.value)}
        >
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.slug}>
              {c.name}
            </option>
          ))}
        </select>
        <select
          className="rounded-xl border border-graphite-200 px-3 py-2 text-sm"
          value={area}
          onChange={(e) => updateFilter('area', e.target.value)}
        >
          <option value="">All service areas</option>
          {areas.map((a) => (
            <option key={a.id} value={a.slug}>
              {a.name}
            </option>
          ))}
        </select>
      </div>

      {subcategory ? (
        <p className="text-sm text-graphite-500">
          Filtered by subcategory <code>{subcategory}</code>.{' '}
          <button
            type="button"
            className="text-brand-700"
            onClick={() => updateFilter('subcategory', '')}
          >
            Clear
          </button>
        </p>
      ) : null}

      {error ? <p className="text-sm text-red-700">{error}</p> : null}
      {loading ? (
        <p className="text-sm text-graphite-500">Loading services…</p>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {services.map((service) => (
          <Link
            key={service.id}
            to={`/services/${service.slug}`}
            className="rounded-2xl border border-graphite-200 bg-white p-5 shadow-sm transition hover:border-brand-300"
          >
            <p className="text-xs uppercase tracking-wide text-brand-700">
              {service.category?.name ?? 'Service'}
            </p>
            <h2 className="mt-2 text-lg font-semibold text-graphite-900">
              {service.name}
            </h2>
            <p className="mt-2 line-clamp-2 text-sm text-graphite-600">
              {service.short_description}
            </p>
            <p className="mt-4 text-sm font-medium text-graphite-900">
              {service.pricing?.label ?? 'Price on request'}
            </p>
          </Link>
        ))}
      </div>
      {!loading && services.length === 0 ? (
        <p className="rounded-2xl border border-dashed border-graphite-300 p-8 text-center text-sm text-graphite-500">
          No services match these filters.
        </p>
      ) : null}

      <Pagination
        page={page}
        pageSize={PAGE_SIZE}
        total={total}
        onChange={(nextPage) => {
          const next = new URLSearchParams(params)
          if (nextPage <= 1) next.delete('page')
          else next.set('page', String(nextPage))
          setParams(next)
        }}
      />
    </div>
  )
}
