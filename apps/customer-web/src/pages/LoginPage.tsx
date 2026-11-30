import { FormEvent, useState } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { requestOtp } from '@/lib/auth-api'
import { useAuthStore } from '@/store/auth-store'

export function LoginPage() {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const accessToken = useAuthStore((s) => s.accessToken)
  const [phone, setPhone] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  if (accessToken) {
    return <Navigate to="/profile" replace />
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const result = await requestOtp(phone.trim(), 'customer_login')
      navigate('/otp', {
        state: {
          phone_number: result.phone_number,
          debug_otp: result.debug_otp,
        },
      })
    } catch {
      setError('Could not send OTP. Check the phone number and try again.')
    } finally {
      setLoading(false)
    }
  }

  const reason = params.get('reason')

  return (
    <div className="mx-auto flex min-h-[70vh] max-w-md flex-col justify-center px-4 py-12">
      <h1 className="text-2xl font-semibold text-graphite-900">Sign in</h1>
      <p className="mt-2 text-sm text-graphite-600">
        Enter your mobile number to receive a one-time password.
      </p>
      {reason === 'session_expired' ? (
        <p className="mt-4 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-900">
          Your session expired. Please sign in again.
        </p>
      ) : null}
      <form onSubmit={onSubmit} className="mt-8 space-y-4">
        <label className="block text-sm font-medium text-graphite-700">
          Mobile number
          <input
            type="tel"
            required
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="+9198XXXXXXXX or 98XXXXXXXX"
            className="mt-1 w-full rounded-xl border border-graphite-300 px-3 py-2.5 text-graphite-900 outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
          />
        </label>
        {error ? <p className="text-sm text-red-600">{error}</p> : null}
        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-800 disabled:opacity-60"
        >
          {loading ? 'Sending…' : 'Continue'}
        </button>
      </form>
      <p className="mt-6 text-center text-sm text-graphite-500">
        <Link to="/" className="text-brand-700 hover:underline">
          Back to home
        </Link>
      </p>
    </div>
  )
}
