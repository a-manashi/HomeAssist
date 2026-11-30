import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  fetchCategory,
  fetchServices,
  fetchSubcategories,
  type ServiceCard,
} from '@/features/catalog/api'

export function CategoryPage() {
  const { slug = '' } = useParams()
  const [title, setTitle] = useState('')
  const [subs, setSubs] = useState<{ id: number; name: string; slug: string }[]>(
    [],
  )
  const [services, setServices] = useState<ServiceCard[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!slug) return
    void Promise.all([
      fetchCategory(slug),
      fetchSubcategories(slug),
      fetchServices({ category: slug }),
    ])
      .then(([cat, subRes, svc]) => {
        setTitle(cat.data.name)
        setSubs(subRes.data)
        setServices(svc.data)
      })
      .catch(() => setError('Category not found'))
  }, [slug])

  if (error) {
    return <p className="mx-auto max-w-6xl px-4 py-10 text-red-700">{error}</p>
  }

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6">
      <div>
        <Link to="/services" className="text-sm text-brand-700">
          ← All services
        </Link>
        <h1 className="mt-2 text-3xl font-semibold text-graphite-900">{title}</h1>
      </div>
      <section>
        <h2 className="text-lg font-semibold">Subcategories</h2>
        <div className="mt-3 flex flex-wrap gap-2">
          {subs.map((s) => (
            <Link
              key={s.id}
              to={`/services?category=${slug}&subcategory=${s.slug}`}
              className="rounded-full border border-graphite-200 px-3 py-1 text-sm hover:border-brand-400"
            >
              {s.name}
            </Link>
          ))}
        </div>
      </section>
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {services.map((service) => (
          <Link
            key={service.id}
            to={`/services/${service.slug}`}
            className="rounded-2xl border bg-white p-5 shadow-sm"
          >
            <h3 className="font-semibold">{service.name}</h3>
            <p className="mt-2 text-sm text-graphite-600">
              {service.pricing?.label ?? 'See details'}
            </p>
          </Link>
        ))}
      </section>
    </div>
  )
}
