export type Category = {
  id: number
  name: string
  slug: string
  short_description: string | null
  display_order: number
  is_active: boolean
  icon: string | null
  image_url: string | null
}

export type Subcategory = {
  id: number
  category_id: number
  category_name?: string | null
  name: string
  slug: string
  description: string | null
  display_order: number
  is_active: boolean
}

export type ServiceListItem = {
  id: number
  name: string
  slug: string
  short_description: string | null
  is_featured: boolean
  is_active: boolean
  is_published: boolean
  pricing: { label: string; pricing_model: string } | null
  category: { id: number; name: string; slug: string } | null
  subcategory: { id: number; name: string; slug: string } | null
}

export type PricingConfig = {
  id: number
  service_id: number | null
  variant_id: number | null
  pricing_model: string
  amount: string | null
  hourly_rate: string | null
  min_duration_minutes: number | null
  billing_increment_minutes: number | null
  inspection_fee: string | null
  inspection_fee_credited: boolean
  explanation: string | null
  is_active: boolean
}

export type Addon = {
  id: number
  service_id: number
  name: string
  description: string | null
  price: string
  is_active: boolean
}

export type ServiceArea = {
  id: number
  name: string
  slug: string
  city: string
  state: string
  country: string
  postal_code: string | null
  is_active: boolean
}

export type ApiList<T> = {
  success: boolean
  data: T[]
  meta?: { page: number; page_size: number; total: number }
}
