import { ClipboardList, Wrench } from 'lucide-react'
import { useAppStore } from '@/store/app-store'

export function HomePage() {
  const appName = useAppStore((state) => state.appName)

  return (
    <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
      <section className="rounded-3xl border border-graphite-200 bg-white p-8 shadow-sm sm:p-12">
        <p className="text-sm font-medium uppercase tracking-wide text-brand-700">
          For service professionals
        </p>
        <h1 className="mt-3 text-4xl font-semibold tracking-tight text-graphite-900 sm:text-5xl">
          {appName} Professional
        </h1>
        <p className="mt-4 max-w-2xl text-lg leading-relaxed text-graphite-600">
          Portal foundation for verified home-service professionals in Kolkata.
          Sign in with OTP if your account already has the PROFESSIONAL role.
        </p>
        <a
          href="/login"
          className="mt-6 inline-flex rounded-xl bg-brand-700 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-800"
        >
          Professional sign in
        </a>
      </section>

      <section className="mt-10 grid gap-4 sm:grid-cols-2">
        <div className="rounded-2xl border border-graphite-200 bg-white p-6 shadow-sm">
          <Wrench className="h-5 w-5 text-brand-700" aria-hidden />
          <h2 className="mt-3 font-semibold text-graphite-900">
            Technical shell ready
          </h2>
          <p className="mt-2 text-sm text-graphite-600">
            Routing, API client, query layer, and state management are in place.
          </p>
        </div>
        <div className="rounded-2xl border border-graphite-200 bg-white p-6 shadow-sm">
          <ClipboardList className="h-5 w-5 text-brand-700" aria-hidden />
          <h2 className="mt-3 font-semibold text-graphite-900">
            Business modules deferred
          </h2>
          <p className="mt-2 text-sm text-graphite-600">
            No worker registration or job management in Phase 1.
          </p>
        </div>
      </section>
    </div>
  )
}
