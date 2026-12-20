
import asyncio
import logging
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)


import asyncio
import json
import logging
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import Day_1
import Day_5_retry
import Day_6_DataStorage


urls = [
    "https://www.python.org/",
    "https://example.com/",
    "https://httpbin.org/html",
    "https://httpbin.org/status/404",
    "https://httpbin.org/status/503",
    "https://httpbin.org/status/429",
    "https://httpbin.org/delay/10",
    "https://nonexistent-crawler-test.invalid/",
]



async def main():
    storage = Day_6_DataStorage.JSONStorage()
    crawler = Day_1.AsyncCrawler(
        max_concurrent=5,
        max_depth=0,
        max_retries=2,
        backoff_factor=2.0,
        requests_per_second=2.0,
        per_domain=True,
        respect_robots=True,
        user_agent="MyBot/1.0",
        min_delay=0.5,
        jitter_max=0.5,
        connect=2,
        sock_read=2,
        total=3,
        storage=storage
    )
    await crawler.crawl(urls)
    await crawler.close()

asyncio.run(main())



