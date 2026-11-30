import { FormEvent, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { verifyOtp } from '@/lib/auth-api'
import { useAuthStore } from '@/store/auth-store'

interface LocationState {
  phone_number?: string
  debug_otp?: string
}

const ADMIN_ROLES = ['ADMIN', 'SUPER_ADMIN']

export function OtpPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const state = (location.state ?? {}) as LocationState
  const setSession = useAuthStore((s) => s.setSession)
  const [otp, setOtp] = useState(state.debug_otp ?? '')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  if (!state.phone_number) {
    return <Navigate to="/login" replace />
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const result = await verifyOtp(state.phone_number!, otp.trim())
      if (!ADMIN_ROLES.some((role) => result.user.roles.includes(role))) {
        navigate('/access-denied', { replace: true })
        return
      }
      setSession(result.access_token, result.user)
      navigate('/', { replace: true })
    } catch (err: unknown) {
      const status = (err as { response?: { status?: number } })?.response?.status
      if (status === 403) {
        navigate('/access-denied', { replace: true })
        return
      }
      setError('Invalid OTP or not an admin account.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-graphite-50 px-4">
      <div className="w-full max-w-md rounded-2xl border border-graphite-200 bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-semibold text-graphite-900">Enter OTP</h1>
        <p className="mt-2 text-sm text-graphite-600">
          Sent to <span className="font-medium">{state.phone_number}</span>
        </p>
        {state.debug_otp ? (
          <p className="mt-4 rounded-xl bg-brand-50 px-3 py-2 text-sm text-brand-900">
            Dev OTP: <strong>{state.debug_otp}</strong>
          </p>
        ) : null}
        <form onSubmit={onSubmit} className="mt-8 space-y-4">
          <label className="block text-sm font-medium">
            One-time password
            <input
              inputMode="numeric"
              required
              value={otp}
              onChange={(e) => setOtp(e.target.value)}
              className="mt-1 w-full rounded-xl border border-graphite-300 px-3 py-2.5 tracking-widest"
            />
          </label>
          {error ? <p className="text-sm text-red-600">{error}</p> : null}
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-60"
          >
            {loading ? 'Verifying…' : 'Verify & continue'}
          </button>
        </form>
        <p className="mt-6 text-center text-sm">
          <Link to="/login" className="text-brand-700 hover:underline">
            Use a different number
          </Link>
        </p>
      </div>
    </div>
  )
}
