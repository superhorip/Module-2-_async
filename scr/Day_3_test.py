import asyncio
import aiohttp
import logging
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from urllib.parse import urljoin
import json
from unittest.mock import mock_open, patch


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
    result = await my_crawler.crawl(start_urls=urls_list, max_pages=300, same_domain_only=False)
    print (f'Parsed urls number: {len(result)}')

    await my_crawler.close()

start = time.perf_counter()
asyncio.run(main())
end = time.perf_counter()

duration = end - start
print (f'Длительность {duration:.3f} сек') 


# from Day_3_queue import CrawlerQueue


# # 1. Проверка приоритетов очереди
# async def test_priorities():
#     queue = CrawlerQueue()

#     queue.add_url("https://example.com/low", priority=5)
#     queue.add_url("https://example.com/high", priority=0)
#     queue.add_url("https://example.com/mid", priority=2)

#     actual = []

#     for _ in range(3):
#         actual.append(await queue.get_next())
#         queue._queue.task_done()

#     assert actual == [
#         "https://example.com/high",
#         "https://example.com/mid",
#         "https://example.com/low",
#     ], f"Приоритеты нарушены: {actual}"

#     print("✓ Приоритеты работают")


# # 2. Проверка ограничения глубины
# async def test_depth():
#     base = "https://example.com"

#     pages = {
#         base: [f"{base}/a", f"{base}/b"],
#         f"{base}/a": [f"{base}/deep"],
#         f"{base}/b": [],
#         f"{base}/deep": [],
#     }

#     fetched = []

#     async def fake_fetch_and_parse(url: str):
#         fetched.append(url)
#         return {"url": url, "links": pages[url]}

#     crawler = Day_1.AsyncCrawler(
#         max_depth=1,
#         include_patterns=[],
#         exclude_patterns=[],
#     )

#     crawler.fetch_and_parse = fake_fetch_and_parse

#     try:
#         # Не даём тесту перезаписать parsing_result.json
#         with patch("builtins.open", mock_open()):
#             results = await asyncio.wait_for(
#                 crawler.crawl(
#                     start_urls=[base],
#                     max_pages=10,
#                     same_domain_only=True,
#                 ),
#                 timeout=3,
#             )

#         assert set(results) == {
#             base,
#             f"{base}/a",
#             f"{base}/b",
#         }, f"Нарушено ограничение глубины: {set(results)}"

#         assert f"{base}/deep" not in fetched, (
#             "Страница глубины 2 не должна загружаться"
#         )

#     finally:
#         await crawler.close()

#     print("✓ Ограничение глубины работает")


# # 3. Проверка фильтрации URL
# async def test_filters():
#     crawler = Day_1.AsyncCrawler(
#         include_patterns=["/articles/"],
#         exclude_patterns=["/login"],
#     )

#     crawler._same_domain_only = True
#     base = "https://example.com"

#     try:
#         # Разрешённая ссылка
#         assert crawler.filter_url(
#             base, f"{base}/articles/post"
#         )

#         # Запрещённый паттерн
#         assert not crawler.filter_url(
#             base, f"{base}/articles/login"
#         )

#         # Нет разрешённого паттерна
#         assert not crawler.filter_url(
#             base, f"{base}/about"
#         )

#         # Другой домен
#         assert not crawler.filter_url(
#             base, "https://other.com/articles/post"
#         )

#     finally:
#         await crawler.close()

#     print("✓ Фильтрация URL работает")


# # 4. Проверка отсутствия дубликатов
# async def test_duplicates():
#     queue = CrawlerQueue()
#     url = "https://example.com/a"

#     queue.add_url(url, priority=1)
#     queue.add_url(url, priority=0)
#     queue.add_url(url, priority=3)

#     assert len(queue._visited_urls) == 1
#     assert queue.get_stats()["visited_urls"] == 1
#     assert queue.get_stats()["urls in queue"] == 1

#     print("✓ Дубликаты не добавляются")


# async def main():
#     await test_priorities()
#     await test_depth()
#     await test_filters()
#     await test_duplicates()

#     print("\nВсе 4 проверки пройдены")


# if __name__ == "__main__":
#     asyncio.run(main())