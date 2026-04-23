# -*- coding: utf-8 -*-
"""
gamefun66 最终抓取 - 通过完整HTML解析表格数据
使用 page.content() 获取完整HTML，而非 inner_text()
"""
import asyncio, datetime, json, os, re, sys
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

os.environ['PLAYWRIGHT_BROWSERS_PATH'] = r'D:\tools\playwright-browsers'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

URL = 'https://gamefun66.com'
OUT_FILE = r'd:\workspace\vxkaifa\delta-workshop\data\gamefun_full_data.json'


def parse_manufacture_html(html):
    """从HTML解析特勤处制造表格"""
    soup = BeautifulSoup(html, 'html.parser')
    items = []

    # 尝试找表格
    tables = soup.find_all('table')
    for table in tables:
        rows = table.find_all('tr')
        for row in rows:
            cells = [c.get_text(strip=True) for c in row.find_all(['td', 'th'])]
            if len(cells) >= 4 and '制造时间' not in cells[0] and cells[0]:
                name = cells[0]
                hours = cells[1]
                total = cells[2]
                hourly = cells[3]
                if re.match(r'\d+', hours):
                    items.append([f"{name}\n制造时间：{hours}小时", hours, total, hourly, "详情"])

    # 尝试找 flex/grid 布局的卡片
    if not items:
        # 查找包含"制造时间"的元素附近的数据
        all_text = soup.get_text(separator='\t', strip=True)
        pattern = re.compile(
            r'([^\t\n]{2,30}?)\t+(\d{1,3})\t+([\d,]+)\t+([\d,]+)',
            re.MULTILINE
        )
        for m in pattern.findall(all_text):
            name = m[0].strip()
            if name and len(name) > 1:
                hours = m[1]
                total = m[2]
                hourly = m[3]
                items.append([f"{name}\n制造时间：{hours}小时", hours, total, hourly, "详情"])

    return items


def parse_exchange_html(html):
    """从HTML解析交易行表格"""
    soup = BeautifulSoup(html, 'html.parser')
    items = []

    tables = soup.find_all('table')
    for table in tables:
        rows = table.find_all('tr')
        for row in rows:
            cells = [c.get_text(strip=True) for c in row.find_all(['td', 'th'])]
            if len(cells) >= 6:
                name = cells[0]
                sub = cells[1]
                price = cells[2]
                today = cells[3]
                d7 = cells[4]
                d30 = cells[5]
                slot = cells[6] if len(cells) > 6 else price
                if re.match(r'^[\d,]+$', price.replace(',', '')):
                    items.append([f"{name}\n{sub}", price, today, d7, d30, slot, "详情"])

    return items


def parse_bullet_html(html):
    soup = BeautifulSoup(html, 'html.parser')
    return soup.get_text(separator='\n', strip=True)


async def find_pagination_targets(html):
    """从HTML中找到可点击的页码"""
    soup = BeautifulSoup(html, 'html.parser')
    pages = []

    # 找所有文本为数字的view/div
    for el in soup.find_all(['view', 'div', 'button', 'a']):
        txt = el.get_text(strip=True)
        if re.match(r'^\d+$', txt) and int(txt) <= 200:
            pages.append(txt)

    return list(dict.fromkeys(pages))


async def scrape_page(page, route, html_parser, label, max_pages=20):
    """抓取单个路由的数据（支持翻页）"""
    results = []

    await page.goto(f'{URL}/{route}', wait_until='networkidle', timeout=30000)
    await asyncio.sleep(6)

    for page_num in range(1, max_pages + 1):
        # 等待数据加载
        await asyncio.sleep(2)

        # 获取完整HTML
        html = await page.content()
        items = html_parser(html)

        # 同时获取纯文本作为备选
        text = await page.inner_text('body')

        if items:
            results.append({
                'page': page_num,
                'label': label,
                'rows': items,
                'full_text': text[:3000],
                'success': True
            })
            print(f'  [{label}] Page {page_num}: {len(items)} items')
        else:
            # 备选：从纯文本解析
            if page_num == 1:
                # 检查是否有数据
                if '制造时间' in text and 'M700' in text:
                    print(f'  [{label}] Page 1: text has data but HTML parser failed, trying text parse')
                else:
                    print(f'  [{label}] Page 1: NO TABLE DATA found in HTML')
                    print(f'    HTML length: {len(html)}, Text length: {len(text)}')

        # 找下一页按钮
        next_page = str(page_num + 1)

        # 尝试点击
        clicked = await page.evaluate(f'''async () => {{
            // 方案1: 精确匹配数字
            const all = document.querySelectorAll('*');
            for (const el of all) {{
                if (el.childElementCount === 0) {{
                    const t = el.innerText.trim();
                    if (t === '{next_page}') {{
                        el.click();
                        return 'clicked: ' + t;
                    }}
                }}
            }}
            // 方案2: 找下一页符号
            for (const el of all) {{
                const t = el.innerText.trim();
                if (t === '>' || t === '›' || t === '»') {{
                    el.click();
                    return 'next-arrow clicked';
                }}
            }}
            return 'not found';
        }}''')

        if clicked == 'not found':
            print(f'  [{label}] No more pages (pagination not found at page {page_num})')
            break

        print(f'  [{label}] Clicked to page {next_page}: {clicked}')

    return results


async def main():
    print('=' * 60)
    print('gamefun66 HTML Parser Scraper')
    print('=' * 60)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            viewport={'width': 1920, 'height': 3000}
        )
        page = await context.new_page()

        print('\n[1/3] Scraping manufacture...')
        mf = await scrape_page(page, 'manufacture', parse_manufacture_html, 'manufacture', max_pages=10)

        print('\n[2/3] Scraping exchange...')
        ex = await scrape_page(page, 'exchange', parse_exchange_html, 'exchange', max_pages=20)

        print('\n[3/3] Scraping bullet bag...')
        await page.goto(f'{URL}/bulletBag', wait_until='networkidle', timeout=30000)
        await asyncio.sleep(5)
        html = await page.content()
        bb_text = parse_bullet_html(html)
        bb = [{'text': bb_text, 'success': True}] if bb_text else []

        data = {
            'updatedAt': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
            'manufacture': mf,
            'exchange': ex,
            'bulletBag': bb
        }

        os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
        with open(OUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        mf_count = sum(len(pg.get('rows', [])) for pg in mf)
        ex_count = sum(len(pg.get('rows', [])) for pg in ex)
        print(f'\nDone! manufacture={mf_count}, exchange={ex_count}')
        await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
