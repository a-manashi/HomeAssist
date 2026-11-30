import { LoaderCircle } from 'lucide-react'

interface LoadingProps {
  label?: string
}

export function Loading({ label = 'Loading…' }: LoadingProps) {
  return (
    <div
      className="flex min-h-[40vh] flex-col items-center justify-center gap-3 text-graphite-600"
      role="status"
      aria-live="polite"
    >
      <LoaderCircle className="h-8 w-8 animate-spin text-brand-700" />
      <p className="text-sm">{label}</p>
    </div>
  )
}
