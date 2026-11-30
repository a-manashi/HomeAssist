export function Header() {
  return (
    <header className="flex h-16 items-center justify-between border-b border-graphite-200 bg-white px-6">
      <div>
        <h1 className="text-sm font-semibold text-graphite-900">
          Operations overview
        </h1>
        <p className="text-xs text-graphite-500">
          Phase 1 placeholder — no live admin actions yet
        </p>
      </div>
      <div className="rounded-full bg-graphite-100 px-3 py-1 text-xs font-medium text-graphite-700">
        Development
      </div>
    </header>
  )
}
