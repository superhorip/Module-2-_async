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

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)


urls_list = [
    #"https://www.google.com",
    "https://www.python.org",
    "https://tpu.ru/"
]


# async def main():
#     session = aiohttp.ClientSession(timeout = aiohttp.ClientTimeout(total=5, connect=5, sock_read=2))

#     robot_parser = Day_4_Rate_Limiter.RobotsParser(session=session)
#     my_dict = await robot_parser.fetch_robots(urls_list[0])
#     print (my_dict)
#     print ("--------------------")
#     reply = robot_parser.can_fetch(url='https://www.google.com/maps/maps/api/js', user_agent='AdsBot-Google' ) 
#     print (reply)
#     reply = robot_parser.can_fetch(url='https://www.google.com/maps/api/place/js/', user_agent='AdsBot-Google' )
#     print (reply)                                   
#     await robot_parser.close()
    


# asyncio.run(main=main())


async def main2():
    crawler = Day_1.AsyncCrawler(max_concurrent=20, max_depth=6)
    await crawler.crawl(start_urls=urls_list, max_pages=200, same_domain_only=False)

    await crawler.close()

    


asyncio.run(main=main2())