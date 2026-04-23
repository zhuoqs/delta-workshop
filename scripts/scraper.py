"""
gamefun66.com - 生产级抓取脚本
支持分页抓取交易行和特勤处制造的完整数据
"""
import asyncio
import json
import os
import time
from playwright.async_api import async_playwright

os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "D:\\tools\\playwright-browsers"

class GamefunScraper:
    def __init__(self):
        self.browser = None
        self.page = None
        self.data = {
            "manufacture": [],   # 特勤处制造
            "exchange": [],      # 交易行
            "bulletBag": [],      # 子弹自选包
            "homepage": {}       # 首页数据
        }

    async def init(self):
        """初始化浏览器"""
        p = await async_playwright().start()
        self.browser = await p.chromium.launch(headless=True)
        context = await self.browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 3000}
        )
        self.page = await context.new_page()

    async def close(self):
        """关闭浏览器"""
        if self.browser:
            await self.browser.close()

    async def scrape_page(self, url, route_name, page_num=1):
        """抓取单个页面"""
        print(f"\n  抓取 {route_name} 第 {page_num} 页...")
        try:
            await self.page.goto(url, wait_until="networkidle", timeout=20000)
            await asyncio.sleep(4)

            # 获取分页信息
            page_info = ""
            try:
                pagination = await self.page.query_selector(".ant-pagination")
                if pagination:
                    page_info = await pagination.inner_text()
            except:
                pass

            # 获取表格数据
            rows = []
            try:
                # 尝试找表格行
                table_rows = await self.page.query_selector_all("tbody tr")
                for row in table_rows:
                    cells = await row.query_selector_all("td")
                    row_data = []
                    for cell in cells:
                        text = (await cell.inner_text()).strip()
                        row_data.append(text)
                    if row_data:
                        rows.append(row_data)
            except:
                pass

            # 获取全部文字
            full_text = await self.page.inner_text("body")

            return {
                "page": page_num,
                "rows": rows,
                "pagination_info": page_info,
                "full_text": full_text,
                "success": True
            }
        except Exception as e:
            return {"page": page_num, "error": str(e), "success": False}

    async def scrape_manufacture(self):
        """抓取特勤处制造数据"""
        print("\n" + "="*60)
        print("抓取特勤处制造数据...")
        print("="*60)

        await self.page.goto("https://gamefun66.com/manufacture",
                           wait_until="networkidle", timeout=20000)
        await asyncio.sleep(5)

        # 获取首页数据
        text = await self.page.inner_text("body")
        self.data["homepage"]["manufacture_intro"] = text[:3000]

        # 翻页抓取（假设10页）
        for page in range(1, 11):
            if page > 1:
                try:
                    # 点击下一页
                    next_btn = await self.page.query_selector(".ant-pagination-next")
                    if next_btn:
                        await next_btn.click()
                        await asyncio.sleep(3)
                except:
                    break

            result = await self.scrape_page(
                self.page.url, "特勤处制造", page
            )
            if result["success"]:
                self.data["manufacture"].append(result)
                print(f"  第 {page} 页完成，获取 {len(result['rows'])} 行数据")

    async def scrape_exchange(self):
        """抓取交易行数据"""
        print("\n" + "="*60)
        print("抓取交易行数据...")
        print("="*60)

        # 抓取前5页
        for page in range(1, 6):
            url = f"https://gamefun66.com/exchange"
            result = await self.scrape_page(url, "交易行", page)
            if result["success"]:
                self.data["exchange"].append(result)
                print(f"  第 {page} 页完成，获取 {len(result['rows'])} 行数据")

            if page < 5:
                try:
                    next_btn = await self.page.query_selector(".ant-pagination-next:not(.ant-pagination-disabled)")
                    if next_btn:
                        await next_btn.click()
                        await asyncio.sleep(3)
                except:
                    break

    async def scrape_bulletBag(self):
        """抓取子弹自选包数据"""
        print("\n" + "="*60)
        print("抓取子弹自选包数据...")
        print("="*60)

        await self.page.goto("https://gamefun66.com/bulletBag",
                           wait_until="networkidle", timeout=20000)
        await asyncio.sleep(5)

        text = await self.page.inner_text("body")
        self.data["bulletBag"].append({"text": text, "success": True})
        print("  子弹自选包数据获取完成")

    async def save_data(self):
        """保存数据"""
        output_dir = "d:/workspace/vxkaifa/delta-workshop/data"
        os.makedirs(output_dir, exist_ok=True)

        output_file = os.path.join(output_dir, "gamefun_full_data.json")
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

        print(f"\n数据已保存: {output_file}")
        return output_file

    async def run(self):
        """运行完整抓取流程"""
        await self.init()

        try:
            # 抓取各模块
            await self.scrape_manufacture()
            await self.scrape_exchange()
            await self.scrape_bulletBag()

        finally:
            await self.close()

        # 保存数据
        output_file = await self.save_data()
        print("\n抓取完成！")

        return self.data

if __name__ == "__main__":
    scraper = GamefunScraper()
    data = asyncio.run(scraper.run())
    print(f"\n共抓取:")
    print(f"  特勤处制造: {len(data['manufacture'])} 页")
    print(f"  交易行: {len(data['exchange'])} 页")
    print(f"  子弹自选包: {len(data['bulletBag'])} 页")
