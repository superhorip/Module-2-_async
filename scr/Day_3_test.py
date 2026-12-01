import asyncio
import aiohttp
import logging
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from urllib.parse import urljoin


import Day_1
import Day_2_html_parser
import Day_3_queue
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
#logging.basicConfig(
#    level=logging.INFO,
#    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
#    filename="crawler.log",
#    filemode="w",
#    encoding="utf-8"
#)


urls_list = [
    "https://www.google.com",
    "https://www.python.org",
    "https://www.wikipedia.org",
    "https://www.github.com",
    "https://www.stackoverflow.com",
    "https://www.microsoft.com",
    "https://www.example.com",
    "https://this-site-does-not-exist-928374.com",  # Нерабочий URL
    "https://www.apple.com",
    "https://www.mozilla.org",
    "https://www.reddit.com",
    "https://invalid-domain-739281.com",  # Нерабочий URL
    "https://www.cloudflare.com",
    "https://www.bbc.com",
    "https://www.nasa.gov",
    "https://httpbin.org/delay/9"
]




async def main():
    my_crawler = Day_1.AsyncCrawler(max_concurrent=20)
    result = await my_crawler.crawl(start_urls=urls_list, max_pages=100)
    print (f'Parsed urls number: {len(result)}')
    await my_crawler.close()

start = time.perf_counter()
asyncio.run(main())
end = time.perf_counter()

duration = end - start
print (f'Длительность {duration:.3f} сек') 