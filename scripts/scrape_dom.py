"""
gamefun66.com - 抓取页面渲染后的完整内容
"""
import asyncio
import json
import os
from playwright.async_api import async_playwright

os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "D:\\tools\\playwright-browsers"

async def scrape():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 3000}
        )
        page = await context.new_page()

        # 拦截 fetch/XHR，在 JS 层捕获解码后的数据
        decoded_data = {}

        async def handle_route(route):
            # 放行请求
            await route.continue_()

        await page.route("**/df.sanyueqi.cn/api/**", handle_route)

        print("Loading gamefun66.com...")
        await page.goto("https://gamefun66.com/", wait_until="networkidle", timeout=30000)
        await asyncio.sleep(5)

        # 注入 JS 代码，在 fetch 层面拦截解码后的数据
        await page.evaluate("""
            (function() {
                window._interceptedData = {};

                // Hook fetch
                const originalFetch = window.fetch;
                window.fetch = async function(url, options) {
                    const response = await originalFetch(url, options);
                    if (typeof url === 'string' && url.includes('df.sanyueqi.cn')) {
                        try {
                            const clone = response.clone();
                            const data = await clone.json();
                            window._interceptedData[url] = {
                                type: 'json',
                                data: data,
                                status: response.status
                            };
                            console.log('[SCRAPER] Intercepted:', url, '->', JSON.stringify(data).substring(0, 200));
                        } catch(e) {
                            console.log('[SCRAPER] Non-JSON response:', url, e.message);
                        }
                    }
                    return response;
                };

                // Hook XMLHttpRequest
                const originalOpen = XMLHttpRequest.prototype.open;
                XMLHttpRequest.prototype.open = function(method, url, ...rest) {
                    if (url && url.includes('df.sanyueqi.cn')) {
                        this._url = url;
                    }
                    return originalOpen.call(this, method, url, ...rest);
                };

                const originalSend = XMLHttpRequest.prototype.send;
                XMLHttpRequest.prototype.send = function(body) {
                    const result = originalSend.call(this, body);
                    if (this._url && this._url.includes('df.sanyueqi.cn')) {
                        this.addEventListener('load', function() {
                            try {
                                const data = JSON.parse(this.responseText);
                                window._interceptedData[this._url] = {
                                    type: 'xhr',
                                    data: data,
                                    status: this.status
                                };
                                console.log('[SCRAPER] XHR Intercepted:', this._url);
                            } catch(e) {}
                        });
                    }
                    return result;
                };
            })();
        """)

        # 等待让 JS hook 生效后再刷新
        await page.reload(wait_until="networkidle")
        await asyncio.sleep(8)

        # 获取所有被拦截的 API 数据
        intercepted = await page.evaluate("window._interceptedData")
        print(f"\n\n{'='*70}")
        print(f"拦截到 {len(intercepted)} 个 API 响应（已解码）")
        print(f"{'='*70}")

        for url, info in intercepted.items():
            endpoint = url.split('/api/')[-1][:80]
            print(f"\n--- {endpoint}")
            data = info.get('data', {})
            if isinstance(data, dict):
                print(f"  Keys: {list(data.keys())}")
                data_str = json.dumps(data, ensure_ascii=False, indent=2)
                print(data_str[:1500])
            else:
                print(f"  {str(data)[:200]}")

        # 保存被拦截的数据
        output = "d:/workspace/vxkaifa/delta-workshop/data/decoded_api.json"
        os.makedirs(os.path.dirname(output), exist_ok=True)
        with open(output, "w", encoding="utf-8") as f:
            json.dump(intercepted, f, ensure_ascii=False, indent=2)
        print(f"\n\n数据已保存: {output}")

        # 获取完整页面文本内容
        print(f"\n\n{'='*70}")
        print("完整页面文本内容：")
        print(f"{'='*70}")
        text = await page.inner_text("body")
        print(text[:5000])

        # 截图
        await page.screenshot(path="d:/workspace/vxkaifa/delta-workshop/screenshots/gamefun_page.png",
                             full_page=True, timeout=10000)
        print(f"\n截图已保存")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(scrape())
