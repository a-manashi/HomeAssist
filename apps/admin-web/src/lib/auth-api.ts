import { apiClient } from '@/lib/api'
import type { AuthUser } from '@/store/auth-store'

interface Envelope<T> {
  success: boolean
  data: T
  meta?: { page: number; page_size: number; total: number }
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
  >('/auth/otp/request', { phone_number, purpose: 'admin_login' })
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
  >('/auth/otp/verify', { phone_number, purpose: 'admin_login', otp })
  return data.data
}

export async function logout() {
  await apiClient.post('/auth/logout')
}

export async function listUsers(params: {
  q?: string
  status?: string
  page?: number
  page_size?: number
}) {
  const { data } = await apiClient.get<Envelope<AuthUser[]>>('/admin/users', {
    params,
  })
  return { rows: data.data, meta: data.meta }
}

export async function getUser(userId: number) {
  const { data } = await apiClient.get<Envelope<AuthUser>>(
    `/admin/users/${userId}`,
  )
  return data.data
}

export async function updateUserStatus(userId: number, status: string) {
  const { data } = await apiClient.patch<Envelope<AuthUser>>(
    `/admin/users/${userId}/status`,
    { status },
  )
  return data.data
}

export interface LoginHistoryRow {
  id: number
  event_type: string
  success: boolean
  failure_reason: string | null
  ip_address: string | null
  user_agent: string | null
  created_at: string | null
}

export async function getLoginHistory(
  userId: number,
  page = 1,
  page_size = 20,
) {
  const { data } = await apiClient.get<Envelope<LoginHistoryRow[]>>(
    `/admin/users/${userId}/login-history`,
    { params: { page, page_size } },
  )
  return { rows: data.data, meta: data.meta }
}
