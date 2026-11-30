import { apiClient } from '@/lib/api'
import type { AuthUser } from '@/store/auth-store'

interface Envelope<T> {
  success: boolean
  data: T
}

export async function requestOtp(phone_number: string) {
  const { data } = await apiClient.post<
    Envelope<{
      phone_number: string
      purpose: string
      expires_in_seconds: number
      resend_cooldown_seconds: number
      debug_otp?: string
    }>
  >('/auth/otp/request', { phone_number, purpose: 'professional_login' })
  return data.data
}

export async function verifyOtp(phone_number: string, otp: string) {
  const { data } = await apiClient.post<
    Envelope<{
      access_token: string
      token_type: string
      expires_in_seconds: number
      user: AuthUser
    }>
  >('/auth/otp/verify', {
    phone_number,
    purpose: 'professional_login',
    otp,
  })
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
