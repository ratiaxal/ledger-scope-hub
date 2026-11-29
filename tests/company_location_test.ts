import { test, expect } from "bun:test";
import { groupCompaniesByCity } from "../src/lib/company-location";

test("Tbilisi is first even when another city is entered earlier", () => {
  const groups = groupCompaniesByCity([{ name: "ა", city: "ბათუმი" }, { name: "ბ", city: "თბილისი" }]);
  expect(groups.map(g => g.city)).toEqual(["თბილისი", "ბათუმი"]);
});

test("same city names stay together despite extra spaces or input order", () => {
  const groups = groupCompaniesByCity([{ name: "გ", city: "ბათუმი" }, { name: "ბ", city: "ქუთაისი" }, { name: "ა", city: " ბათუმი " }]);
  expect(groups.find(g => g.city === "ბათუმი")?.companies.map(c => c.name)).toEqual(["ა", "გ"]);
  expect(groups).toHaveLength(2);
});

test("existing companies without a city remain visible after named cities", () => {
  const groups = groupCompaniesByCity([{ name: "ძველი", city: null }, { name: "ახალი", city: "ქუთაისი" }]);
  expect(groups.map(g => g.city)).toEqual(["ქუთაისი", ""]);
  expect(groups[1].companies[0].name).toBe("ძველი");
});