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
        

    def add_url(self, url: str, priority: int = 1):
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
        
        return await self._queue.get_nowait()
        

    def mark_processed(self, url: str) -> str | None: 
        ''' пометка URL как обработанного'''
        pass


    def mark_failed(self, url: str,  error: str):
        ''' — пометка URL как неудачного'''
        pass

    def get_stats(self) -> dict:
        ''' — статистика очереди'''
        pass

    def make_filtration(self):
        pass
