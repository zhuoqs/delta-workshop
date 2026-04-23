# -*- coding: utf-8 -*-
"""Test level switching via JavaScript"""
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
            items.append(name)
    return items

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto(f'{URL}/manufacture', wait_until='networkidle', timeout=30000)
        await asyncio.sleep(6)

        # Check default level
        html = await page.content()
        items0 = parse_mf(html)
        print(f'Default: {items0[:3]}')

        # Try JS click on label.ant-radio-wrapper containing "等级2"
        print('\nJS click on label.ant-radio-wrapper containing 等级2...')
        clicked = await page.evaluate('''() => {
            const labels = document.querySelectorAll('label.ant-radio-wrapper');
            for (const label of labels) {
                if (label.textContent.trim() === '等级2') {
                    label.click();
                    return true;
                }
            }
            return false;
        }''')
        print(f'JS clicked: {clicked}')
        await asyncio.sleep(4)

        html2 = await page.content()
        items2 = parse_mf(html2)
        print(f'After JS click: {items2[:3]}')
        print(f'Content changed: {items0 != items2}')

        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
