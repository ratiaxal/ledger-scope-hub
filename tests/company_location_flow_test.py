"""Signed-in regression for company location creation, editing and grouping."""
import asyncio
import uuid
from pathlib import Path
from playwright.async_api import async_playwright
from lovable_playwright_defaults import signed_in_context


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await signed_in_context(browser, viewport={"width": 885, "height": 529})
        page = await context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        await page.goto("http://localhost:8080")
        await page.get_by_role("button", name="გასვლა", exact=True).wait_for()
        suffix = uuid.uuid4().hex[:8]
        names = [f"შემოწმება {suffix} {i}" for i in range(3)]
        output = Path("/tmp/browser/company-location")
        output.mkdir(parents=True, exist_ok=True)
        try:
            for name, city, district in zip(names, ["ბათუმი", "თბილისი", " ბათუმი "], ["ძველი ბათუმი", "საბურთალო", "ბონი"]):
                await page.get_by_role("button", name="კომპანიის დამატება", exact=True).first.click()
                dialog = page.get_by_role("dialog")
                await dialog.get_by_label("კომპანიის სახელი *").fill(name)
                await dialog.get_by_label("ქალაქი", exact=True).fill(city)
                await dialog.get_by_label("უბანი", exact=True).fill(district)
                await dialog.get_by_role("button", name="კომპანიის დამატება", exact=True).click()
                await dialog.wait_for(state="hidden")
                await page.get_by_role("button", name=name + " — რედაქტირება", exact=True).wait_for()
            await page.reload()
            await page.get_by_role("button", name=names[2] + " — რედაქტირება", exact=True).wait_for()
            city_sections = page.locator("section").filter(has=page.get_by_role("heading", level=2))
            assert await city_sections.first.get_attribute("aria-label") == "თბილისი"
            batumi = page.get_by_role("region", name="ბათუმი", exact=True)
            for name in [names[0], names[2]]:
                assert await batumi.get_by_role("button", name=name + " — რედაქტირება", exact=True).count() == 1
            await page.get_by_role("button", name=names[0] + " — რედაქტირება", exact=True).click()
            dialog = page.get_by_role("dialog")
            assert await dialog.get_by_label("ქალაქი", exact=True).input_value() == "ბათუმი"
            assert await dialog.get_by_label("უბანი", exact=True).input_value() == "ძველი ბათუმი"
            await dialog.get_by_label("ქალაქი", exact=True).fill("თბილისი")
            await dialog.get_by_label("უბანი", exact=True).fill("ვაკე")
            await dialog.get_by_role("button", name="შენახვა", exact=True).click()
            await dialog.wait_for(state="hidden")
            await page.reload()
            tbilisi = page.get_by_role("region", name="თბილისი", exact=True)
            await tbilisi.get_by_role("button", name=names[0] + " — რედაქტირება", exact=True).wait_for()
            await tbilisi.screenshot(path=str(output / "grouped.png"))
            await page.get_by_role("button", name=names[0] + " — რედაქტირება", exact=True).click()
            assert await dialog.get_by_label("ქალაქი", exact=True).input_value() == "თბილისი"
            assert await dialog.get_by_label("უბანი", exact=True).input_value() == "ვაკე"
            await dialog.screenshot(path=str(output / "edit.png"))
            await dialog.get_by_role("button", name="გაუქმება", exact=True).click()
            for width, height in [(390, 844), (1280, 1800)]:
                await page.set_viewport_size({"width": width, "height": height})
                await page.get_by_role("button", name="კომპანიის დამატება", exact=True).first.click()
                await dialog.get_by_label("ქალაქი", exact=True).scroll_into_view_if_needed()
                await dialog.screenshot(path=str(output / f"form-{width}.png"))
                box = await dialog.bounding_box()
                assert box and box["x"] >= 0 and box["x"] + box["width"] <= width
                await dialog.get_by_role("button", name="გაუქმება", exact=True).click()
                await dialog.wait_for(state="hidden")
            assert not errors, errors
            print("PASS: signed-in company creation and editing persist city/district; Tbilisi first; matching cities grouped; forms fit mobile and desktop")
        finally:
            await page.goto("http://localhost:8080")
            await page.get_by_role("button", name="გასვლა", exact=True).wait_for()
            for name in names:
                button = page.get_by_role("button", name=name + " — წაშლა", exact=True)
                if await button.count():
                    await button.click()
                    await button.wait_for(state="detached")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())