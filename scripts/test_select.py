# -*- coding: utf-8 -*-
"""Debug level selector - ant-select dropdown"""
import asyncio, os, sys
from playwright.async_api import async_playwright

os.environ['PLAYWRIGHT_BROWSERS_PATH'] = r'D:\tools\playwright-browsers'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

URL = 'https://gamefun66.com'

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto(f'{URL}/manufacture', wait_until='networkidle', timeout=30000)
        await asyncio.sleep(6)

        # Find all ant-select elements
        print('=== Ant Select elements ===')
        selects = await page.query_selector_all('.ant-select')
        print(f'Found {len(selects)} ant-select elements')
        for i, sel in enumerate(selects):
            txt = await sel.inner_text()
            cls = await sel.get_attribute('class')
            print(f'  Select {i}: class={cls[:60]}, text={txt!r}')

        # Try clicking the first ant-select to open dropdown
        if selects:
            await selects[0].click()
            await asyncio.sleep(2)
            print('\nDropdown opened, options:')

            # Find dropdown options
            opts = await page.query_selector_all('.ant-select-dropdown li')
            for i, opt in enumerate(opts):
                txt = await opt.inner_text()
                cls = await opt.get_attribute('class')
                print(f'  Option {i}: class={cls[:40]}, text={txt!r}')

        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
