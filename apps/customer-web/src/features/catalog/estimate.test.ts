import { describe, expect, it, vi } from 'vitest'
import {
  EstimateGenerationGate,
  RouteIdentityGate,
  resolveEffectiveModel,
} from './estimate'

describe('resolveEffectiveModel', () => {
  it('uses variant pricing when present', () => {
    const model = resolveEffectiveModel(
      {
        service_level_pricing_model: 'FIXED',
        pricing: { pricing_model: 'STARTING_FROM' },
        variants: [{ id: 1, active_pricing_model: 'HOURLY' }],
      },
      1,
    )
    expect(model).toBe('HOURLY')
  })

  it('falls back to service-level pricing, not display pricing', () => {
    const model = resolveEffectiveModel(
      {
        service_level_pricing_model: 'FIXED',
        pricing: { pricing_model: 'STARTING_FROM' },
        variants: [{ id: 1, active_pricing_model: null }],
      },
      1,
    )
    expect(model).toBe('FIXED')
  })

  it('does not infer another variant pricing model from display price', () => {
    const model = resolveEffectiveModel(
      {
        service_level_pricing_model: null,
        pricing: { pricing_model: 'HOURLY' },
        variants: [
          { id: 1, active_pricing_model: null },
          { id: 2, active_pricing_model: 'HOURLY' },
        ],
      },
      1,
    )
    expect(model).toBeNull()
  })

  it('returns null for unknown variant id', () => {
    const model = resolveEffectiveModel(
      {
        service_level_pricing_model: 'FIXED',
        variants: [{ id: 1, active_pricing_model: 'FIXED' }],
      },
      99,
    )
    expect(model).toBeNull()
  })
})

