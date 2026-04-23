# -*- coding: utf-8 -*-
"""
gamefun66 最终稳定版 - 修正正则 + 等级切换 + 分页翻页
"""
import asyncio, datetime, json, os, re, sys
from playwright.async_api import async_playwright

os.environ['PLAYWRIGHT_BROWSERS_PATH'] = r'D:\tools\playwright-browsers'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

URL = 'https://gamefun66.com'
OUT_FILE = r'd:\workspace\vxkaifa\delta-workshop\data\gamefun_full_data.json'


def parse_manufacture(text):
    """解析特勤处制造 - 修正正则（\\t* 处理空单元格）"""
    items = []
    # 格式: 物品名\n制造时间：X小时\t*\t小时\t总收益\t小时收益\t详情
    # 实际文本: M700狙击步枪\n制造时间：24小时\n\t24\t58,561\t2,440\t详情
    pattern = re.compile(
        r'([^\t\n]+?)\s*制造时间[：:]\s*(\d+)\s*\t*\t(\d+)\s*\t\s*([\d,]+)\s*\t\s*([\d,]+)\s*\t详情',
        re.MULTILINE
    )
    for m in pattern.findall(text):
        name = m[0].replace('\n', ' ').strip()
        hours = int(m[1])
        total = int(m[2].replace(',', ''))
        hourly = int(m[3].replace(',', ''))
        items.append([f"{name}\n制造时间：{hours}小时", str(hours), str(total), str(hourly), "详情"])
    return items


def parse_exchange(text):
    """解析交易行"""
    items = []
    lines = text.replace('\r', '').split('\n')
    i = 0
    while i < len(lines):
        if i + 6 < len(lines):
            name = lines[i].strip()
            sub = lines[i+1].strip()
            price = lines[i+2].strip()
            if re.match(r'^[\d,]+$', price.replace(',', '')) and name and sub:
                today = lines[i+3].strip()
                d7 = lines[i+4].strip()
                d30 = lines[i+5].strip()
                slot = lines[i+6].strip()
                if re.match(r'^[\d,]+$', slot.replace(',', '')):
                    items.append([f"{name}\n{sub}", price, today, d7, d30, slot, "详情"])
                    i += 7
                    continue
        i += 1
    return items


async def get_page_text(page, wait=3):
    """等待并获取页面文本"""
    await asyncio.sleep(wait)
    return await page.inner_text('body')


async def click_element_by_text(page, target_text, timeout=3000):
    """点击包含指定文字的元素"""
    deadline = asyncio.get_event_loop().time() + timeout
    while asyncio.get_event_loop().time() < deadline:
        try:
            elements = await page.query_selector_all('view, div, text, span, button')
            for el in elements:
                try:
                    txt = (await el.inner_text()).strip()
                    if txt == target_text:
                        await el.click()
                        return True
                except:
                    continue
        except:
            pass
        await asyncio.sleep(0.5)
    return False


async def scrape_manufacture_all(page):
    """抓取特勤处制造所有等级"""
    results = []
    await page.goto(f'{URL}/manufacture', wait_until='networkidle', timeout=30000)
    await asyncio.sleep(6)

    # 找所有等级按钮
    text = await get_page_text(page)
    level_btns = re.findall(r'等级[1-5]|创造台|制药台|防具台|工作台', text)
    level_btns = list(dict.fromkeys(level_btns))
    print(f'  Found levels: {level_btns}')

    # 抓取默认等级（等级3）
    page_num = 1
    while True:
        text = await get_page_text(page)
        rows = parse_manufacture(text)
        if rows:
            results.append({'page': page_num, 'level': '等级3', 'rows': rows, 'success': True})
            print(f'    Level=等级3, Page {page_num}: {len(rows)} items')
        page_num += 1

        found = await click_element_by_text(page, str(page_num))
        if not found or page_num > 20:
            break
        await asyncio.sleep(3)

    # 切换其他等级
    for level in level_btns:
        clicked = await click_element_by_text(page, level)
        if not clicked:
            continue
        await asyncio.sleep(3)

        text = await get_page_text(page)
        rows = parse_manufacture(text)
        if rows:
            results.append({'page': 1, 'level': level, 'rows': rows, 'success': True})
            print(f'    Level={level}: {len(rows)} items')

            # 翻页
            page_num = 2
            while True:
                found = await click_element_by_text(page, str(page_num))
                if not found:
                    break
                await asyncio.sleep(3)
                text = await get_page_text(page)
                rows = parse_manufacture(text)
                if rows:
                    results.append({'page': page_num, 'level': level, 'rows': rows, 'success': True})
                    print(f'    Level={level}, Page {page_num}: {len(rows)} items')
                    page_num += 1
                else:
                    break
                if page_num > 20:
                    break

    return results


async def scrape_exchange_all(page):
    """抓取交易行"""
    results = []
    await page.goto(f'{URL}/exchange', wait_until='networkidle', timeout=30000)
    await asyncio.sleep(6)

    text = await get_page_text(page)
    cat_btns = re.findall(r'道具|钥匙|弹药|装备|枪械|配件', text)
    cat_btns = list(dict.fromkeys(cat_btns))
    print(f'  Found categories: {cat_btns}')

    # 默认"所有"分类
    page_num = 1
    while True:
        text = await get_page_text(page)
        rows = parse_exchange(text)
        if rows:
            results.append({'page': page_num, 'category': '所有', 'rows': rows, 'success': True})
            print(f'    所有, Page {page_num}: {len(rows)} items')

        page_num += 1
        found = await click_element_by_text(page, str(page_num))
        if not found:
            break
        await asyncio.sleep(3)
        if page_num > 30:
            break

    # 切换其他分类
    for cat in cat_btns:
        clicked = await click_element_by_text(page, cat)
        if not clicked:
            continue
        await asyncio.sleep(3)

        text = await get_page_text(page)
        rows = parse_exchange(text)
        if rows:
            results.append({'page': 1, 'category': cat, 'rows': rows, 'success': True})
            print(f'    {cat}: {len(rows)} items')

    return results


async def main():
    print('=' * 60)
    print('gamefun66 Final Scraper v3')
    print('=' * 60)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            viewport={'width': 1920, 'height': 3000}
        )
        page = await context.new_page()

        print('\n[1/3] Scraping manufacture...')
        mf = await scrape_manufacture_all(page)

        print('\n[2/3] Scraping exchange...')
        ex = await scrape_exchange_all(page)

        print('\n[3/3] Scraping bullet bag...')
        await page.goto(f'{URL}/bulletBag', wait_until='networkidle', timeout=30000)
        await asyncio.sleep(5)
        text = await get_page_text(page, wait=2)
        bb = [{'text': text, 'success': True}] if text else []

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
        print(f'\nDone! manufacture={mf_total}, exchange={ex_total}')
        await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
