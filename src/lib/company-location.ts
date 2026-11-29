export function normalizeCity(city: string | null | undefined): string {
  return (city ?? "").trim().replace(/\s+/g, " ").toLocaleLowerCase("ka-GE");
}

export function groupCompaniesByCity<T extends { city?: string | null; name: string }>(companies: T[]) {
  const groups = new Map<string, T[]>();
  for (const company of companies) {
    const city = normalizeCity(company.city);
    const group = groups.get(city) ?? [];
    group.push(company);
    groups.set(city, group);
  }
  return [...groups.entries()]
    .sort(([a], [b]) => {
      if (a === b) return 0;
      if (a === "თბილისი") return -1;
      if (b === "თბილისი") return 1;
      if (!a) return 1;
      if (!b) return -1;
      return a.localeCompare(b, "ka-GE");
    })
    .map(([city, items]) => ({
      city,
      companies: [...items].sort((a, b) => a.name.localeCompare(b.name, "ka-GE")),
    }));
}