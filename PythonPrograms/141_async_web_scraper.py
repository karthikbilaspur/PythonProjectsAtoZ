import asyncio
import aiohttp
import time
from typing import List, Dict, Any, Optional


class AsyncWebScraper:
    def __init__(
        self,
        max_concurrent: int = 10,
        timeout: int = 15,
        headers: Optional[Dict[str, str]] = None,
        retry_attempts: int = 2
    ):
        self.max_concurrent = max_concurrent
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.headers = headers or {
            "User-Agent": "Mozilla/5.0 (compatible; AsyncScraper/1.0)"
        }
        self.retry_attempts = retry_attempts
        self.semaphore = asyncio.Semaphore(max_concurrent)

    async def fetch(self, session: aiohttp.ClientSession, url: str) -> Dict[str, Any]:
        """Fetch a single URL with retries and concurrency control"""

        result = {
            "url": url,
            "status": None,
            "html": None,
            "error": None,
            "elapsed": None
        }

        for attempt in range(self.retry_attempts + 1):
            async with self.semaphore:
                start = time.perf_counter()

                try:
                    async with session.get(url, ssl=False) as response:
                        result["status"] = response.status
                        result["elapsed"] = round(time.perf_counter() - start, 3)

                        if 200 <= response.status < 300:
                            result["html"] = await response.text(errors="replace")
                            return result
                        else:
                            result["error"] = f"HTTP {response.status}"

                except asyncio.TimeoutError:
                    result["error"] = "Timeout"

                except aiohttp.ClientError as e:
                    result["error"] = f"ClientError: {type(e).__name__}"

                except Exception as e:
                    result["error"] = f"Unexpected: {type(e).__name__}: {str(e)}"

                result["elapsed"] = round(time.perf_counter() - start, 3)

            # Retry logic (simple backoff)
            if attempt < self.retry_attempts:
                await asyncio.sleep(1 * (attempt + 1))

        return result

    async def scrape_all(self, urls: List[str]) -> List[Dict[str, Any]]:
        """Scrape all URLs concurrently"""

        connector = aiohttp.TCPConnector(limit=0)

        async with aiohttp.ClientSession(
            timeout=self.timeout,
            headers=self.headers,
            connector=connector
        ) as session:

            tasks = [self.fetch(session, url) for url in urls]
            return await asyncio.gather(*tasks)


# Example usage
if __name__ == "__main__":
    urls = [
        "https://example.com",
        "https://httpbin.org/get",
        "https://httpbin.org/status/404"
    ]

    scraper = AsyncWebScraper(max_concurrent=5)

    results = asyncio.run(scraper.scrape_all(urls))

    for r in results:
        print(r["url"], r["status"], r["error"], r["elapsed"])