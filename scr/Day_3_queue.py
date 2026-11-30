import asyncio
import aiohttp
import logging
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from urllib.parse import urljoin

class CrawlerQueue():
    def __init__(self):

        self._visited_urls: set = set()
        self._failed_urls: dict = dict()
        self._processed_urls: dict = dict()
        self._queue = asyncio.PriorityQueue()
        

    def add_url(self, url: str, priority: int = 0):
         '''" — добавление URL с приоритетом"'''
         if not isinstance(url, str):
             raise TypeError('Invalid url type')
         if not isinstance(priority, int):
             raise TypeError('Invalid priority type')
         if url not in self._visited_urls:
            self._visited_urls.add(url)
            #Same domain filter
            #Include patterns
            #Exclude pattterns
            
            self._queue.put_nowait((priority, url))



    async def get_next(self) -> str | None:
        ''' — получение следующего URL'''

        a = (await self._queue.get())[1]
        print (a)
        return a
        

    def mark_processed(self, url: str, result: dict): 
        ''' пометка URL как обработанного'''
        if not isinstance(url, str):
            raise TypeError('Invalid url type')
        if not isinstance(result, dict):
            raise TypeError('Invalid resutl type')
        self._processed_urls[url] = result
        


    def mark_failed(self, url: str,  error: str):
        ''' — пометка URL как неудачного'''
        if not isinstance(url, str):
            raise TypeError('Invalid url type')
        if not isinstance(error, str):
            raise TypeError('Invalid resutl type')
        self._failed_urls[url] = error

    def get_stats(self) -> dict:
        ''' — статистика очереди'''
        pass

    def make_filtration(self):
        pass
