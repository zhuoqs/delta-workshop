# -*- coding: utf-8 -*-
"""Debug HTML table structure"""
import asyncio, os, sys
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

sys.path.insert(0, r'd:\tools\python\envs\playwright-env\lib\site-packages')
os.environ['PLAYWRIGHT_BROWSERS_PATH'] = r'D:\tools\playwright-browsers'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

URL = 'https://gamefun66.com'


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        # Test manufacture page
        print('=== MANUFACTURE PAGE ===')
        await page.goto(f'{URL}/manufacture', wait_until='networkidle', timeout=30000)
        await asyncio.sleep(6)
        html = await page.content()
        
        soup = BeautifulSoup(html, 'lxml')
        
        # Find all tables
        tables = soup.find_all('table')
        print(f'Tables found: {len(tables)}')
        
        for i, table in enumerate(tables):
            print(f'\n--- Table {i+1} ---')
            rows = table.find_all('tr')
            print(f'Rows: {len(rows)}')
            if rows:
                # Print first 3 rows
                for j, row in enumerate(rows[:3]):
                    cells = row.find_all(['td', 'th'])
                    cell_texts = [c.get_text(separator='|', strip=True)[:80] for c in cells]
                    print(f'  Row {j}: {cells.__len__()} cells -> {cell_texts}')
        
        # Test exchange page
        print('\n=== EXCHANGE PAGE ===')
        await page.goto(f'{URL}/exchange', wait_until='networkidle', timeout=30000)
        await asyncio.sleep(6)
        html = await page.content()
        
        soup = BeautifulSoup(html, 'lxml')
        tables = soup.find_all('table')
        print(f'Tables found: {len(tables)}')
        
        for i, table in enumerate(tables):
            print(f'\n--- Table {i+1} ---')
            rows = table.find_all('tr')
            print(f'Rows: {len(rows)}')
            if rows:
                for j, row in enumerate(rows[:3]):
                    cells = row.find_all(['td', 'th'])
                    cell_texts = [c.get_text(separator='|', strip=True)[:80] for c in cells]
                    print(f'  Row {j}: {cells.__len__()} cells -> {cell_texts}')
        
        await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
