import { apiClient } from '@/lib/api'
import type {
  Addon,
  ApiList,
  Category,
  PricingConfig,
  ServiceArea,
  ServiceListItem,
  Subcategory,
} from './types'

export async function listCategories(params?: {
  q?: string
  page?: number
}): Promise<ApiList<Category>> {
  const { data } = await apiClient.get('/admin/catalog/categories', { params })
  return data
}

export async function createCategory(body: Record<string, unknown>) {
  const { data } = await apiClient.post('/admin/catalog/categories', body)
  return data
}

export async function updateCategory(id: number, body: Record<string, unknown>) {
  const { data } = await apiClient.patch(`/admin/catalog/categories/${id}`, body)
  return data
}

export async function deleteCategory(id: number) {
  const { data } = await apiClient.delete(`/admin/catalog/categories/${id}`)
  return data
}

export async function listSubcategories(params?: {
  category_id?: number
  q?: string
  page?: number
}): Promise<ApiList<Subcategory>> {
  const { data } = await apiClient.get('/admin/catalog/subcategories', { params })
  return data
}

export async function createSubcategory(body: Record<string, unknown>) {
  const { data } = await apiClient.post('/admin/catalog/subcategories', body)
  return data
}

export async function updateSubcategory(id: number, body: Record<string, unknown>) {
  const { data } = await apiClient.patch(`/admin/catalog/subcategories/${id}`, body)
  return data
}

export async function deleteSubcategory(id: number) {
  const { data } = await apiClient.delete(`/admin/catalog/subcategories/${id}`)
  return data
}

export async function listServices(params?: {
  q?: string
  category_id?: number
  subcategory_id?: number
  page?: number
}): Promise<ApiList<ServiceListItem>> {
  const { data } = await apiClient.get('/admin/catalog/services', { params })
  return data
}

export async function getService(id: number) {
  const { data } = await apiClient.get(`/admin/catalog/services/${id}`)
  return data
}

export async function createService(body: Record<string, unknown>) {
  const { data } = await apiClient.post('/admin/catalog/services', body)
  return data
}

export async function updateService(id: number, body: Record<string, unknown>) {
  const { data } = await apiClient.patch(`/admin/catalog/services/${id}`, body)
  return data
}

export async function deleteService(id: number) {
  const { data } = await apiClient.delete(`/admin/catalog/services/${id}`)
  return data
}

export async function listPricing(params?: {
  service_id?: number
  page?: number
}): Promise<ApiList<PricingConfig>> {
  const { data } = await apiClient.get('/admin/catalog/pricing', { params })
  return data
}

export async function createPricing(body: Record<string, unknown>) {
  const { data } = await apiClient.post('/admin/catalog/pricing', body)
  return data
}

export async function updatePricing(id: number, body: Record<string, unknown>) {
  const { data } = await apiClient.patch(`/admin/catalog/pricing/${id}`, body)
  return data
}

export async function listAddons(params?: {
  service_id?: number
  page?: number
}): Promise<ApiList<Addon>> {
  const { data } = await apiClient.get('/admin/catalog/addons', { params })
  return data
}

export async function createAddon(body: Record<string, unknown>) {
  const { data } = await apiClient.post('/admin/catalog/addons', body)
  return data
}

export async function updateAddon(id: number, body: Record<string, unknown>) {
  const { data } = await apiClient.patch(`/admin/catalog/addons/${id}`, body)
  return data
}

export async function deleteAddon(id: number) {
  const { data } = await apiClient.delete(`/admin/catalog/addons/${id}`)
  return data
}

export async function listAreas(params?: {
  page?: number
}): Promise<ApiList<ServiceArea>> {
  const { data } = await apiClient.get('/admin/catalog/areas', { params })
  return data
}

export async function createArea(body: Record<string, unknown>) {
  const { data } = await apiClient.post('/admin/catalog/areas', body)
  return data
}

export async function updateArea(id: number, body: Record<string, unknown>) {
  const { data } = await apiClient.patch(`/admin/catalog/areas/${id}`, body)
  return data
}

export async function deleteArea(id: number) {
  const { data } = await apiClient.delete(`/admin/catalog/areas/${id}`)
  return data
}

export async function createVariant(body: Record<string, unknown>) {
  const { data } = await apiClient.post('/admin/catalog/variants', body)
  return data
}

export async function updateVariant(id: number, body: Record<string, unknown>) {
  const { data } = await apiClient.patch(`/admin/catalog/variants/${id}`, body)
  return data
}

export async function deleteVariant(id: number) {
  const { data } = await apiClient.delete(`/admin/catalog/variants/${id}`)
  return data
}

export async function uploadCatalogMedia(file: File): Promise<{ data: { url: string } }> {
  const form = new FormData()
  form.append('file', file)
  const { data } = await apiClient.post('/admin/catalog/media', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}
