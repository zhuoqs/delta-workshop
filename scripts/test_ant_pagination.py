# -*- coding: utf-8 -*-
"""Test Ant Design pagination with CSS selectors"""
import asyncio, os, sys, re
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

os.environ['PLAYWRIGHT_BROWSERS_PATH'] = r'D:\tools\playwright-browsers'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

URL = 'https://gamefun66.com'

def parse_manufacture(html):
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
                items.append([name, hours, total, hourly])
    return items

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto(f'{URL}/manufacture', wait_until='networkidle', timeout=30000)
        await asyncio.sleep(6)

        print('=== Page 1 ===')
        html1 = await page.content()
        items1 = parse_manufacture(html1)
        print(f'Items: {[i[0] for i in items1[:3]]}')

        # Try clicking the ant-pagination-item-2
        print('\nClicking ant-pagination-item-2...')
        try:
            li = await page.query_selector('li.ant-pagination-item-2')
            if li:
                await li.click()
                print('Clicked li.ant-pagination-item-2')
            else:
                # Try a[text="2"]
                await page.click('a:has-text("2")')
                print('Clicked a:has-text("2")')
        except Exception as e:
            print(f'Click error: {e}')
        await asyncio.sleep(3)

        print('\n=== Page 2 ===')
        html2 = await page.content()
        items2 = parse_manufacture(html2)
        print(f'Items: {[i[0] for i in items2[:3]]}')

        print(f'\nSame content: {items1 == items2}')

        # Try page 3
        print('\nClicking page 3...')
        try:
            li3 = await page.query_selector('li.ant-pagination-item-3')
            if li3:
                await li3.click()
                print('Clicked li.ant-pagination-item-3')
        except Exception as e:
            print(f'Click error: {e}')
        await asyncio.sleep(3)

        html3 = await page.content()
        items3 = parse_manufacture(html3)
        print(f'Page 3 Items: {[i[0] for i in items3[:3]]}')
        print(f'Same as page 1: {items1 == items3}')

        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
