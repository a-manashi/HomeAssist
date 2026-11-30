/**
 * Mounted ServiceDetailPage orchestration tests.
 * Exercises route identity + estimate request ownership against the real page.
 *
 * Navigation uses MemoryRouter remount (rerender) instead of createMemoryRouter
 * navigate() because React Router 7 + Vitest jsdom hits an AbortSignal realm
 * mismatch. Production browsers are unaffected; RouteIdentityGate is still
 * covered by unit tests and used by the page on same-document navigations.
 */
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { Estimate, ServiceDetail } from '@/features/catalog/api'
import { ServiceDetailPage } from './ServiceDetailPage'

const { fetchService, estimatePrice } = vi.hoisted(() => ({
  fetchService: vi.fn(),
  estimatePrice: vi.fn(),
}))

vi.mock('@/features/catalog/api', async () => {
  const actual =
    await vi.importActual<typeof import('@/features/catalog/api')>(
      '@/features/catalog/api',
    )
  return {
    ...actual,
    fetchService,
    estimatePrice,
  }
})

vi.mock('@/features/catalog/mediaUrl', () => ({
  resolveMediaUrl: (url: string | null | undefined) => url ?? null,
}))

function detail(
  overrides: Partial<ServiceDetail> & Pick<ServiceDetail, 'id' | 'slug' | 'name'>,
): ServiceDetail {
  return {
    short_description: null,
    main_image_url: null,
    is_featured: false,
    pricing: {
      label: '₹100',
      pricing_model: 'FIXED',
      is_final: true,
    },
    estimated_duration_value: null,
    estimated_duration_unit: null,
    category: { id: 1, name: 'Cleaning', slug: 'cleaning' },
    subcategory: null,
    detailed_description: 'About',
    what_is_included: null,
    what_is_excluded: null,
    preparation_instructions: null,
    service_level_pricing_model: 'FIXED',
    gallery: [],
    variants: [],
    addons: [],
    ...overrides,
  }
}

function estimate(subtotal: string): Estimate {
  return {
    pricing_model: 'FIXED',
    currency: 'INR',
    base_price: subtotal,
    addon_subtotal: '0.00',
    estimated_subtotal: subtotal,
    is_final: true,
    is_configured: true,
    explanation: `Estimate ${subtotal}`,
    duration: null,
  }
}

function pageAt(slug: string) {
  return (
    <MemoryRouter key={slug} initialEntries={[`/services/${slug}`]}>
      <Routes>
        <Route path="/services/:slug" element={<ServiceDetailPage />} />
      </Routes>
    </MemoryRouter>
  )
}

function mountAt(slug: string) {
  const view = render(pageAt(slug))
  return {
    ...view,
    navigate(nextSlug: string) {
      view.rerender(pageAt(nextSlug))
    },
  }
}

