# -*- coding: utf-8 -*-
"""Test if pagination actually works"""
import asyncio, os, sys
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

os.environ['PLAYWRIGHT_BROWSERS_PATH'] = r'D:\tools\playwright-browsers'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

URL = 'https://gamefun66.com'

async def click_by_text(page, target_text, timeout_ms=5000):
    deadline = asyncio.get_event_loop().time() + timeout_ms / 1000
    while asyncio.get_event_loop().time() < deadline:
        try:
            for selector in ['view', 'div', 'text', 'span', 'button', 'navigator']:
                try:
                    elements = await page.query_selector_all(selector)
                    for el in elements:
                        try:
                            txt = (await el.inner_text()).strip()
                            if target_text in txt or txt == target_text:
                                await el.click()
                                await asyncio.sleep(2)
                                return True
                        except:
                            continue
                except:
                    continue
        except:
            pass
        await asyncio.sleep(0.5)
    return False

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        print('=== Testing Manufacture Pagination ===')
        await page.goto(f'{URL}/manufacture', wait_until='networkidle', timeout=30000)
        await asyncio.sleep(6)

        # Get page 1 content
        html1 = await page.content()
        soup1 = BeautifulSoup(html1, 'lxml')
        t1 = soup1.get_text()
        # Find first item name
        m1 = t1.split('M700')[0] if 'M700' in t1 else ''
        print(f'Page 1 first item area: ...{m1[-30:]}')
        print(f'Page 1 text length: {len(t1)}')

        # Click page 2
        print('\nClicking page 2...')
        clicked = await click_by_text(page, '2')
        print(f'Clicked: {clicked}')
        await asyncio.sleep(3)

        # Get page 2 content
        html2 = await page.content()
        soup2 = BeautifulSoup(html2, 'lxml')
        t2 = soup2.get_text()
        m2 = t2.split('M700')[0] if 'M700' in t2 else ''
        print(f'Page 2 first item area: ...{m2[-30:]}')
        print(f'Page 2 text length: {len(t2)}')

        # Compare
        print(f'\nHTML1 == HTML2: {html1 == html2}')
        print(f'Text1 == Text2: {t1 == t2}')

        # Try inner_text
        print('\n=== inner_text comparison ===')
        await page.goto(f'{URL}/manufacture', wait_until='networkidle', timeout=30000)
        await asyncio.sleep(6)
        inner1 = await page.inner_text('body')
        await click_by_text(page, '2')
        await asyncio.sleep(3)
        inner2 = await page.inner_text('body')
        print(f'inner_text page1 == page2: {inner1 == inner2}')

        # Show first item of each
        lines1 = [l for l in inner1.split('\n') if l.strip() and '制造时间' in l][:2]
        lines2 = [l for l in inner2.split('\n') if l.strip() and '制造时间' in l][:2]
        print(f'Page 1 items with 制造时间: {lines1}')
        print(f'Page 2 items with 制造时间: {lines2}')

        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
