import asyncio
import aiohttp
import logging
import Day_2_html_parser as parser
import Day_3_queue
from urllib.parse import urlparse
import Day_3_Semaphore
import json
import time
import Day_4_Rate_Limiter
import Day_1


import asyncio
import logging
import time
import Day_1

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


async def test_crawler(per_domain: bool):
    crawler = Day_1.AsyncCrawler(
        max_concurrent=5,
        requests_per_second=2.0,
        per_domain=per_domain,
        respect_robots=True,
        user_agent="MyBot/1.0"
    )

    urls = [
        "https://httpbin.org/html",
        "https://httpbin.org/get",
        "https://www.python.org/",
        "https://httpbin.org/deny"
    ]

    try:
        # Проверка robots.txt
        await crawler._robot_parser.fetch_robots("https://httpbin.org")

        assert crawler._robot_parser.can_fetch(
            urls[0], user_agent="MyBot/1.0"
        )
        assert not crawler._robot_parser.can_fetch(
            urls[3], user_agent="MyBot/1.0"
        )

        # Проверка rate limiting для разных доменов
        start = time.perf_counter()
        results = await crawler.fetch_urls(urls)
        elapsed = time.perf_counter() - start

        print(f"\nPer domain: {per_domain}")
        print(f"Elapsed: {elapsed:.2f} sec")
        print(f"Successful: {len(results)}")
        print(f"Blocked: {crawler._num_of_blocked_urls_by_robots}")

        if crawler._delay_count:
            average = crawler._total_delay / crawler._delay_count
            print(f"Average delay: {average:.2f} sec")

        assert crawler._num_of_blocked_urls_by_robots == 1
        print("Robots test: OK")

        # Проверка exponential backoff
        # await crawler.fetch_url("https://httpbin.org/status/503")

        # Демонстрация полного обхода
        await crawler.crawl(
            start_urls=["https://httpbin.org/html"],
            max_pages=1,
            same_domain_only=True
        )

    finally:
        await crawler.close()


async def main():
    await test_crawler(per_domain=True)
    await test_crawler(per_domain=False)


asyncio.run(main())