describe('ServiceDetailPage request orchestration', () => {
  beforeEach(() => {
    fetchService.mockReset()
    estimatePrice.mockReset()
  })

  afterEach(() => {
    cleanup()
    vi.clearAllMocks()
  })

  it('keeps service B when A resolves after B (route identity)', async () => {
    let resolveA!: (value: { data: ServiceDetail }) => void
    let resolveB!: (value: { data: ServiceDetail }) => void
    const pendingA = new Promise<{ data: ServiceDetail }>((resolve) => {
      resolveA = resolve
    })
    const pendingB = new Promise<{ data: ServiceDetail }>((resolve) => {
      resolveB = resolve
    })

    fetchService.mockImplementation((slug: string) => {
      if (slug === 'service-a') return pendingA
      if (slug === 'service-b') return pendingB
      return Promise.reject(new Error(`unexpected slug ${slug}`))
    })

    const view = mountAt('service-a')
    expect(screen.getByText('Loading…')).toBeTruthy()

    view.navigate('service-b')
    expect(screen.getByText('Loading…')).toBeTruthy()

    resolveB({
      data: detail({ id: 2, slug: 'service-b', name: 'Service B' }),
    })
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Service B' })).toBeTruthy()
    })

    resolveA({
      data: detail({ id: 1, slug: 'service-a', name: 'Service A' }),
    })
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Service B' })).toBeTruthy()
    })
    expect(screen.queryByRole('heading', { name: 'Service A' })).toBeNull()
  })

  it('ignores service A detail error after navigation to B', async () => {
    let rejectA!: (reason?: unknown) => void
    let resolveB!: (value: { data: ServiceDetail }) => void
    const pendingA = new Promise<{ data: ServiceDetail }>((_resolve, reject) => {
      rejectA = reject
    })
    const pendingB = new Promise<{ data: ServiceDetail }>((resolve) => {
      resolveB = resolve
    })

    fetchService.mockImplementation((slug: string) => {
      if (slug === 'service-a') return pendingA
      if (slug === 'service-b') return pendingB
      return Promise.reject(new Error(`unexpected slug ${slug}`))
    })

    const view = mountAt('service-a')
    view.navigate('service-b')

    resolveB({
      data: detail({ id: 2, slug: 'service-b', name: 'Service B' }),
    })
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Service B' })).toBeTruthy()
    })

    rejectA(new Error('network'))
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Service B' })).toBeTruthy()
    })
    expect(screen.queryByText('Service not found')).toBeNull()
  })

  it('does not estimate with service A id after B is active', async () => {
    let resolveA!: (value: { data: ServiceDetail }) => void
    fetchService.mockImplementation((slug: string) => {
      if (slug === 'service-a') {
        return new Promise<{ data: ServiceDetail }>((resolve) => {
          resolveA = resolve
        })
      }
      if (slug === 'service-b') {
        return Promise.resolve({
          data: detail({ id: 2, slug: 'service-b', name: 'Service B' }),
        })
      }
      return Promise.reject(new Error(`unexpected slug ${slug}`))
    })
    estimatePrice.mockResolvedValue({ data: estimate('200.00') })

    const view = mountAt('service-a')
    view.navigate('service-b')
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Service B' })).toBeTruthy()
    })

    resolveA({
      data: detail({ id: 1, slug: 'service-a', name: 'Service A' }),
    })
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Service B' })).toBeTruthy()
    })

    await userEvent.click(screen.getByRole('button', { name: 'Get estimate' }))
    await waitFor(() => {
      expect(estimatePrice).toHaveBeenCalled()
    })
    expect(estimatePrice.mock.calls[0]?.[0]).toMatchObject({ service_id: 2 })
    expect(
      estimatePrice.mock.calls.every(
        (call: unknown[]) => (call[0] as { service_id: number }).service_id !== 1,
      ),
    ).toBe(true)
  })

  it('ignores older estimate response for unchanged inputs', async () => {
    fetchService.mockResolvedValue({
      data: detail({ id: 10, slug: 'fixed-svc', name: 'Fixed Service' }),
    })

    let resolveOlder!: (value: { data: Estimate }) => void
    let resolveNewer!: (value: { data: Estimate }) => void
    const older = new Promise<{ data: Estimate }>((resolve) => {
      resolveOlder = resolve
    })
    const newer = new Promise<{ data: Estimate }>((resolve) => {
      resolveNewer = resolve
    })

    let call = 0
    estimatePrice.mockImplementation(() => {
      call += 1
      return call === 1 ? older : newer
    })

    mountAt('fixed-svc')
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Fixed Service' })).toBeTruthy()
    })

    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Get estimate' }))
    await screen.findByRole('button', { name: 'Calculating…' })
    await user.click(screen.getByRole('button', { name: 'Calculating…' }))

    resolveNewer({ data: estimate('250.00') })
    await waitFor(() => {
      expect(screen.getByText('₹250.00')).toBeTruthy()
    })

    resolveOlder({ data: estimate('100.00') })
    await waitFor(() => {
      expect(screen.getByText('₹250.00')).toBeTruthy()
    })
    expect(screen.queryByText('₹100.00')).toBeNull()
  })

  it('older estimate must not clear loading owned by a newer request', async () => {
    fetchService.mockResolvedValue({
      data: detail({ id: 11, slug: 'load-svc', name: 'Load Service' }),
    })

    let resolveOlder!: (value: { data: Estimate }) => void
    let resolveNewer!: (value: { data: Estimate }) => void
    const older = new Promise<{ data: Estimate }>((resolve) => {
      resolveOlder = resolve
    })
    const newer = new Promise<{ data: Estimate }>((resolve) => {
      resolveNewer = resolve
    })

    let call = 0
    estimatePrice.mockImplementation(() => {
      call += 1
      return call === 1 ? older : newer
    })

    mountAt('load-svc')
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Load Service' })).toBeTruthy()
    })

    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Get estimate' }))
    await screen.findByRole('button', { name: 'Calculating…' })
    await user.click(screen.getByRole('button', { name: 'Calculating…' }))
    expect(screen.getByText('Updating estimate…')).toBeTruthy()

    resolveOlder({ data: estimate('100.00') })
    await waitFor(() => {
      expect(screen.queryByText('₹100.00')).toBeNull()
    })
    expect(screen.getByText('Updating estimate…')).toBeTruthy()

    resolveNewer({ data: estimate('250.00') })
    await waitFor(() => {
      expect(screen.getByText('₹250.00')).toBeTruthy()
    })
    expect(screen.queryByText('Updating estimate…')).toBeNull()
  })

  it('older estimate error must not replace newer estimate state', async () => {
    fetchService.mockResolvedValue({
      data: detail({ id: 12, slug: 'err-svc', name: 'Error Service' }),
    })

    let rejectOlder!: (reason?: unknown) => void
    let resolveNewer!: (value: { data: Estimate }) => void
    const older = new Promise<{ data: Estimate }>((_resolve, reject) => {
      rejectOlder = reject
    })
    const newer = new Promise<{ data: Estimate }>((resolve) => {
      resolveNewer = resolve
    })

    let call = 0
    estimatePrice.mockImplementation(() => {
      call += 1
      return call === 1 ? older : newer
    })

    mountAt('err-svc')
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Error Service' })).toBeTruthy()
    })

    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Get estimate' }))
    await screen.findByRole('button', { name: 'Calculating…' })
    await user.click(screen.getByRole('button', { name: 'Calculating…' }))

    resolveNewer({ data: estimate('300.00') })
    await waitFor(() => {
      expect(screen.getByText('₹300.00')).toBeTruthy()
    })

    rejectOlder(new Error('stale failure'))
    await waitFor(() => {
      expect(screen.getByText('₹300.00')).toBeTruthy()
    })
    expect(screen.queryByText('Could not calculate estimate')).toBeNull()
  })
})
