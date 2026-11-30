import { Activity, Database, Server } from 'lucide-react'

const cards = [
  {
    title: 'Platform status',
    body: 'Admin shell is online. Business analytics arrive in Phase 8.',
    icon: Activity,
  },
  {
    title: 'Infrastructure',
    body: 'MySQL, Redis, FastAPI, and Celery foundations are managed separately.',
    icon: Server,
  },
  {
    title: 'Data model',
    body: 'No admin business tables yet. Schema evolves via Alembic later.',
    icon: Database,
  },
]

export function DashboardPage() {
  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-graphite-200 bg-white p-6 shadow-sm">
        <h2 className="text-2xl font-semibold text-graphite-900">Dashboard</h2>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-graphite-600">
          HomeAssist admin foundation for Kolkata operations. This placeholder
          confirms layout, routing, and shared design tokens only.
        </p>
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        {cards.map(({ title, body, icon: Icon }) => (
          <article
            key={title}
            className="rounded-2xl border border-graphite-200 bg-white p-5 shadow-sm"
          >
            <Icon className="h-5 w-5 text-brand-700" aria-hidden />
            <h3 className="mt-3 font-semibold text-graphite-900">{title}</h3>
            <p className="mt-2 text-sm text-graphite-600">{body}</p>
          </article>
        ))}
      </section>
    </div>
  )
}
