import { useEffect, useState } from 'react'
import { listPricing, listServices, updatePricing } from '@/features/catalog/api'
import type { PricingConfig, ServiceListItem } from '@/features/catalog/types'

export function PricingPage() {
  const [rows, setRows] = useState<PricingConfig[]>([])
  const [services, setServices] = useState<ServiceListItem[]>([])
  const [serviceId, setServiceId] = useState<number | ''>('')
  const [error, setError] = useState<string | null>(null)

  async function load() {
    const [pricing, svc] = await Promise.all([
      listPricing({
        service_id: serviceId === '' ? undefined : serviceId,
        page: 1,
      }),
      listServices({ page: 1 }),
    ])
    setRows(pricing.data)
    setServices(svc.data)
  }

  useEffect(() => {
    void load().catch(() => setError('Failed to load pricing'))
  }, [serviceId])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-graphite-900">Pricing</h1>
        <p className="mt-1 text-sm text-graphite-600">
          Active pricing configurations. Create pricing from the service editor.
        </p>
      </div>
      {error ? <p className="text-sm text-red-700">{error}</p> : null}
      <select
        className="rounded-xl border px-3 py-2 text-sm"
        value={serviceId}
        onChange={(e) =>
          setServiceId(e.target.value ? Number(e.target.value) : '')
        }
      >
        <option value="">All services</option>
        {services.map((s) => (
          <option key={s.id} value={s.id}>
            {s.name}
          </option>
        ))}
      </select>
      <div className="overflow-hidden rounded-2xl border bg-white">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-graphite-50 text-graphite-600">
            <tr>
              <th className="px-4 py-3">ID</th>
              <th className="px-4 py-3">Target</th>
              <th className="px-4 py-3">Model</th>
              <th className="px-4 py-3">Amount</th>
              <th className="px-4 py-3">Active</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id} className="border-t">
                <td className="px-4 py-3">{row.id}</td>
                <td className="px-4 py-3">
                  {row.service_id
                    ? `Service #${row.service_id}`
                    : `Variant #${row.variant_id}`}
                </td>
                <td className="px-4 py-3">{row.pricing_model}</td>
                <td className="px-4 py-3">
                  {row.amount ?? row.hourly_rate ?? row.inspection_fee ?? '—'}
                </td>
                <td className="px-4 py-3">{row.is_active ? 'Yes' : 'No'}</td>
                <td className="px-4 py-3">
                  <button
                    type="button"
                    className="text-brand-700"
                    onClick={() =>
                      void updatePricing(row.id, {
                        is_active: !row.is_active,
                      }).then(load)
                    }
                  >
                    Toggle
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
