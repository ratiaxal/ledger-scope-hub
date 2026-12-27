import asyncio, re
from pathlib import Path
from decimal import Decimal
from datetime import datetime
from zoneinfo import ZoneInfo
from playwright.async_api import async_playwright, expect
from lovable_playwright_defaults import signed_in_context

expect.set_options(timeout=15000)
async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await signed_in_context(browser, viewport={"width":1280,"height":1800})
        page = await context.new_page()
        connection = {}
        def capture(request):
            if '/rest/v1/finance_entries' in request.url:
                connection['base'] = request.url.split('/rest/v1/')[0]
                connection['headers'] = {k:v for k,v in request.headers.items() if k in ('apikey','authorization')}
        page.on('request', capture)
        page.on('pageerror', lambda e: print('PAGEERROR:', e))
        page.on('console', lambda m: m.type == 'error' and print('CONSOLE ERROR:',m.text))
        try:
            await page.goto('http://localhost:8080/overall-finance',wait_until='domcontentloaded')
            await expect(page.get_by_role('heading', name='ზოგადი ფინანსები', exact=True)).to_be_visible()
            await expect(page.get_by_text('შეკვეთების თანხის მთვლელი',exact=True)).to_be_visible()
            async def rows(table,select):
                result=[]
                while True:
                    response=await context.request.get(connection['base']+'/rest/v1/'+table,headers=connection['headers'],params={'select':select,'order':'id','offset':str(len(result)),'limit':'500'})
                    assert response.ok, 'Independent read failed'
                    batch=await response.json()
                    if not batch: return result
                    result.extend(batch)
            companies={c['id']:c['name'] for c in await rows('companies','id,name')}
            orders=await rows('orders','id,company_id,manual_company_name,created_at,status,total_amount')
            def expected(selection,start,end):
                matching=[o for o in orders if o['status']!='canceled' and start<=datetime.fromisoformat(o['created_at'].replace('Z','+00:00')).astimezone(ZoneInfo('Asia/Tbilisi')).date().isoformat()<=end and o['company_id']==selection]
                return len(matching),sum((Decimal(str(o['total_amount'])) for o in matching),Decimal(0))
            async def rpc(selection,start,end,headers=None):
                return await context.request.post(connection['base']+'/rest/v1/rpc/selected_object_order_value_summary',headers=headers or connection['headers'],data={'selected_company_id':selection,'date_from':start,'date_to':end})
            selection=next(o['company_id'] for o in orders if o['company_id'] in companies and o['status']!='canceled')
            for search,start,end in [(selection,'2026-01-01','2026-12-31'),(selection,'2026-12-27','2026-12-27'),(None,'2026-01-01','2026-12-31')]:
                response=await rpc(search,start,end)
                assert response.ok, 'Report request failed'
                data=await response.json()
                actual=(sum(int(r['order_count']) for r in data),sum((Decimal(str(r['total_amount'])) for r in data),Decimal(0)))
                assert actual==expected(search,start,end), 'Totals or date boundaries differ'
            print('PASS: exact company, inclusive single-day, canceled exclusion and all unassigned orders')
            response=await rpc(selection,'2026-12-31','2026-01-01')
            assert response.status==400, 'Reversed range must fail'
            response=await rpc(selection,'2026-01-01','2026-12-31',{'apikey':connection['headers']['apikey']})
            assert response.status in (401,403), 'Anonymous report access must fail'
            print('PASS: invalid date range and anonymous access rejected')
            await page.get_by_role('combobox',name='ობიექტის დასახელება',exact=True).click()
            await expect(page.get_by_role('option')).to_have_count(len(companies)+1)
            await page.get_by_role('option',name=companies[selection],exact=True).click()
            await page.get_by_label('საწყისი თარიღი',exact=True).fill('2026-01-01')
            await page.get_by_label('საბოლოო თარიღი',exact=True).fill('2026-12-31')
            await page.get_by_role('button',name='დათვლა',exact=True).click()
            await expect(page.get_by_test_id('order-value-total')).to_be_visible()
            value=await page.get_by_test_id('order-value-total').inner_text()
            assert Decimal(re.sub(r'[^0-9.]','',value))==expected(selection,'2026-01-01','2026-12-31')[1]
            await page.get_by_text('შეკვეთების თანხის მთვლელი',exact=True).scroll_into_view_if_needed()
            await page.screenshot(path=str(Path(__file__).parent/'calculator.png'))
            await page.reload(wait_until='domcontentloaded')
            await expect(page.get_by_test_id('order-value-total')).to_be_visible()
            await expect(page.get_by_role('combobox',name='ობიექტის დასახელება',exact=True)).to_contain_text(companies[selection])
            await page.get_by_label('საწყისი თარიღი',exact=True).fill('2026-12-31')
            await page.get_by_label('საბოლოო თარიღი',exact=True).fill('2026-01-01')
            await page.get_by_role('button',name='დათვლა',exact=True).click()
            await expect(page.get_by_text('საწყისი თარიღი საბოლოო თარიღზე გვიან არ უნდა იყოს.',exact=True)).to_be_visible()
            await page.get_by_role('combobox',name='ობიექტის დასახელება',exact=True).click()
            await page.get_by_role('option',name='სხვა',exact=True).click()
            await page.get_by_label('საწყისი თარიღი',exact=True).fill('2026-01-01')
            await page.get_by_label('საბოლოო თარიღი',exact=True).fill('2026-12-31')
            await page.get_by_role('button',name='დათვლა',exact=True).click()
            await expect(page.get_by_test_id('order-value-total')).to_be_visible()
            await expect(page.get_by_role('combobox',name='ობიექტის დასახელება',exact=True)).to_contain_text('სხვა')
            value=await page.get_by_test_id('order-value-total').inner_text()
            assert Decimal(re.sub(r'[^0-9.]','',value))==expected(None,'2026-01-01','2026-12-31')[1]
            await page.screenshot(path=str(Path(__file__).parent/'other.png'))
            print('PASS: all companies listed, exact selection totals, reload, date validation and Other totals')
        except Exception:
            print('FAILED at',page.url)
            print(await page.locator('body').aria_snapshot())
            await page.screenshot(path=str(Path(__file__).parent/'failure.png'))
            raise
        finally:
            await browser.close()
asyncio.run(main())
