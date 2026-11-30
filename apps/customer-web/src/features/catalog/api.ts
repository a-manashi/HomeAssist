import { apiClient } from '@/lib/api'

export type Category = {
  id: number
  name: string
  slug: string
  short_description: string | null
  image_url: string | null
  icon: string | null
}

export type ServiceCard = {
  id: number
  name: string
  slug: string
  short_description: string | null
  main_image_url: string | null
  is_featured: boolean
  pricing: {
    label: string
    pricing_model: string
    is_final: boolean
  } | null
  estimated_duration_value: number | null
  estimated_duration_unit: string | null
  category: { id: number; name: string; slug: string } | null
  subcategory: { id: number; name: string; slug: string } | null
}

export type ServiceDetail = ServiceCard & {
  detailed_description: string | null
  what_is_included: string | null
  what_is_excluded: string | null
  preparation_instructions: string | null
  available_everywhere?: boolean
  /** Active service-level pricing model only (not a variant display fallback). */
  service_level_pricing_model?: string | null
  gallery: { id: number; image_url: string; alt_text: string | null }[]
  variants: {
    id: number
    name: string
    description: string | null
    active_pricing_model?: string | null
  }[]
  addons: { id: number; name: string; description: string | null; price: string }[]
  areas?: { id: number; name: string; slug: string }[]
}

export type Area = {
  id: number
  name: string
  slug: string
  city: string
}

export type Estimate = {
  pricing_model: string | null
  pricing_source?: string | null
  currency: string
  base_price: string | null
  addon_subtotal: string | null
  estimated_subtotal: string | null
  is_final: boolean
  is_configured: boolean
  explanation: string
  inspection_fee?: string | null
  inspection_fee_credited?: boolean | null
  inspection_fee_credit_note?: string | null
  duration: {
    billable_minutes: number
    requested_minutes: number
  } | null
}

export type ListMeta = { page?: number; page_size?: number; total: number }
type List<T> = { success: boolean; data: T[]; meta?: ListMeta }

export async function fetchCategories(params?: {
  page?: number
  page_size?: number
}): Promise<List<Category>> {
  const { data } = await apiClient.get('/catalog/categories', { params })
  return data
}

export async function fetchCategory(slug: string) {
  const { data } = await apiClient.get(`/catalog/categories/${slug}`)
  return data
}

export async function fetchSubcategories(categorySlug: string) {
  const { data } = await apiClient.get(
    `/catalog/categories/${categorySlug}/subcategories`,
  )
  return data
}

export async function fetchServices(params?: {
  category?: string
  subcategory?: string
  area?: string
  q?: string
  featured?: boolean
  page?: number
  page_size?: number
}): Promise<List<ServiceCard>> {
  const { data } = await apiClient.get('/catalog/services', { params })
  return data
}

export async function fetchFeatured(): Promise<List<ServiceCard>> {
  const { data } = await apiClient.get('/catalog/featured')
  return data
}

export async function fetchService(
  slug: string,
  options?: { signal?: AbortSignal },
): Promise<{ data: ServiceDetail }> {
  const { data } = await apiClient.get(`/catalog/services/${slug}`, {
    signal: options?.signal,
  })
  return data
}

export async function fetchAreas(): Promise<List<Area>> {
  const { data } = await apiClient.get('/catalog/areas')
  return data
}

export async function searchServices(params: {
  q: string
  area?: string
  category?: string
  subcategory?: string
  page?: number
  page_size?: number
}) {
  const { data } = await apiClient.get('/catalog/search', { params })
  return data as List<ServiceCard>
}

export async function estimatePrice(
  body: {
    service_id: number
    variant_id?: number | null
    addon_ids?: number[]
    duration_minutes?: number | null
  },
  options?: { signal?: AbortSignal },
): Promise<{ data: Estimate }> {
  const { data } = await apiClient.post('/catalog/pricing/estimate', body, {
    signal: options?.signal,
  })
  return data
}
