import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Calculator } from "lucide-react";
import { supabase } from "@/integrations/supabase/client";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

const money = (value: number) => `${value.toLocaleString("ka-GE", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ₾`;

export default function OrderValueCalculator() {
  const [params, setParams] = useSearchParams();
  const search = params.get("orderObject") || "";
  const from = params.get("ordersFrom") || "";
  const to = params.get("ordersTo") || "";
  const [objectInput, setObjectInput] = useState(search);
  const [fromInput, setFromInput] = useState(from);
  const [toInput, setToInput] = useState(to);
  const [validation, setValidation] = useState("");
  const companies = useQuery({
    queryKey: ["order-calculator-companies"],
    queryFn: async () => {
      const result: { id: string; name: string }[] = [];
      while (true) {
        const { data, error } = await supabase.from("companies").select("id,name").order("created_at").order("id").range(result.length, result.length + 499);
        if (error) throw error;
        if (!data.length) return result;
        result.push(...data);
      }
    },
  });
  const valid = (search === "other" || !!companies.data?.some(company => company.id === search)) && /^\d{4}-\d{2}-\d{2}$/.test(from) && /^\d{4}-\d{2}-\d{2}$/.test(to) && from <= to;
  const report = useQuery({
    queryKey: ["object-order-value", search, from, to],
    enabled: valid,
    queryFn: async () => {
      const { data, error } = await supabase.rpc("selected_object_order_value_summary", { selected_company_id: search === "other" ? null : search, date_from: from, date_to: to });
      if (error) throw error;
      return data;
    },
  });
  const rows = report.data || [];
  const total = rows.reduce((sum, row) => sum + Number(row.total_amount), 0);
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2"><Calculator className="h-5 w-5" />შეკვეთების თანხის მთვლელი</CardTitle>
        <CardDescription>აირჩიეთ შპს და პერიოდი. „სხვა“ აერთიანებს შპს-ის გარეშე გაყიდვებს. ითვლება შეკვეთის სრული თანხა და არა მხოლოდ მიღებული გადახდა.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <form className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 items-end" onSubmit={(event) => {
          event.preventDefault();
          if (!objectInput.trim() || !fromInput || !toInput) { setValidation("მიუთითეთ ობიექტი და ორივე თარიღი."); return; }
          if (fromInput > toInput) { setValidation("საწყისი თარიღი საბოლოო თარიღზე გვიან არ უნდა იყოს."); return; }
          setValidation("");
          setParams(previous => {
            const next = new URLSearchParams(previous);
            next.delete("object"); next.set("orderObject", objectInput); next.set("ordersFrom", fromInput); next.set("ordersTo", toInput);
            return next;
          });
          if (objectInput.trim() === search && fromInput === from && toInput === to) void report.refetch();
        }}>
          <div className="space-y-2"><Label htmlFor="calculator-object">ობიექტის დასახელება</Label>
            <Select value={objectInput} onValueChange={setObjectInput} disabled={companies.isPending || companies.isError}>
              <SelectTrigger id="calculator-object"><SelectValue placeholder={companies.isPending ? "იტვირთება..." : "აირჩიეთ ობიექტი"} /></SelectTrigger>
              <SelectContent><SelectItem value="other">სხვა</SelectItem>{companies.data?.map(company => <SelectItem key={company.id} value={company.id}>{company.name}</SelectItem>)}</SelectContent>
            </Select>
          </div>
          <div className="space-y-2"><Label htmlFor="calculator-from">საწყისი თარიღი</Label><Input id="calculator-from" type="date" value={fromInput} onChange={e => setFromInput(e.target.value)} required /></div>
          <div className="space-y-2"><Label htmlFor="calculator-to">საბოლოო თარიღი</Label><Input id="calculator-to" type="date" value={toInput} onChange={e => setToInput(e.target.value)} required /></div>
          <Button type="submit" disabled={report.isFetching}>დათვლა</Button>
        </form>
        {companies.isError && <div role="alert" className="text-destructive">ობიექტების სია ვერ ჩაიტვირთა.<Button variant="outline" className="ml-2" onClick={() => void companies.refetch()}>ხელახლა ჩატვირთვა</Button></div>}
        <p className="text-sm text-muted-foreground">ორივე დღე ითვლება სრულად, საქართველოს დროით, შეკვეთის შექმნის თარიღის მიხედვით. გაუქმებული შეკვეთები არ ითვლება. მიმდინარე ბალანსი არ იცვლება.</p>
        {validation && <p role="alert" className="text-destructive">{validation}</p>}
        {valid && report.isFetching && <p role="status">მიმდინარეობს დათვლა...</p>}
        {valid && report.isError && <div role="alert" className="text-destructive">შეკვეთების დათვლა ვერ მოხერხდა. სცადეთ ხელახლა.<Button variant="outline" className="ml-2" onClick={() => void report.refetch()}>ხელახლა ცდა</Button></div>}
        {valid && report.isSuccess && !report.isFetching && <div aria-live="polite" className="space-y-4">
          <div className="rounded-lg border p-4"><p className="text-sm text-muted-foreground">შეკვეთების ჯამური თანხა</p><p className="text-3xl font-bold text-primary" data-testid="order-value-total">{money(total)}</p><p className="text-sm text-muted-foreground">შეკვეთების რაოდენობა: {rows.reduce((sum, row) => sum + Number(row.order_count), 0)}</p><p className="text-sm text-muted-foreground">პერიოდი: {from} — {to}</p></div>
          {rows.length === 0 ? <p>ამ ობიექტისთვის მითითებულ პერიოდში შეკვეთები ვერ მოიძებნა.</p> : <div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr className="border-b text-left"><th className="p-2">ობიექტი</th><th className="p-2">შეკვეთები</th><th className="p-2">თანხა</th></tr></thead><tbody>{rows.map((row, index) => <tr key={`${row.object_name}-${index}`} className="border-b"><td className="p-2">{row.object_name}</td><td className="p-2">{row.order_count}</td><td className="p-2 font-medium">{money(Number(row.total_amount))}</td></tr>)}</tbody></table></div>}
        </div>}
      </CardContent>
    </Card>
  );
}