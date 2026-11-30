# Phase 3 — Pricing Engine

## Models

| Model | Behaviour |
|---|---|
| FIXED | Final catalogue amount + add-ons (`is_final=true`) |
| STARTING_FROM | Indicative starting amount (`is_final=false`) |
| HOURLY | Requires `duration_minutes`; billable = max(min, ceil_div(duration, increment)*increment); estimate = (rate × billable_minutes) / 60 |
| INSPECTION_BASED | Optional inspection fee; never invents a final job quote |

## Precedence

1. Active variant pricing  
2. Else active service pricing (estimate sets `pricing_source=service` and notes the fallback)  
3. Else unconfigured (no fabricated amount)

Active uniqueness uses `activation_slot='active'` with UNIQUE constraints (multiple inactive NULLs allowed).

## Inspection fee credit

`inspection_fee_credited` is catalogue configuration only:

- When `true`, estimates explain that the fee **may be credited toward approved work at booking time**.
- When `false`, estimates explain the fee is separate and **not credited**.
- Catalogue estimates **do not deduct** the fee from a future job total (booking snapshots are Phase 4+).
- `estimated_subtotal` for inspection-based pricing is inspection fee + selected add-ons for the visit, never a final service quote.

## Money

SQL `DECIMAL(12,2)`, Python `Decimal`, API decimal strings. Currency `INR`.
Amounts are bounded to `DECIMAL(12,2)` maxima. Hourly duration is capped at 10080 minutes (7 days).

## Published services

Admin mutations that deactivate the last usable pricing for a **published** service are rejected (`pricing_required`). Publish also requires `available_everywhere` or ≥1 active service-area link.

## Future booking price snapshots

When Phase 5 bookings are implemented, booking records **must** store immutable snapshots of:

- service/variant/add-on names and IDs
- pricing model, currency, component amounts
- duration / quantities used in the estimate
- `is_final`, `pricing_source`, and explanation at booking time
- inspection fee credit intent at booking time

Do **not** reconstruct historical prices by re-reading live catalogue rows.
