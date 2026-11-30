import { FormEvent, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  createAddon,
  createPricing,
  createVariant,
  getService,
  listAreas,
  updateService,
  uploadCatalogMedia,
} from '@/features/catalog/api'
import { resolveMediaUrl, toStorageMediaPath } from '@/features/catalog/mediaUrl'
import type { ServiceArea } from '@/features/catalog/types'

type Detail = {
  id: number
  name: string
  slug: string
  short_description: string | null
  detailed_description: string | null
  what_is_included: string | null
  what_is_excluded: string | null
  preparation_instructions: string | null
  main_image_url: string | null
  is_featured: boolean
  is_published: boolean
  is_active: boolean
  available_everywhere: boolean
  gallery: { id: number; image_url: string; alt_text: string | null }[]
  areas: { id: number; name: string; slug: string; is_active: boolean }[]
  variants: { id: number; name: string; is_active: boolean }[]
  addons: { id: number; name: string; price: string }[]
  pricing_configs: {
    id: number
    pricing_model: string
    amount: string | null
    variant_id: number | null
    is_active: boolean
  }[] | null
}

const ALLOWED_TYPES = new Set([
  'image/jpeg',
  'image/png',
  'image/webp',
  'image/gif',
])

export function ServiceEditPage() {
  const { serviceId } = useParams()
  const id = Number(serviceId)
  const [detail, setDetail] = useState<Detail | null>(null)
  const [allAreas, setAllAreas] = useState<ServiceArea[]>([])
  const [selectedAreaIds, setSelectedAreaIds] = useState<number[]>([])
  const [galleryUrls, setGalleryUrls] = useState<string[]>([])
  const [error, setError] = useState<string | null>(null)
  const [uploading, setUploading] = useState(false)
  const [variantName, setVariantName] = useState('')
  const [addonName, setAddonName] = useState('')
  const [addonPrice, setAddonPrice] = useState('99.00')
  const [pricingModel, setPricingModel] = useState('FIXED')
  const [amount, setAmount] = useState('499.00')
  const [pricingTarget, setPricingTarget] = useState<'service' | number>('service')

  async function load() {
    const [res, areas] = await Promise.all([
      getService(id),
      listAreas({ page: 1 }),
    ])
    const data = res.data as Detail
    setDetail(data)
    setAllAreas(areas.data)
    setSelectedAreaIds(data.areas?.map((a) => a.id) ?? [])
    setGalleryUrls(data.gallery?.map((g) => g.image_url) ?? [])
  }

  useEffect(() => {
    if (!Number.isFinite(id)) {
      setError('Invalid service id')
      return
    }
    setError(null)
    void load().catch(() => setError('Failed to load service'))
  }, [id])

  async function saveBasics(event: FormEvent) {
    event.preventDefault()
    if (!detail) return
    if (!detail.available_everywhere && selectedAreaIds.length === 0) {
      setError('Select at least one service area, or enable available everywhere')
      return
    }
    try {
      setError(null)
      await updateService(detail.id, {
        name: detail.name,
        short_description: detail.short_description,
        detailed_description: detail.detailed_description,
        what_is_included: detail.what_is_included,
        what_is_excluded: detail.what_is_excluded,
        preparation_instructions: detail.preparation_instructions,
        main_image_url: detail.main_image_url
          ? toStorageMediaPath(detail.main_image_url)
          : detail.main_image_url,
        is_featured: detail.is_featured,
        is_published: detail.is_published,
        is_active: detail.is_active,
        available_everywhere: detail.available_everywhere,
        area_ids: detail.available_everywhere ? [] : selectedAreaIds,
        gallery_urls: galleryUrls.map(toStorageMediaPath),
      })
      await load()
    } catch {
      setError('Save failed — check pricing/areas before publishing')
    }
  }

  async function onUpload(file: File, asPrimary: boolean) {
    if (!ALLOWED_TYPES.has(file.type)) {
      setError('Only JPEG, PNG, WebP, or GIF images are allowed')
      return
    }
    if (file.size > 5 * 1024 * 1024) {
      setError('Image must be 5 MB or smaller')
      return
    }
    setUploading(true)
    setError(null)
    try {
      const res = await uploadCatalogMedia(file)
      const url = toStorageMediaPath(res.data.url)
      if (asPrimary && detail) {
        setDetail({ ...detail, main_image_url: url })
      } else {
        setGalleryUrls((prev) => [...prev, url])
      }
    } catch {
      setError('Upload failed — file may be invalid or too large')
    } finally {
      setUploading(false)
    }
  }

  if (!detail) {
    return <p className="text-sm text-graphite-600">{error ?? 'Loading…'}</p>
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <div>
          <Link to="/catalog/services" className="text-sm text-brand-700">
            ← Services
          </Link>
          <h1 className="mt-2 text-2xl font-semibold text-graphite-900">
            {detail.name}
          </h1>
        </div>
        <span className="rounded-full bg-graphite-100 px-3 py-1 text-xs">
          {detail.is_published ? 'Published' : 'Draft'}
        </span>
      </div>
      {error ? <p className="text-sm text-red-700">{error}</p> : null}

      <form
        onSubmit={saveBasics}
        className="space-y-4 rounded-2xl border border-graphite-200 bg-white p-5"
      >
        <h2 className="font-semibold text-graphite-900">Basics & availability</h2>
        <input
          className="w-full rounded-xl border px-3 py-2 text-sm"
          value={detail.name}
          onChange={(e) => setDetail({ ...detail, name: e.target.value })}
        />
        <textarea
          className="w-full rounded-xl border px-3 py-2 text-sm"
          rows={3}
          placeholder="Short description"
          value={detail.short_description ?? ''}
          onChange={(e) =>
            setDetail({ ...detail, short_description: e.target.value })
          }
        />
        <textarea
          className="w-full rounded-xl border px-3 py-2 text-sm"
          rows={4}
          placeholder="Detailed description"
          value={detail.detailed_description ?? ''}
          onChange={(e) =>
            setDetail({ ...detail, detailed_description: e.target.value })
          }
        />
        <textarea
          className="w-full rounded-xl border px-3 py-2 text-sm"
          rows={3}
          placeholder="What's included"
          value={detail.what_is_included ?? ''}
          onChange={(e) =>
            setDetail({ ...detail, what_is_included: e.target.value })
          }
        />
        <textarea
          className="w-full rounded-xl border px-3 py-2 text-sm"
          rows={3}
          placeholder="What's excluded"
          value={detail.what_is_excluded ?? ''}
          onChange={(e) =>
            setDetail({ ...detail, what_is_excluded: e.target.value })
          }
        />

        <div className="grid gap-3 sm:grid-cols-2">
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={detail.is_featured}
              onChange={(e) =>
                setDetail({ ...detail, is_featured: e.target.checked })
              }
            />
            Featured
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={detail.is_published}
              onChange={(e) =>
                setDetail({ ...detail, is_published: e.target.checked })
              }
            />
            Published
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={detail.is_active}
              onChange={(e) =>
                setDetail({ ...detail, is_active: e.target.checked })
              }
            />
            Active
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={detail.available_everywhere}
              onChange={(e) =>
                setDetail({ ...detail, available_everywhere: e.target.checked })
              }
            />
            Available everywhere
          </label>
        </div>

        {!detail.available_everywhere ? (
          <div className="space-y-2 rounded-xl border border-graphite-100 p-3">
            <p className="text-sm font-medium">Service areas (required)</p>
            <div className="grid gap-2 sm:grid-cols-2">
              {allAreas
                .filter((a) => a.is_active)
                .map((area) => {
                  const checked = selectedAreaIds.includes(area.id)
                  return (
                    <label key={area.id} className="flex items-center gap-2 text-sm">
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() =>
                          setSelectedAreaIds((prev) =>
                            checked
                              ? prev.filter((x) => x !== area.id)
                              : [...prev, area.id],
                          )
                        }
                      />
                      {area.name}
                    </label>
                  )
                })}
            </div>
          </div>
        ) : null}

        <div className="space-y-3 rounded-xl border border-graphite-100 p-3">
          <p className="text-sm font-medium">Images</p>
          {detail.main_image_url ? (
            <img
              src={resolveMediaUrl(detail.main_image_url) ?? undefined}
              alt="Primary"
              className="h-28 w-40 rounded-lg object-cover"
            />
          ) : null}
          <label className="block text-sm">
            Primary image
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp,image/gif"
              className="mt-1 block w-full text-sm"
              disabled={uploading}
              onChange={(e) => {
                const file = e.target.files?.[0]
                if (file) void onUpload(file, true)
              }}
            />
          </label>
          <label className="block text-sm">
            Add gallery image
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp,image/gif"
              className="mt-1 block w-full text-sm"
              disabled={uploading}
              onChange={(e) => {
                const file = e.target.files?.[0]
                if (file) void onUpload(file, false)
              }}
            />
          </label>
          {uploading ? (
            <p className="text-xs text-graphite-500">Uploading…</p>
          ) : null}
          <div className="flex flex-wrap gap-2">
            {galleryUrls.map((url) => (
              <div key={url} className="relative">
                <img
                  src={resolveMediaUrl(url) ?? undefined}
                  alt=""
                  className="h-20 w-24 rounded object-cover"
                />
                <button
                  type="button"
                  className="absolute right-1 top-1 rounded bg-white/90 px-1 text-xs text-red-700"
                  onClick={() =>
                    setGalleryUrls((prev) => prev.filter((u) => u !== url))
                  }
                >
                  Remove
                </button>
              </div>
            ))}
          </div>
        </div>

        <button
          type="submit"
          className="rounded-xl bg-brand-700 px-4 py-2 text-sm font-semibold text-white"
        >
          Save service
        </button>
      </form>

      <section className="rounded-2xl border border-graphite-200 bg-white p-5">
        <h2 className="font-semibold">Variants</h2>
        <ul className="mt-3 space-y-1 text-sm">
          {detail.variants.map((v) => (
            <li key={v.id}>
              {v.name} {v.is_active ? '' : '(inactive)'}
            </li>
          ))}
        </ul>
        <form
          className="mt-3 flex gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            void createVariant({
              service_id: detail.id,
              name: variantName,
              is_active: true,
            })
              .then(() => {
                setVariantName('')
                return load()
              })
              .catch(() => setError('Variant create failed'))
          }}
        >
          <input
            className="flex-1 rounded-xl border px-3 py-2 text-sm"
            value={variantName}
            onChange={(e) => setVariantName(e.target.value)}
            placeholder="Variant name"
            required
          />
          <button type="submit" className="rounded-xl border px-3 py-2 text-sm">
            Add
          </button>
        </form>
      </section>

      <section className="rounded-2xl border border-graphite-200 bg-white p-5">
        <h2 className="font-semibold">Pricing</h2>
        <ul className="mt-3 space-y-1 text-sm">
          {(detail.pricing_configs ?? []).map((p) => (
            <li key={p.id}>
              {p.pricing_model} {p.amount ? `₹${p.amount}` : ''}{' '}
              {p.variant_id ? `(variant ${p.variant_id})` : '(service)'}{' '}
              {p.is_active ? '' : '(inactive)'}
            </li>
          ))}
        </ul>
        <form
          className="mt-3 grid gap-2 sm:grid-cols-4"
          onSubmit={(e) => {
            e.preventDefault()
            const body: Record<string, unknown> = {
              pricing_model: pricingModel,
              is_active: true,
            }
            if (pricingTarget === 'service') body.service_id = detail.id
            else body.variant_id = pricingTarget
            if (pricingModel === 'FIXED' || pricingModel === 'STARTING_FROM') {
              body.amount = amount
            } else if (pricingModel === 'HOURLY') {
              body.hourly_rate = amount
              body.min_duration_minutes = 60
              body.billing_increment_minutes = 30
            } else {
              body.inspection_fee = amount
              body.inspection_fee_credited = true
            }
            void createPricing(body)
              .then(load)
              .catch(() =>
                setError(
                  'Pricing create failed (deactivate existing active pricing first)',
                ),
              )
          }}
        >
          <select
            className="rounded-xl border px-3 py-2 text-sm"
            value={pricingTarget === 'service' ? 'service' : String(pricingTarget)}
            onChange={(e) =>
              setPricingTarget(
                e.target.value === 'service' ? 'service' : Number(e.target.value),
              )
            }
          >
            <option value="service">Service-level</option>
            {detail.variants.map((v) => (
              <option key={v.id} value={v.id}>
                Variant: {v.name}
              </option>
            ))}
          </select>
          <select
            className="rounded-xl border px-3 py-2 text-sm"
            value={pricingModel}
            onChange={(e) => setPricingModel(e.target.value)}
          >
            <option value="FIXED">Fixed</option>
            <option value="STARTING_FROM">Starting from</option>
            <option value="HOURLY">Hourly</option>
            <option value="INSPECTION_BASED">Inspection based</option>
          </select>
          <input
            className="rounded-xl border px-3 py-2 text-sm"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            placeholder="Amount / rate / fee"
          />
          <button type="submit" className="rounded-xl border px-3 py-2 text-sm">
            Add pricing
          </button>
        </form>
      </section>

      <section className="rounded-2xl border border-graphite-200 bg-white p-5">
        <h2 className="font-semibold">Add-ons</h2>
        <ul className="mt-3 space-y-1 text-sm">
          {detail.addons.map((a) => (
            <li key={a.id}>
              {a.name} — ₹{a.price}
            </li>
          ))}
        </ul>
        <form
          className="mt-3 flex gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            void createAddon({
              service_id: detail.id,
              name: addonName,
              price: addonPrice,
              is_active: true,
            })
              .then(() => {
                setAddonName('')
                return load()
              })
              .catch(() => setError('Add-on create failed'))
          }}
        >
          <input
            className="flex-1 rounded-xl border px-3 py-2 text-sm"
            value={addonName}
            onChange={(e) => setAddonName(e.target.value)}
            placeholder="Add-on name"
            required
          />
          <input
            className="w-28 rounded-xl border px-3 py-2 text-sm"
            value={addonPrice}
            onChange={(e) => setAddonPrice(e.target.value)}
          />
          <button type="submit" className="rounded-xl border px-3 py-2 text-sm">
            Add
          </button>
        </form>
      </section>
    </div>
  )
}
