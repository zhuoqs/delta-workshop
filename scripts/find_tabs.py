# -*- coding: utf-8 -*-
"""Find all clickable level selectors"""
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

        # Scroll to top first
        await page.evaluate('window.scrollTo(0, 0)')
        await asyncio.sleep(1)

        # Find all elements containing level text
        print('=== Elements containing level names (y >= 0) ===')
        all_elements = await page.query_selector_all('*')
        for el in all_elements:
            try:
                txt = (await el.inner_text()).strip()
                if txt in ['等级1', '等级2', '等级3', '等级4', '等级5', '制药台', '防具台', '工作台', '技术中心', '技术中心']:
                    rect = await el.bounding_box()
                    tag = await el.evaluate('el => el.tagName')
                    cls = await el.evaluate('el => el.className')
                    parent = await el.evaluate('el => el.parentElement?.tagName + "." + el.parentElement?.className?.split(" ")[0]')
                    if rect and rect['y'] >= 0:
                        print(f'  TAG={tag} CLASS={cls[:50]} TEXT={txt!r} Y={rect["y"]:.0f} PARENT={parent}')
            except:
                continue

        # Also check ant-tabs
        print('\n=== ant-tabs-tab elements ===')
        tabs = await page.query_selector_all('.ant-tabs-tab')
        for i, tab in enumerate(tabs):
            txt = await tab.inner_text()
            cls = await tab.get_attribute('class')
            print(f'  Tab {i}: class={cls[:50]}, text={txt!r}')

        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
