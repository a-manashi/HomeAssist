import { useEffect } from 'react'
import { singleFlightRefresh } from '@/lib/api'
import { useAuthStore } from '@/store/auth-store'

export function AuthBootstrap({ children }: { children: React.ReactNode }) {
  const setBootstrapped = useAuthStore((s) => s.setBootstrapped)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      await singleFlightRefresh()
      if (!cancelled) setBootstrapped(true)
    })()
    return () => {
      cancelled = true
    }
  }, [setBootstrapped])

  return children
}
