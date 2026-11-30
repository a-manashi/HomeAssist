import { FormEvent, useEffect, useState } from 'react'
import {
  createAddress,
  deleteAddress,
  listAddresses,
  updateAddress,
  type Address,
  type AddressInput,
} from '@/lib/auth-api'

const emptyForm: AddressInput = {
  label: 'Home',
  recipient_name: '',
  phone_number: '',
  address_line_1: '',
  address_line_2: null,
  landmark: null,
  locality: '',
  city: 'Kolkata',
  state: 'West Bengal',
  postal_code: '',
  latitude: null,
  longitude: null,
  is_default: true,
}

export function AddressesPage() {
  const [rows, setRows] = useState<Address[]>([])
  const [form, setForm] = useState<AddressInput>(emptyForm)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  async function reload() {
    const data = await listAddresses()
    setRows(data)
  }

  useEffect(() => {
    void reload().catch(() => setError('Failed to load addresses'))
  }, [])

  function startEdit(address: Address) {
    setEditingId(address.id)
    setForm({
      label: address.label,
      recipient_name: address.recipient_name,
      phone_number: address.phone_number,
      address_line_1: address.address_line_1,
      address_line_2: address.address_line_2,
      landmark: address.landmark,
      locality: address.locality,
      city: address.city,
      state: address.state,
      postal_code: address.postal_code,
      latitude: address.latitude,
      longitude: address.longitude,
      is_default: address.is_default,
    })
  }

  function resetForm() {
    setEditingId(null)
    setForm(emptyForm)
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError(null)
    try {
      if (editingId) {
        await updateAddress(editingId, form)
      } else {
        await createAddress(form)
      }
      resetForm()
      await reload()
    } catch {
      setError('Could not save address.')
    } finally {
      setLoading(false)
    }
  }

  async function onDelete(id: number) {
    if (!window.confirm('Delete this address?')) return
    await deleteAddress(id)
    await reload()
  }

  async function makeDefault(address: Address) {
    await updateAddress(address.id, { is_default: true })
    await reload()
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <h1 className="text-2xl font-semibold text-graphite-900">Addresses</h1>
      <p className="mt-2 text-sm text-graphite-600">
        Add and manage service addresses for your bookings later.
      </p>

      <ul className="mt-8 space-y-3">
        {rows.map((row) => (
          <li
            key={row.id}
            className="rounded-2xl border border-graphite-200 bg-white p-4"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="font-medium text-graphite-900">
                  {row.label}
                  {row.is_default ? (
                    <span className="ml-2 text-xs text-brand-700">Default</span>
                  ) : null}
                </p>
                <p className="mt-1 text-sm text-graphite-600">
                  {row.recipient_name} · {row.phone_number}
                </p>
                <p className="text-sm text-graphite-600">
                  {row.address_line_1}
                  {row.address_line_2 ? `, ${row.address_line_2}` : ''}
                </p>
                <p className="text-sm text-graphite-600">
                  {row.locality}, {row.city}, {row.state} {row.postal_code}
                </p>
              </div>
              <div className="flex gap-2 text-sm">
                {!row.is_default ? (
                  <button
                    type="button"
                    onClick={() => void makeDefault(row)}
                    className="text-brand-700 hover:underline"
                  >
                    Set default
                  </button>
                ) : null}
                <button
                  type="button"
                  onClick={() => startEdit(row)}
                  className="text-graphite-700 hover:underline"
                >
                  Edit
                </button>
                <button
                  type="button"
                  onClick={() => void onDelete(row.id)}
                  className="text-red-600 hover:underline"
                >
                  Delete
                </button>
              </div>
            </div>
          </li>
        ))}
        {rows.length === 0 ? (
          <li className="text-sm text-graphite-500">No addresses yet.</li>
        ) : null}
      </ul>

      <form
        onSubmit={onSubmit}
        className="mt-10 space-y-3 rounded-2xl border border-graphite-200 bg-white p-5"
      >
        <h2 className="text-lg font-medium">
          {editingId ? 'Edit address' : 'Add address'}
        </h2>
        {(
          [
            ['label', 'Label'],
            ['recipient_name', 'Recipient name'],
            ['phone_number', 'Phone'],
            ['address_line_1', 'Address line 1'],
            ['address_line_2', 'Address line 2'],
            ['landmark', 'Landmark'],
            ['locality', 'Locality'],
            ['city', 'City'],
            ['state', 'State'],
            ['postal_code', 'Postal code'],
          ] as const
        ).map(([key, label]) => (
          <label key={key} className="block text-sm font-medium">
            {label}
            <input
              value={(form[key] as string | null) ?? ''}
              onChange={(e) =>
                setForm((prev) => ({
                  ...prev,
                  [key]: e.target.value || null,
                }))
              }
              required={
                key !== 'address_line_2' &&
                key !== 'landmark'
              }
              className="mt-1 w-full rounded-xl border border-graphite-300 px-3 py-2"
            />
          </label>
        ))}
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={form.is_default}
            onChange={(e) =>
              setForm((prev) => ({ ...prev, is_default: e.target.checked }))
            }
          />
          Default address
        </label>
        {error ? <p className="text-sm text-red-600">{error}</p> : null}
        <div className="flex gap-3">
          <button
            type="submit"
            disabled={loading}
            className="rounded-xl bg-brand-700 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
          >
            {loading ? 'Saving…' : editingId ? 'Update' : 'Add'}
          </button>
          {editingId ? (
            <button
              type="button"
              onClick={resetForm}
              className="rounded-xl border border-graphite-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
          ) : null}
        </div>
      </form>
    </div>
  )
}
