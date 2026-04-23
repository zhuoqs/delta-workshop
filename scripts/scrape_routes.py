"""
gamefun66.com - 用真实路由抓取各模块数据
"""
import asyncio
import json
import os
from playwright.async_api import async_playwright

os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "D:\\tools\\playwright-browsers"

async def scrape_routes():
    all_data = {}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 3000}
        )
        page = await context.new_page()

        # 已发现的真实路由
        routes = [
            ("manufacture", "特勤处制造"),
            ("exchange", "交易行"),
            ("bulletBag", "子弹自选包"),
            ("task", "部门任务"),
            ("battle", "卡战备"),
            ("weapon", "改枪方案"),
        ]

        for route, name in routes:
            print(f"\n\n{'='*70}")
            print(f"访问: {name} (/{route})")
            print(f"{'='*70}")

            try:
                await page.goto(f"https://gamefun66.com/{route}",
                              wait_until="networkidle", timeout=20000)
                await asyncio.sleep(6)

                text = await page.inner_text("body")
                all_data[name] = {
                    "route": f"/{route}",
                    "text": text
                }

                print(f"页面文本（前3000字符）:")
                print(text[:3000])

                # 截图
                screenshot_path = f"d:/workspace/vxkaifa/delta-workshop/screenshots/gamefun_{route}.png"
                await page.screenshot(path=screenshot_path, full_page=True)
                print(f"\n截图已保存: {screenshot_path}")

            except Exception as e:
                print(f"Error: {e}")
                all_data[name] = {"route": f"/{route}", "error": str(e)}

        await browser.close()

    # 保存所有数据
    output = "d:/workspace/vxkaifa/delta-workshop/data/routes_data.json"
    os.makedirs(os.path.dirname(output), exist_ok=True)
    with open(output, "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)
    print(f"\n\n{'='*70}")
    print(f"所有数据已保存: {output}")
    print(f"{'='*70}")

if __name__ == "__main__":
    asyncio.run(scrape_routes())
