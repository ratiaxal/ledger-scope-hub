## Product removal
- Remove warehouse products by setting `products.is_deleted`; filter active warehouse and order-selection queries by this flag, while retaining historical joins so deletion never destroys order totals, gifts, or product names.

## Company list
- Keep the company list ordered by creation time, without city-based grouping; unused location columns may remain to avoid destructive schema changes.