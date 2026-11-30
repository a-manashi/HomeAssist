import { FormEvent, useState } from 'react'
import { Link } from 'react-router-dom'
import { updateProfile } from '@/lib/auth-api'
import { useAuthStore } from '@/store/auth-store'

export function ProfilePage() {
  const user = useAuthStore((s) => s.user)
  const setUser = useAuthStore((s) => s.setUser)
  const [fullName, setFullName] = useState(user?.full_name ?? '')
  const [email, setEmail] = useState(user?.email ?? '')
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  if (!user) return null

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError(null)
    setMessage(null)
    try {
      const updated = await updateProfile({
        full_name: fullName.trim() || null,
        email: email.trim() || null,
      })
      setUser(updated)
      setMessage('Profile saved.')
    } catch {
      setError('Could not update profile.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-10 sm:px-6">
      <h1 className="text-2xl font-semibold text-graphite-900">Your profile</h1>
      <p className="mt-2 text-sm text-graphite-600">
        Phone {user.phone_number} · Status {user.status}
      </p>
      <form onSubmit={onSubmit} className="mt-8 space-y-4">
        <label className="block text-sm font-medium">
          Full name
          <input
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="mt-1 w-full rounded-xl border border-graphite-300 px-3 py-2.5"
          />
        </label>
        <label className="block text-sm font-medium">
          Email
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="mt-1 w-full rounded-xl border border-graphite-300 px-3 py-2.5"
          />
        </label>
        {message ? <p className="text-sm text-brand-700">{message}</p> : null}
        {error ? <p className="text-sm text-red-600">{error}</p> : null}
        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-800 disabled:opacity-60"
        >
          {loading ? 'Saving…' : 'Save profile'}
        </button>
      </form>
      <p className="mt-8 text-sm">
        <Link to="/addresses" className="text-brand-700 hover:underline">
          Manage addresses
        </Link>
      </p>
    </div>
  )
}
