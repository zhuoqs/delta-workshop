# -*- coding: utf-8 -*-
"""Debug level switching in manufacture page"""
import asyncio, os, sys, re
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

os.environ['PLAYWRIGHT_BROWSERS_PATH'] = r'D:\tools\playwright-browsers'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

URL = 'https://gamefun66.com'

def parse_mf(html):
    items = []
    soup = BeautifulSoup(html, 'lxml')
    for table in soup.find_all('table'):
        for row in table.find_all('tr'):
            cells = row.find_all(['td', 'th'])
            if len(cells) < 4: continue
            if '物品' in cells[0].get_text(): continue
            raw = cells[0].get_text(separator='|', strip=True)
            parts = raw.split('|')
            if len(parts) < 2: continue
            name = parts[0].strip()
            time_str = parts[-1].strip()
            hm = re.search(r'(\d+)', time_str)
            if not hm: continue
            hours = int(hm.group(1))
            total = int(cells[2].get_text(strip=True).replace(',',''))
            hourly = int(cells[3].get_text(strip=True).replace(',',''))
            if total > 0:
                items.append(name)
    return items

async def click_by_text(page, target_text):
    for selector in ['view', 'div', 'text', 'span', 'button', 'navigator', 'li', 'a']:
        try:
            elements = await page.query_selector_all(selector)
            for el in elements:
                try:
                    txt = (await el.inner_text()).strip()
                    if txt == target_text:
                        rect = await el.bounding_box()
                        tag = await el.evaluate('el => el.tagName')
                        cls = await el.evaluate('el => el.className')
                        print(f'  Clicking TAG={tag} CLASS={cls[:50]} TEXT={txt!r} RECT={rect}')
                        await el.click()
                        await asyncio.sleep(2)
                        return True
                except:
                    continue
        except:
            continue
    return False

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto(f'{URL}/manufacture', wait_until='networkidle', timeout=30000)
        await asyncio.sleep(6)

        # Page 1 - default level
        html = await page.content()
        items1 = parse_mf(html)
        print(f'Default level (page 1): {items1[:3]}')

        # Try page 2
        li2 = await page.query_selector('li.ant-pagination-item-2')
        if li2:
            await li2.click()
            await asyncio.sleep(3)
        html2 = await page.content()
        items2 = parse_mf(html2)
        print(f'Default level (page 2): {items2[:3]}')

        # Now try to switch to 等级2
        print('\nTrying to switch to 等级2...')
        # First, find all elements with "等级2" text
        for selector in ['view', 'div', 'text', 'span', 'button', 'navigator', 'li', 'a']:
            try:
                elements = await page.query_selector_all(selector)
                for el in elements:
                    try:
                        txt = (await el.inner_text()).strip()
                        if txt == '等级2':
                            rect = await el.bounding_box()
                            tag = await el.evaluate('el => el.tagName')
                            cls = await el.evaluate('el => el.className')
                            print(f'  Found TAG={tag} CLASS={cls[:60]} TEXT={txt!r} RECT={rect}')
                    except:
                        continue
            except:
                continue

        # Click it
        clicked = await click_by_text(page, '等级2')
        print(f'  Clicked: {clicked}')
        await asyncio.sleep(4)

        html3 = await page.content()
        items3 = parse_mf(html3)
        print(f'After 等级2 switch: {items3[:3]}')

        # Try page 2 on 等级2
        li2b = await page.query_selector('li.ant-pagination-item-2')
        if li2b:
            await li2b.click()
            await asyncio.sleep(3)
        html4 = await page.content()
        items4 = parse_mf(html4)
        print(f'等级2 page 2: {items4[:3]}')

        print(f'\nLevel switch worked: {items1 != items3}')
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
