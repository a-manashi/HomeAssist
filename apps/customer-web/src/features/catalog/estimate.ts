/**
 * Estimate request coordination and pricing-model resolution.
 *
 * Two counters:
 * - inputGeneration — bumped when estimate-affecting inputs (or route) change
 * - requestId — unique identity for each started estimate HTTP request
 *
 * AbortController cancels in-flight HTTP work but is never the sole guard.
 */

export type PricingModelSource = {
  service_level_pricing_model?: string | null
  pricing?: { pricing_model: string } | null
  variants: {
    id: number
    active_pricing_model?: string | null
  }[]
}

/**
 * Resolve the effective pricing model with the same precedence as the backend:
 * selected variant pricing → service-level pricing → unavailable.
 *
 * Never use a display-price fallback derived from another variant.
 */
export function resolveEffectiveModel(
  service: PricingModelSource,
  variantId: number | null,
): string | null {
  if (variantId != null) {
    const variant = service.variants.find((v) => v.id === variantId)
    if (!variant) {
      return null
    }
    if (variant.active_pricing_model) {
      return variant.active_pricing_model
    }
    return service.service_level_pricing_model ?? null
  }
  return service.service_level_pricing_model ?? null
}

export type EstimateApplyResult<T> =
  | { applied: true; value: T }
  | { applied: false; reason: 'stale' }

export type EstimateRequestHandle = {
  /** Input generation captured when the request started. */
  inputGeneration: number
  /** Unique request identity; only the latest active request may apply. */
  requestId: number
  signal: AbortSignal
}

export class EstimateGenerationGate {
  private inputGeneration = 0
  private requestSeq = 0
  /** Active request id; 0 means no in-flight request owns loading/results. */
  private activeRequestId = 0
  private abortController: AbortController | null = null

  get currentInputGeneration(): number {
    return this.inputGeneration
  }

  get currentRequestId(): number {
    return this.activeRequestId
  }

  /** Bump input generation and invalidate any in-flight request. */
  invalidate(): number {
    this.inputGeneration += 1
    this.activeRequestId = 0
    this.abortController?.abort()
    this.abortController = null
    return this.inputGeneration
  }

  /**
   * Start a new estimate request with a unique request identity.
   * Aborts any previous in-flight request and advances requestSeq even when
   * inputs are unchanged (so overlapping clicks cannot race on abort alone).
   */
  beginRequest(): EstimateRequestHandle {
    this.abortController?.abort()
    this.abortController = new AbortController()
    this.requestSeq += 1
    this.activeRequestId = this.requestSeq
    return {
      inputGeneration: this.inputGeneration,
      requestId: this.activeRequestId,
      signal: this.abortController.signal,
    }
  }

  shouldApply(requestId: number): boolean {
    return requestId !== 0 && requestId === this.activeRequestId
  }

  applyIfCurrent<T>(requestId: number, value: T): EstimateApplyResult<T> {
    if (!this.shouldApply(requestId)) {
      return { applied: false, reason: 'stale' }
    }
    return { applied: true, value }
  }

  isAbortError(error: unknown): boolean {
    if (!error || typeof error !== 'object') return false
    const name = 'name' in error ? String((error as { name?: string }).name) : ''
    const code = 'code' in error ? String((error as { code?: string }).code) : ''
    return name === 'CanceledError' || name === 'AbortError' || code === 'ERR_CANCELED'
  }
}

/**
 * Route/service identity gate for detail fetches.
 * Separate from estimate inputs so navigating A→B cannot apply A's detail.
 */
export class RouteIdentityGate {
  private identity = 0
  private abortController: AbortController | null = null

  get current(): number {
    return this.identity
  }

  /** Call when the active route/slug changes. */
  begin(slug: string): { identity: number; slug: string; signal: AbortSignal } {
    this.identity += 1
    this.abortController?.abort()
    this.abortController = new AbortController()
    return {
      identity: this.identity,
      slug,
      signal: this.abortController.signal,
    }
  }

  isCurrent(identity: number, slug: string, activeSlug: string): boolean {
    return identity === this.identity && slug === activeSlug
  }

  isAbortError(error: unknown): boolean {
    if (!error || typeof error !== 'object') return false
    const name = 'name' in error ? String((error as { name?: string }).name) : ''
    const code = 'code' in error ? String((error as { code?: string }).code) : ''
    return name === 'CanceledError' || name === 'AbortError' || code === 'ERR_CANCELED'
  }
}