describe('EstimateGenerationGate stale response race', () => {
  it('ignores Variant A response after switching to Variant B', async () => {
    const gate = new EstimateGenerationGate()
    let shown: string | null = null
    let loading = false

    gate.invalidate()
    const reqA = gate.beginRequest()
    loading = true

    let resolveA!: (value: { subtotal: string }) => void
    let resolveB!: (value: { subtotal: string }) => void
    const deferredA = new Promise<{ subtotal: string }>((resolve) => {
      resolveA = resolve
    })
    const deferredB = new Promise<{ subtotal: string }>((resolve) => {
      resolveB = resolve
    })

    const runA = deferredA.then((value: { subtotal: string }) => {
      const applied = gate.applyIfCurrent(reqA.requestId, value)
      if (applied.applied) shown = applied.value.subtotal
      if (gate.shouldApply(reqA.requestId)) loading = false
    })

    gate.invalidate()
    shown = null
    loading = false
    const reqB = gate.beginRequest()
    loading = true

    const runB = deferredB.then((value: { subtotal: string }) => {
      const applied = gate.applyIfCurrent(reqB.requestId, value)
      if (applied.applied) shown = applied.value.subtotal
      if (gate.shouldApply(reqB.requestId)) loading = false
    })

    resolveA({ subtotal: '100.00' })
    await runA
    expect(shown).toBeNull()
    expect(loading).toBe(true)

    resolveB({ subtotal: '250.00' })
    await runB
    expect(shown).toBe('250.00')
    expect(loading).toBe(false)
  })

  it('ignores stale add-on and duration responses', async () => {
    const gate = new EstimateGenerationGate()
    let shown: string | null = 'seed'

    gate.invalidate()
    const first = gate.beginRequest()
    gate.invalidate()
    shown = null
    const second = gate.beginRequest()
    gate.invalidate()
    shown = null
    const third = gate.beginRequest()

    expect(gate.applyIfCurrent(first.requestId, { v: 'a' }).applied).toBe(false)
    expect(gate.applyIfCurrent(second.requestId, { v: 'b' }).applied).toBe(false)
    const ok = gate.applyIfCurrent(third.requestId, { v: 'c' })
    expect(ok.applied).toBe(true)
    if (ok.applied) shown = ok.value.v
    expect(shown).toBe('c')
  })

  it('ignores route-change invalidated requests and their errors', async () => {
    const gate = new EstimateGenerationGate()
    let shown: string | null = 'old'
    let error: string | null = null
    let loading = true

    const pending = gate.beginRequest()
    gate.invalidate()
    shown = null
    loading = false
    error = null

    expect(gate.applyIfCurrent(pending.requestId, { v: 'stale' }).applied).toBe(
      false,
    )
    expect(shown).toBeNull()
    expect(loading).toBe(false)

    if (gate.shouldApply(pending.requestId)) {
      error = 'Could not calculate estimate'
      loading = false
    }
    expect(error).toBeNull()
  })

  it('prevents older request from overwriting a newer result for unchanged inputs', async () => {
    const gate = new EstimateGenerationGate()
    let shown: string | null = null
    let loading = false

    gate.invalidate()
    const older = gate.beginRequest()
    loading = true
    const newer = gate.beginRequest()
    loading = true

    expect(older.requestId).not.toBe(newer.requestId)
    expect(gate.applyIfCurrent(newer.requestId, { v: 'new' }).applied).toBe(true)
    shown = 'new'
    if (gate.shouldApply(newer.requestId)) loading = false

    expect(gate.applyIfCurrent(older.requestId, { v: 'old' }).applied).toBe(false)
    if (gate.shouldApply(older.requestId)) loading = false
    expect(shown).toBe('new')
    expect(loading).toBe(false)
  })

  it('older request must not clear loading owned by a newer request', () => {
    const gate = new EstimateGenerationGate()
    let loading = false
    gate.invalidate()
    const older = gate.beginRequest()
    loading = true
    const newer = gate.beginRequest()
    loading = true

    if (gate.shouldApply(older.requestId)) {
      loading = false
    }
    expect(loading).toBe(true)

    if (gate.shouldApply(newer.requestId)) {
      loading = false
    }
    expect(loading).toBe(false)
  })

  it('older request error must not replace newer request state', () => {
    const gate = new EstimateGenerationGate()
    let error: string | null = null
    let estimate: string | null = null

    gate.invalidate()
    const older = gate.beginRequest()
    const newer = gate.beginRequest()
    expect(gate.applyIfCurrent(newer.requestId, { v: 'ok' }).applied).toBe(true)
    estimate = 'ok'

    if (gate.shouldApply(older.requestId)) {
      error = 'Could not calculate estimate'
      estimate = null
    }
    expect(error).toBeNull()
    expect(estimate).toBe('ok')
  })

  it('aborts prior controller on invalidate and beginRequest', () => {
    const gate = new EstimateGenerationGate()
    gate.invalidate()
    const first = gate.beginRequest()
    const abortSpy = vi.fn()
    first.signal.addEventListener('abort', abortSpy)
    gate.invalidate()
    expect(abortSpy).toHaveBeenCalled()
    expect(first.signal.aborted).toBe(true)

    const second = gate.beginRequest()
    expect(second.signal.aborted).toBe(false)
    gate.beginRequest()
    expect(second.signal.aborted).toBe(true)
  })
})

describe('RouteIdentityGate', () => {
  it('ignores detail A when B becomes active first', () => {
    const gate = new RouteIdentityGate()
    let shown: string | null = null

    const a = gate.begin('service-a')
    const b = gate.begin('service-b')
    if (gate.isCurrent(b.identity, b.slug, 'service-b')) shown = 'B'
    if (gate.isCurrent(a.identity, a.slug, 'service-b')) shown = 'A'
    expect(shown).toBe('B')
  })

  it('ignores stale detail errors after navigation', () => {
    const gate = new RouteIdentityGate()
    let error: string | null = null
    let shown: string | null = null

    const a = gate.begin('service-a')
    const b = gate.begin('service-b')
    if (gate.isCurrent(b.identity, b.slug, 'service-b')) {
      shown = 'B'
      error = null
    }
    if (gate.isCurrent(a.identity, a.slug, 'service-b')) {
      error = 'Service not found'
      shown = null
    }
    expect(shown).toBe('B')
    expect(error).toBeNull()
  })
})
