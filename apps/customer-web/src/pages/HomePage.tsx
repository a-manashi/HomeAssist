import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { MapPin, Shield } from 'lucide-react'
import {
  fetchCategories,
  fetchFeatured,
  type Category,
  type ServiceCard,
} from '@/features/catalog/api'
import { useAppStore } from '@/store/app-store'

export function HomePage() {
  const appName = useAppStore((state) => state.appName)
  const [categories, setCategories] = useState<Category[]>([])
  const [featured, setFeatured] = useState<ServiceCard[]>([])

  useEffect(() => {
    void Promise.all([fetchCategories(), fetchFeatured()])
      .then(([cats, feat]) => {
        setCategories(cats.data.slice(0, 6))
        setFeatured(feat.data.slice(0, 6))
      })
      .catch(() => {
        setCategories([])
        setFeatured([])
      })
  }, [])

  return (
    <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
      <section className="rounded-3xl border border-graphite-200 bg-white p-8 shadow-sm sm:p-12">
        <p className="text-sm font-medium uppercase tracking-wide text-brand-700">
          Trusted home services
        </p>
        <h1 className="mt-3 max-w-2xl text-4xl font-semibold tracking-tight text-graphite-900 sm:text-5xl">
          {appName}
        </h1>
        <p className="mt-4 max-w-2xl text-lg leading-relaxed text-graphite-600">
          Browse verified home service categories for Kolkata households. Get
          transparent catalogue estimates before booking arrives in a later
          phase.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            to="/services"
            className="inline-flex items-center rounded-xl bg-brand-700 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-800"
          >
            Browse services
          </Link>
          <span className="inline-flex items-center gap-2 rounded-xl bg-brand-50 px-4 py-2 text-sm text-brand-800">
            <MapPin className="h-4 w-4" aria-hidden />
            Kolkata launch
          </span>
          <span className="inline-flex items-center gap-2 rounded-xl bg-graphite-100 px-4 py-2 text-sm text-graphite-700">
            <Shield className="h-4 w-4" aria-hidden />
            Phase 3 catalogue
          </span>
        </div>
      </section>

      <section className="mt-10">
        <div className="mb-4 flex items-end justify-between">
          <h2 className="text-xl font-semibold text-graphite-900">Categories</h2>
          <Link to="/services" className="text-sm text-brand-700">
            View all
          </Link>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {categories.map((category) => (
            <Link
              key={category.id}
              to={`/categories/${category.slug}`}
              className="rounded-2xl border border-graphite-200 bg-white p-5 shadow-sm hover:border-brand-300"
            >
              <h3 className="font-semibold text-graphite-900">{category.name}</h3>
              <p className="mt-2 text-sm text-graphite-600">
                {category.short_description}
              </p>
            </Link>
          ))}
        </div>
      </section>

      <section className="mt-10">
        <h2 className="text-xl font-semibold text-graphite-900">
          Popular services
        </h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {featured.map((service) => (
            <Link
              key={service.id}
              to={`/services/${service.slug}`}
              className="rounded-2xl border border-graphite-200 bg-white p-5 shadow-sm"
            >
              <h3 className="font-semibold">{service.name}</h3>
              <p className="mt-2 text-sm text-graphite-600">
                {service.pricing?.label ?? 'See details'}
              </p>
            </Link>
          ))}
        </div>
      </section>
    </div>
  )
}
