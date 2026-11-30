import { apiClient } from '@/lib/api'
import type { AuthUser } from '@/store/auth-store'

export type OtpPurpose =
  | 'customer_login'
  | 'professional_login'
  | 'admin_login'

interface Envelope<T> {
  success: boolean
  data: T
}

export async function requestOtp(phone_number: string, purpose: OtpPurpose) {
  const { data } = await apiClient.post<
    Envelope<{
      phone_number: string
      purpose: string
      expires_in_seconds: number
      resend_cooldown_seconds: number
      debug_otp?: string
    }>
  >('/auth/otp/request', { phone_number, purpose })
  return data.data
}

export async function verifyOtp(
  phone_number: string,
  purpose: OtpPurpose,
  otp: string,
) {
  const { data } = await apiClient.post<
    Envelope<{
      access_token: string
      token_type: string
      expires_in_seconds: number
      user: AuthUser
    }>
  >('/auth/otp/verify', { phone_number, purpose, otp })
  return data.data
}

export async function fetchMe() {
  const { data } = await apiClient.get<Envelope<AuthUser>>('/auth/me')
  return data.data
}

export async function logout() {
  await apiClient.post('/auth/logout')
}

export async function updateProfile(payload: {
  full_name?: string | null
  email?: string | null
}) {
  const { data } = await apiClient.patch<Envelope<AuthUser>>(
    '/users/me',
    payload,
  )
  return data.data
}

export interface Address {
  id: number
  label: string
  recipient_name: string
  phone_number: string
  address_line_1: string
  address_line_2: string | null
  landmark: string | null
  locality: string
  city: string
  state: string
  postal_code: string
  latitude: number | null
  longitude: number | null
  is_default: boolean
}

export type AddressInput = Omit<Address, 'id'>

export async function listAddresses() {
  const { data } = await apiClient.get<Envelope<Address[]>>('/users/me/addresses')
  return data.data
}

export async function createAddress(payload: AddressInput) {
  const { data } = await apiClient.post<Envelope<Address>>(
    '/users/me/addresses',
    payload,
  )
  return data.data
}

export async function updateAddress(id: number, payload: Partial<AddressInput>) {
  const { data } = await apiClient.patch<Envelope<Address>>(
    `/users/me/addresses/${id}`,
    payload,
  )
  return data.data
}

export async function deleteAddress(id: number) {
  await apiClient.delete(`/users/me/addresses/${id}`)
}
