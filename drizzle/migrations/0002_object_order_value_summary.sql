CREATE OR REPLACE FUNCTION public.object_order_value_summary(object_search text, date_from date, date_to date)
RETURNS TABLE(object_name text, order_count bigint, total_amount numeric)
LANGUAGE plpgsql STABLE SECURITY INVOKER SET search_path = public AS $$
BEGIN
  IF date_from IS NULL OR date_to IS NULL OR date_from > date_to OR nullif(btrim(object_search), '') IS NULL THEN
    RAISE EXCEPTION 'Object name and valid date range are required' USING ERRCODE = '22023';
  END IF;
  RETURN QUERY
  SELECT coalesce(c.name, o.manual_company_name, 'უცნობი') AS object_name,
         count(*) AS order_count, coalesce(sum(o.total_amount), 0) AS total_amount
  FROM public.orders o LEFT JOIN public.companies c ON c.id = o.company_id
  WHERE o.status <> 'canceled'
    AND o.created_at >= (date_from::timestamp AT TIME ZONE 'Asia/Tbilisi')
    AND o.created_at < ((date_to + 1)::timestamp AT TIME ZONE 'Asia/Tbilisi')
    AND strpos(lower(coalesce(c.name, o.manual_company_name, 'უცნობი')), lower(btrim(object_search))) > 0
  GROUP BY o.company_id, coalesce(c.name, o.manual_company_name, 'უცნობი')
  ORDER BY object_name;
END;
$$;
REVOKE EXECUTE ON FUNCTION public.object_order_value_summary(text, date, date) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.object_order_value_summary(text, date, date) TO authenticated, service_role;
CREATE INDEX IF NOT EXISTS orders_created_at_report_idx ON public.orders (created_at) WHERE status <> 'canceled';