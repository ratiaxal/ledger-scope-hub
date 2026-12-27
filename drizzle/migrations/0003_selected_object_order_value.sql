CREATE OR REPLACE FUNCTION public.selected_object_order_value_summary(selected_company_id uuid, date_from date, date_to date)
RETURNS TABLE(object_name text, order_count bigint, total_amount numeric)
LANGUAGE plpgsql STABLE SECURITY INVOKER SET search_path = public AS $$
BEGIN
 IF date_from IS NULL OR date_to IS NULL OR date_from > date_to THEN
  RAISE EXCEPTION 'Valid date range is required' USING ERRCODE = '22023';
 END IF;
 RETURN QUERY
 SELECT CASE WHEN selected_company_id IS NULL THEN 'სხვა' ELSE c.name END,
 count(*), coalesce(sum(o.total_amount), 0)
 FROM public.orders o LEFT JOIN public.companies c ON c.id = o.company_id
 WHERE o.status <> 'canceled'
 AND o.created_at >= (date_from::timestamp AT TIME ZONE 'Asia/Tbilisi')
 AND o.created_at < ((date_to + 1)::timestamp AT TIME ZONE 'Asia/Tbilisi')
 AND ((selected_company_id IS NULL AND o.company_id IS NULL) OR o.company_id = selected_company_id)
 GROUP BY CASE WHEN selected_company_id IS NULL THEN 'სხვა' ELSE c.name END;
END;
$$;
REVOKE EXECUTE ON FUNCTION public.selected_object_order_value_summary(uuid, date, date) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.selected_object_order_value_summary(uuid, date, date) TO authenticated, service_role;