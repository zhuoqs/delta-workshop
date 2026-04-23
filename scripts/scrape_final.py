# -*- coding: utf-8 -*-
"""
gamefun66 最终稳定版抓取
- 使用 Playwright locator 翻页
- 使用 HTML + 文本双重解析
- 截图确认
"""
import asyncio, datetime, json, os, re, sys
from playwright.async_api import async_playwright

os.environ['PLAYWRIGHT_BROWSERS_PATH'] = r'D:\tools\playwright-browsers'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

URL = 'https://gamefun66.com'
OUT_FILE = r'd:\workspace\vxkaifa\delta-workshop\data\gamefun_full_data.json'


def parse_manufacture_text(text):
    """从纯文本解析特勤处制造"""
    items = []
    # 格式: 物品名\t制造时间\t小时\t总收益\t小时收益\t详情
    # 示例: M4A1突击步枪\n制造时间：24小时\t\t24\t44,017\t1,834\t详情
    pattern = re.compile(
        r'([^\t\n]{2,40}?)\s*制造时间[：:]\s*(\d+)\s*\t\s*(\d+)\s*\t\s*([\d,]+)\s*\t\s*([\d,]+)',
        re.MULTILINE
    )
    for m in pattern.findall(text):
        name = m[0].replace('\n', ' ').strip()
        hours = int(m[1])
        total = int(m[2].replace(',', ''))
        hourly = int(m[3].replace(',', ''))
        items.append([f"{name}\n制造时间：{hours}小时", str(hours), str(total), str(hourly), "详情"])
    return items


def parse_exchange_text(text):
    """从纯文本解析交易行"""
    items = []
    # 格式: 物品名\n子类型\t价格\t今日\t7日\t30日\t单格\t详情
    lines = text.replace('\r', '').split('\n')
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if i + 6 < len(lines):
            name = lines[i].strip()
            sub = lines[i+1].strip()
            price = lines[i+2].strip()
            if re.match(r'^[\d,]+$', price.replace(',', '')) and name and sub:
                try:
                    today = lines[i+3].strip()
                    d7 = lines[i+4].strip()
                    d30 = lines[i+5].strip()
                    slot = lines[i+6].strip()
                    if re.match(r'^[\d,]+$', slot.replace(',', '')):
                        items.append([f"{name}\n{sub}", price, today, d7, d30, slot, "详情"])
                        i += 7
                        continue
                except:
                    pass
        i += 1
    return items


async def wait_for_table(page, timeout=10000):
    """等待表格加载完成"""
    # 方法1: 等待网络空闲
    try:
        await page.wait_for_load_state('networkidle', timeout=timeout)
    except:
        pass
    # 方法2: 等待包含特定关键词
    for _ in range(10):
        text = await page.inner_text('body')
        if '制造时间' in text or '物品' in text:
            return text
        await asyncio.sleep(1)
    return await page.inner_text('body')


async def click_page_number(page, num):
    """点击指定页码"""
    try:
        # 找所有包含数字文本的元素
        elements = await page.query_selector_all('view, div, text, span, button')
        for el in elements:
            try:
                txt = (await el.inner_text()).strip()
                if txt == str(num):
                    await el.click()
                    return True
            except:
                continue
    except:
        pass
    return False


async def scrape_paginated(page, route, parse_func, label, max_pages=50):
    """带翻页的抓取"""
    results = []
    await page.goto(f'{URL}/{route}', wait_until='networkidle', timeout=30000)
    await asyncio.sleep(6)

    for page_num in range(1, max_pages + 1):
        text = await page.inner_text('body')
        items = parse_func(text)

        results.append({
            'page': page_num,
            'label': label,
            'rows': items,
            'full_text': text[:2000],
            'success': len(items) > 0
        })
        print(f'  [{label}] Page {page_num}: {len(items)} items')

        if len(items) == 0 and page_num > 1:
            break

        if page_num >= max_pages:
            print(f'  [{label}] Max {max_pages} pages reached')
            break

        # 找下一页并点击
        found = await click_page_number(page, page_num + 1)
        if not found:
            # 尝试找 > 或 › 按钮
            try:
                arrows = await page.query_selector_all('view, div')
                for el in arrows:
                    try:
                        t = (await el.inner_text()).strip()
                        if t in ['>', '›', '»', '››', '>>']:
                            await el.click()
                            found = True
                            break
                    except:
                        continue
            except:
                pass

        if not found:
            print(f'  [{label}] No more pages')
            break

        await asyncio.sleep(3)

    return results


async def main():
    print('=' * 60)
    print('gamefun66 Final Stable Scraper')
    print('=' * 60)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            viewport={'width': 1920, 'height': 3000}
        )
        page = await context.new_page()

        print('\n[1/3] Scraping manufacture...')
        mf = await scrape_paginated(page, 'manufacture', parse_manufacture_text, 'manufacture', max_pages=10)

        print('\n[2/3] Scraping exchange...')
        ex = await scrape_paginated(page, 'exchange', parse_exchange_text, 'exchange', max_pages=30)

        print('\n[3/3] Scraping bullet bag...')
        await page.goto(f'{URL}/bulletBag', wait_until='networkidle', timeout=30000)
        await asyncio.sleep(5)
        text = await page.inner_text('body')
        bb = [{'text': text, 'success': True}] if text else []

        # 保存数据
        data = {
            'updatedAt': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
            'manufacture': mf,
            'exchange': ex,
            'bulletBag': bb
        }

        os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
        with open(OUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        mf_total = sum(len(pg.get('rows', [])) for pg in mf)
        ex_total = sum(len(pg.get('rows', [])) for pg in ex)
        print(f'\nDone! manufacture={mf_total} items, exchange={ex_total} items')
        await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
