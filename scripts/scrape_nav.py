"""
gamefun66.com - 导航到各页面抓取完整数据
"""
import asyncio
import json
import os
from playwright.async_api import async_playwright

os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "D:\\tools\\playwright-browsers"

async def scrape_all_pages():
    all_pages_data = {}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 3000}
        )
        page = await context.new_page()

        async def capture_page(name, url, wait_time=6):
            print(f"\n{'='*70}")
            print(f"导航到: {name} ({url})")
            print(f"{'='*70}")

            try:
                await page.goto(url, wait_until="networkidle", timeout=20000)
                await asyncio.sleep(wait_time)

                text = await page.inner_text("body")
                all_pages_data[name] = {
                    "url": url,
                    "text": text
                }

                print(f"\n页面文本（前2000字符）:")
                print(text[:2000])

                # 截图
                safe_name = name.replace("/", "_").replace(" ", "_")
                screenshot_path = f"d:/workspace/vxkaifa/delta-workshop/screenshots/gamefun_{safe_name}.png"
                await page.screenshot(path=screenshot_path, full_page=True)
                print(f"\n截图已保存: {screenshot_path}")

            except Exception as e:
                print(f"Error: {e}")
                all_pages_data[name] = {"error": str(e)}

        # 1. 首页
        await capture_page("首页", "https://gamefun66.com/", wait_time=8)

        # 2. 特勤处制造 - 尝试多种路由
        await capture_page("特勤处制造", "https://gamefun66.com/#/craft", wait_time=6)
        await capture_page("特勤处制造2", "https://gamefun66.com/#/make", wait_time=6)

        # 3. 交易行 - 尝试多种路由
        await capture_page("交易行", "https://gamefun66.com/#/trade", wait_time=6)
        await capture_page("交易行2", "https://gamefun66.com/#/market", wait_time=6)

        # 4. 子弹收益
        await capture_page("子弹收益", "https://gamefun66.com/#/bullet", wait_time=6)

        await browser.close()

    # 保存所有数据
    output = "d:/workspace/vxkaifa/delta-workshop/data/all_pages_data.json"
    os.makedirs(os.path.dirname(output), exist_ok=True)
    with open(output, "w", encoding="utf-8") as f:
        json.dump(all_pages_data, f, ensure_ascii=False, indent=2)
    print(f"\n\n{'='*70}")
    print(f"所有页面数据已保存: {output}")
    print(f"{'='*70}")

    return all_pages_data

if __name__ == "__main__":
    asyncio.run(scrape_all_pages())
