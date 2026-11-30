/**
 * Resolve catalogue media paths against the configured public media/API host.
 *
 * Stored values are typically relative (`/media/catalog/...`). Absolute URLs
 * are returned unchanged. Never concatenates host and path with raw string
 * joins that can drop separators.
 */

function mediaBaseUrl(explicit?: string): string {
  if (explicit) return explicit
  if (import.meta.env.VITE_MEDIA_BASE_URL) {
    return import.meta.env.VITE_MEDIA_BASE_URL
  }
  const apiBase = import.meta.env.VITE_API_BASE_URL
  if (apiBase) {
    return apiBase.replace(/\/api\/v1\/?$/, '')
  }
  return 'http://localhost:8000'
}

export function resolveMediaUrl(
  path: string | null | undefined,
  baseUrl?: string,
): string | null {
  if (!path) return null
  const trimmed = path.trim()
  if (!trimmed) return null
  if (/^https?:\/\//i.test(trimmed)) return trimmed
  const base = mediaBaseUrl(baseUrl)
  try {
    const normalizedBase = base.endsWith('/') ? base : `${base}/`
    const relative = trimmed.startsWith('/') ? trimmed.slice(1) : trimmed
    return new URL(relative, normalizedBase).href
  } catch {
    return trimmed
  }
}

/** Persist relative `/media/...` paths even if the UI held an absolute URL. */
export function toStorageMediaPath(url: string): string {
  const trimmed = url.trim()
  if (!trimmed) return trimmed
  try {
    if (/^https?:\/\//i.test(trimmed)) {
      const parsed = new URL(trimmed)
      if (parsed.pathname.startsWith('/media/')) {
        return parsed.pathname
      }
    }
  } catch {
    // fall through
  }
  return trimmed
}
