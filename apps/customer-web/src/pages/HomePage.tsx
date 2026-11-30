import { CheckCircle2, MapPin, Shield } from 'lucide-react'
import { useAppStore } from '@/store/app-store'

export function HomePage() {
  const appName = useAppStore((state) => state.appName)

  return (
    <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
      <section className="rounded-3xl border border-graphite-200 bg-white p-8 shadow-sm sm:p-12">
        <p className="text-sm font-medium uppercase tracking-wide text-brand-700">
          Trusted home services
        </p>
        <h1 className="mt-3 max-w-2xl text-4xl font-semibold tracking-tight text-graphite-900 sm:text-5xl">
          {appName}
        </h1>
        <p className="mt-4 max-w-2xl text-lg leading-relaxed text-graphite-600">
          Reliable home services for Kolkata households. This customer portal
          foundation is ready for booking features in later phases.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <span className="inline-flex items-center gap-2 rounded-xl bg-brand-50 px-4 py-2 text-sm text-brand-800">
            <MapPin className="h-4 w-4" aria-hidden />
            Launching in Kolkata
          </span>
          <span className="inline-flex items-center gap-2 rounded-xl bg-graphite-100 px-4 py-2 text-sm text-graphite-700">
            <Shield className="h-4 w-4" aria-hidden />
            Phase 2 authentication
          </span>
          <a
            href="/login"
            className="inline-flex items-center rounded-xl bg-brand-700 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-800"
          >
            Sign in with OTP
          </a>
        </div>
      </section>

      <section className="mt-10 grid gap-4 sm:grid-cols-3">
        {[
          'OTP login with secure refresh sessions',
          'Profile and address management',
          'No booking flows yet — by design',
        ].map((item) => (
          <div
            key={item}
            className="rounded-2xl border border-graphite-200 bg-white p-5 shadow-sm"
          >
            <CheckCircle2 className="h-5 w-5 text-brand-700" aria-hidden />
            <p className="mt-3 text-sm leading-relaxed text-graphite-700">
              {item}
            </p>
          </div>
        ))}
      </section>
    </div>
  )
}
