## Product removal
- Remove warehouse products by setting `products.is_deleted`; filter active warehouse and order-selection queries by this flag, while retaining historical joins so deletion never destroys order totals, gifts, or product names.

## Company location
- Store city and district as separate nullable company fields and group through `src/lib/company-location.ts`; this preserves older records and keeps ordering independently testable.