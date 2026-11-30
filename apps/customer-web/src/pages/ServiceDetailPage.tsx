import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  estimatePrice,
  fetchService,
  type Estimate,
  type ServiceDetail,
} from '@/features/catalog/api'
import {
  EstimateGenerationGate,
  RouteIdentityGate,
  resolveEffectiveModel,
} from '@/features/catalog/estimate'
import { resolveMediaUrl } from '@/features/catalog/mediaUrl'

function estimateLabel(estimate: Estimate): string {
  if (!estimate.is_configured) return 'Pricing not configured'
  if (estimate.pricing_model === 'INSPECTION_BASED') return 'Inspection fee (not a final quote)'
  if (estimate.is_final) return 'Final catalogue price'
  if (estimate.pricing_model === 'STARTING_FROM') return 'Starting from (indicative)'
  if (estimate.pricing_model === 'HOURLY') return 'Hourly estimate (indicative)'
  return 'Indicative only'
}

export function ServiceDetailPage() {
  const { slug = '' } = useParams()
  const [service, setService] = useState<ServiceDetail | null>(null)
  const [variantId, setVariantId] = useState<number | null>(null)
  const [addonIds, setAddonIds] = useState<number[]>([])
  const [duration, setDuration] = useState(60)
  const [estimate, setEstimate] = useState<Estimate | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [estimating, setEstimating] = useState(false)
  const [galleryIndex, setGalleryIndex] = useState(0)
  const estimateGateRef = useRef(new EstimateGenerationGate())
  const routeGateRef = useRef(new RouteIdentityGate())
  const activeSlugRef = useRef(slug)

  activeSlugRef.current = slug

  useEffect(() => {
    if (!slug) return

    const routeGate = routeGateRef.current
    const estimateGate = estimateGateRef.current
    const { identity, slug: requestedSlug, signal } = routeGate.begin(slug)

    // Invalidate estimates and clear route-specific state for the new identity.
    estimateGate.invalidate()
    setService(null)
    setVariantId(null)
    setAddonIds([])
    setDuration(60)
    setEstimate(null)
    setEstimating(false)
    setError(null)
    setGalleryIndex(0)

    void fetchService(requestedSlug, { signal })
      .then((res) => {
        if (!routeGate.isCurrent(identity, requestedSlug, activeSlugRef.current)) {
          return
        }
        setService(res.data)
        setVariantId(res.data.variants[0]?.id ?? null)
        setGalleryIndex(0)
        setError(null)
      })
      .catch((err: unknown) => {
        if (routeGate.isAbortError(err)) return
        if (!routeGate.isCurrent(identity, requestedSlug, activeSlugRef.current)) {
          return
        }
        setService(null)
        setVariantId(null)
        setAddonIds([])
        setEstimate(null)
        setEstimating(false)
        setError('Service not found')
      })
  }, [slug])

  const effectiveModel = useMemo(
    () => (service ? resolveEffectiveModel(service, variantId) : null),
    [service, variantId],
  )

  function onEstimateInputChange(mutator: () => void) {
    estimateGateRef.current.invalidate()
    setEstimate(null)
    setEstimating(false)
    setError(null)
    mutator()
  }

  async function onEstimate() {
    if (!service) return
    // Guard: never estimate with a service that no longer matches the route.
    if (service.slug !== activeSlugRef.current) return
    if (effectiveModel == null) {
      setError('Pricing is unavailable for this selection')
      return
    }
    if (effectiveModel === 'HOURLY' && (!duration || duration < 1)) {
      setError('Duration is required for hourly pricing')
      return
    }
    const serviceId = service.id
    const { requestId, signal } = estimateGateRef.current.beginRequest()
    setEstimating(true)
    setError(null)
    setEstimate(null)
    try {
      const res = await estimatePrice(
        {
          service_id: serviceId,
          variant_id: variantId,
          addon_ids: addonIds,
          duration_minutes: effectiveModel === 'HOURLY' ? duration : null,
        },
        { signal },
      )
      if (!estimateGateRef.current.shouldApply(requestId)) return
      if (activeSlugRef.current !== service.slug) return
      const applied = estimateGateRef.current.applyIfCurrent(requestId, res.data)
      if (!applied.applied) return
      setEstimate(applied.value)
    } catch (err) {
      if (estimateGateRef.current.isAbortError(err)) return
      if (!estimateGateRef.current.shouldApply(requestId)) return
      setError('Could not calculate estimate')
    } finally {
      if (estimateGateRef.current.shouldApply(requestId)) {
        setEstimating(false)
      }
    }
  }

  if (!service) {
    return (
      <p className="mx-auto max-w-6xl px-4 py-10 text-sm text-graphite-600">
        {error ?? 'Loading…'}
      </p>
    )
  }

  const images = [
    ...(service.main_image_url
      ? [{ id: 0, image_url: service.main_image_url, alt_text: service.name }]
      : []),
    ...service.gallery,
  ]
  const activeImage = images[galleryIndex] ?? images[0]
  const pricingUnavailable = effectiveModel == null

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6">
      <div>
        <Link to="/services" className="text-sm text-brand-700">
          ← Services
        </Link>
        <p className="mt-3 text-xs uppercase tracking-wide text-brand-700">
          {service.category?.name}
        </p>
        <h1 className="mt-1 text-3xl font-semibold text-graphite-900">
          {service.name}
        </h1>
        <p className="mt-3 max-w-3xl text-graphite-600">
          {service.short_description}
        </p>
        <p className="mt-4 text-lg font-medium">
          {service.pricing?.label ?? 'Price on request'}
        </p>
      </div>

      {activeImage ? (
        <section className="space-y-3">
          <div className="overflow-hidden rounded-2xl border bg-graphite-50">
            <img
              src={resolveMediaUrl(activeImage.image_url) ?? undefined}
              alt={activeImage.alt_text ?? service.name}
              className="max-h-96 w-full object-cover"
              onError={(e) => {
                e.currentTarget.style.display = 'none'
              }}
            />
          </div>
          {images.length > 1 ? (
            <div className="flex gap-2 overflow-x-auto">
              {images.map((image, index) => (
                <button
                  key={`${image.id}-${index}`}
                  type="button"
                  className={`h-16 w-20 shrink-0 overflow-hidden rounded-lg border ${
                    index === galleryIndex
                      ? 'border-brand-600'
                      : 'border-graphite-200'
                  }`}
                  onClick={() => setGalleryIndex(index)}
                >
                  <img
                    src={resolveMediaUrl(image.image_url) ?? undefined}
                    alt={image.alt_text ?? ''}
                    className="h-full w-full object-cover"
                    onError={(e) => {
                      e.currentTarget.style.opacity = '0.3'
                    }}
                  />
                </button>
              ))}
            </div>
          ) : null}
        </section>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <section className="rounded-2xl border bg-white p-5">
            <h2 className="font-semibold">About</h2>
            <p className="mt-2 whitespace-pre-wrap text-sm text-graphite-700">
              {service.detailed_description}
            </p>
          </section>
          <section className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-2xl border bg-white p-5">
              <h2 className="font-semibold">Included</h2>
              <p className="mt-2 whitespace-pre-wrap text-sm text-graphite-700">
                {service.what_is_included || '—'}
              </p>
            </div>
            <div className="rounded-2xl border bg-white p-5">
              <h2 className="font-semibold">Excluded</h2>
              <p className="mt-2 whitespace-pre-wrap text-sm text-graphite-700">
                {service.what_is_excluded || '—'}
              </p>
            </div>
          </section>
          <section className="rounded-2xl border bg-white p-5">
            <h2 className="font-semibold">Preparation</h2>
            <p className="mt-2 whitespace-pre-wrap text-sm text-graphite-700">
              {service.preparation_instructions || '—'}
            </p>
          </section>
        </div>

        <aside className="h-fit space-y-4 rounded-2xl border bg-white p-5 shadow-sm">
          <h2 className="font-semibold">Price estimate</h2>
          {pricingUnavailable ? (
            <p className="text-sm text-graphite-600">
              Pricing is unavailable for this selection.
            </p>
          ) : null}
          {service.variants.length > 0 ? (
            <label className="block text-sm">
              Variant
              <select
                className="mt-1 w-full rounded-xl border px-3 py-2"
                value={variantId ?? ''}
                onChange={(e) => {
                  onEstimateInputChange(() => {
                    setVariantId(e.target.value ? Number(e.target.value) : null)
                  })
                }}
              >
                {service.variants.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.name}
                  </option>
                ))}
              </select>
            </label>
          ) : null}

          {service.addons.length > 0 ? (
            <div className="space-y-2 text-sm">
              <p className="font-medium">Add-ons</p>
              {service.addons.map((addon) => {
                const checked = addonIds.includes(addon.id)
                return (
                  <label key={addon.id} className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => {
                        onEstimateInputChange(() => {
                          setAddonIds((prev) =>
                            checked
                              ? prev.filter((id) => id !== addon.id)
                              : [...prev, addon.id],
                          )
                        })
                      }}
                    />
                    <span>
                      {addon.name} (₹{addon.price})
                    </span>
                  </label>
                )
              })}
            </div>
          ) : null}

          {effectiveModel === 'HOURLY' ? (
            <label className="block text-sm">
              Duration (minutes)
              <input
                type="number"
                min={1}
                step={15}
                className="mt-1 w-full rounded-xl border px-3 py-2"
                value={duration}
                onChange={(e) => {
                  onEstimateInputChange(() => {
                    setDuration(Number(e.target.value) || 0)
                  })
                }}
              />
            </label>
          ) : null}

          <button
            type="button"
            disabled={pricingUnavailable}
            onClick={() => void onEstimate()}
            className="w-full rounded-xl bg-brand-700 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-800 disabled:opacity-60"
          >
            {estimating ? 'Calculating…' : 'Get estimate'}
          </button>

          {estimating ? (
            <p className="text-sm text-graphite-500">Updating estimate…</p>
          ) : null}

          {estimate ? (
            <div className="rounded-xl bg-graphite-50 p-3 text-sm">
              <p className="font-medium">
                {estimate.estimated_subtotal
                  ? `₹${estimate.estimated_subtotal}`
                  : 'No numeric estimate'}
              </p>
              <p className="mt-1 text-graphite-600">{estimate.explanation}</p>
              {estimate.inspection_fee_credit_note ? (
                <p className="mt-2 text-xs text-graphite-500">
                  {estimate.inspection_fee_credit_note}
                </p>
              ) : null}
              {estimate.duration ? (
                <p className="mt-2 text-xs text-graphite-500">
                  Billable {estimate.duration.billable_minutes} min (requested{' '}
                  {estimate.duration.requested_minutes})
                </p>
              ) : null}
              <p className="mt-2 text-xs uppercase tracking-wide text-graphite-500">
                {estimateLabel(estimate)}
              </p>
            </div>
          ) : null}

          {error ? <p className="text-sm text-red-700">{error}</p> : null}

          <button
            type="button"
            disabled
            className="w-full cursor-not-allowed rounded-xl border border-graphite-200 px-4 py-2 text-sm text-graphite-400"
            title="Booking will be available in a later phase"
          >
            Booking coming soon
          </button>
        </aside>
      </div>
    </div>
  )
}
