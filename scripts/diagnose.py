# -*- coding: utf-8 -*-
"""诊断脚本 - 看看实际能抓到什么样的文本"""
import asyncio, os, sys
from playwright.async_api import async_playwright

os.environ['PLAYWRIGHT_BROWSERS_PATH'] = r'D:\tools\playwright-browsers'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

URL = 'https://gamefun66.com'


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            viewport={'width': 1920, 'height': 3000}
        )
        page = await context.new_page()

        print('Opening manufacture page...')
        await page.goto(f'{URL}/manufacture', wait_until='networkidle', timeout=30000)
        await asyncio.sleep(6)

        text = await page.inner_text('body')

        print(f'Total text length: {len(text)} chars')
        print('\n--- TEXT CONTENT (first 3000 chars) ---')
        print(repr(text[:3000]))
        print('\n--- TEXT CONTENT (last 1000 chars) ---')
        print(repr(text[-1000:]))

        # 截图
        await page.screenshot(path=r'd:\workspace\vxkaifa\delta-workshop\screenshots\diagnose_mf.png', full_page=True)
        print('\nScreenshot saved to screenshots/diagnose_mf.png')

        # 尝试通过JS获取完整文本
        full_text = await page.evaluate('''() => {
            // 获取所有文本
            const walker = document.createTreeWalker(
                document.body,
                NodeFilter.SHOW_TEXT,
                null,
                false
            );
            const texts = [];
            let node;
            while (node = walker.nextNode()) {
                const t = node.textContent.trim();
                if (t) texts.push(t);
            }
            return texts.join('\\n');
        }''')
        print(f'\n--- JS TEXT (len={len(full_text)}) ---')
        print(repr(full_text[:2000]))

        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
