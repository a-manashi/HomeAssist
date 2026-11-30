import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios'
import { useAuthStore, type AuthUser } from '@/store/auth-store'

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'

// Web Locks / BroadcastChannel only coordinate the same browser origin.
// Cross-portal refresh races are enforced by the backend (409 conflict).
const REFRESH_LOCK_NAME = 'homeassist-professional-auth-refresh'
const AUTH_CHANNEL_NAME = 'homeassist-professional-auth'
const MAX_REFRESH_CONFLICT_RETRIES = 3

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 15_000,
  withCredentials: true,
})

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = useAuthStore.getState().accessToken
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

type AuthBroadcast =
  | { type: 'session'; accessToken: string; user: AuthUser }
  | { type: 'clear' }

let authChannel: BroadcastChannel | null = null

function getAuthChannel(): BroadcastChannel | null {
  if (typeof window === 'undefined' || typeof BroadcastChannel === 'undefined') {
    return null
  }
  if (!authChannel) {
    authChannel = new BroadcastChannel(AUTH_CHANNEL_NAME)
    authChannel.onmessage = (event: MessageEvent<AuthBroadcast>) => {
      const message = event.data
      if (!message) return
      if (message.type === 'session') {
        useAuthStore.getState().setSession(message.accessToken, message.user)
      } else if (message.type === 'clear') {
        useAuthStore.getState().clearSession()
      }
    }
  }
  return authChannel
}

// Eagerly subscribe so other tabs can push session updates.
getAuthChannel()

let refreshPromise: Promise<string | null> | null = null

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms)
  })
}

function isRefreshConflict(error: unknown): boolean {
  if (!axios.isAxiosError(error) || error.response?.status !== 409) {
    return false
  }
  const code = (error.response.data as { error?: { code?: string } } | undefined)
    ?.error?.code
  return code === 'refresh_already_processed'
}

async function refreshAccessToken(attempt = 0): Promise<string | null> {
  try {
    const { data } = await axios.post<{
      success: boolean
      data: { access_token: string; user: AuthUser }
    }>(
      `${API_BASE_URL}/auth/refresh`,
      {},
      { withCredentials: true },
    )
    const accessToken = data.data.access_token
    useAuthStore.getState().setSession(accessToken, data.data.user)
    getAuthChannel()?.postMessage({
      type: 'session',
      accessToken,
      user: data.data.user,
    } satisfies AuthBroadcast)
    return accessToken
  } catch (error) {
    // Concurrent portal/tab already rotated; wait for cookie update and retry.
    if (isRefreshConflict(error) && attempt < MAX_REFRESH_CONFLICT_RETRIES) {
      await sleep(40 * (attempt + 1) + Math.floor(Math.random() * 40))
      return refreshAccessToken(attempt + 1)
    }
    useAuthStore.getState().clearSession()
    getAuthChannel()?.postMessage({ type: 'clear' } satisfies AuthBroadcast)
    return null
  }
}

async function withCrossTabLock<T>(fn: () => Promise<T>): Promise<T> {
  const locks = (
    typeof navigator !== 'undefined'
      ? (navigator as Navigator & {
          locks?: {
            request: <R>(
              name: string,
              callback: () => Promise<R>,
            ) => Promise<R>
          }
        }).locks
      : undefined
  )
  if (locks?.request) {
    return locks.request(REFRESH_LOCK_NAME, fn)
  }
  return fn()
}

function singleFlightRefresh(): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = withCrossTabLock(() => refreshAccessToken()).finally(() => {
      refreshPromise = null
    })
  }
  return refreshPromise
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as
      | (InternalAxiosRequestConfig & { _retry?: boolean })
      | undefined
    if (
      error.response?.status === 401 &&
      original &&
      !original._retry &&
      !original.url?.includes('/auth/otp/') &&
      !original.url?.includes('/auth/refresh')
    ) {
      original._retry = true
      const token = await singleFlightRefresh()
      if (token) {
        original.headers.Authorization = `Bearer ${token}`
        return apiClient(original)
      }
      if (typeof window !== 'undefined' && !window.location.pathname.startsWith('/login')) {
        window.location.assign('/login?reason=session_expired')
      }
    }
    return Promise.reject(error)
  },
)

export { singleFlightRefresh }
