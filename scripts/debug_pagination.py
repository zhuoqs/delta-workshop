# -*- coding: utf-8 -*-
"""Debug: find all clickable '2' elements"""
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

        # Find ALL elements with text "2"
        print('=== All elements containing "2" ===')
        for selector in ['view', 'div', 'text', 'span', 'button', 'navigator', 'a']:
            try:
                elements = await page.query_selector_all(selector)
                for el in elements:
                    try:
                        txt = (await el.inner_text()).strip()
                        if txt == '2':
                            tag = await el.evaluate('el => el.tagName')
                            cls = await el.evaluate('el => el.className')
                            rect = await el.bounding_box()
                            print(f'  TAG={tag} CLASS={cls[:40]} TEXT={txt!r} RECT={rect}')
                    except:
                        continue
            except:
                continue

        # Also check with JS evaluate
        print('\n=== JS querySelectorAll "2" ===')
        result = await page.evaluate('''() => {
            const all = document.querySelectorAll("*");
            const found = [];
            all.forEach(el => {
                if (el.childNodes.length === 1 && el.textContent.trim() === "2") {
                    found.push({
                        tag: el.tagName,
                        cls: el.className,
                        text: el.textContent.trim(),
                        rect: el.getBoundingClientRect()
                    });
                }
            });
            return found;
        }''')
        for r in result:
            print(f'  {r}')

        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
