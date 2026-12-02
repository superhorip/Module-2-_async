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
        self._logger = logging.getLogger(f'{__name__}.{self.__class__.__name__} ')
        

    def add_url(self, url: str, priority: int = 0):
         '''" — добавление URL с приоритетом"'''
         if not isinstance(url, str):
             raise TypeError('Invalid url type')
         if not isinstance(priority, int):
             raise TypeError('Invalid priority type')
         if url not in self._visited_urls:
            self._visited_urls.add(url)
            self._queue.put_nowait((priority, url))




    async def get_next(self) -> str | None:
        ''' — получение следующего URL'''

        a = (await self._queue.get())[1]
        self._logger.info('Queue size %s', self._queue.qsize())
        return a
        

    def mark_processed(self, url: str, result: dict): 
        ''' пометка URL как обработанного'''
        if not isinstance(url, str):
            raise TypeError('Invalid url type')
        if not isinstance(result, dict):
            raise TypeError('Invalid resutl type')
        self._processed_urls[url] = result
        self._logger.info('Number of processed urls %s', len(self._processed_urls))        

    def get_stats(self) -> dict:
        stats = dict()
        stats['visited_urls'] = len(self._visited_urls)
        stats['processed_urls'] = len(self._processed_urls)
        stats['failed_urls'] = len(self._failed_urls)
        stats['urls in queue'] = self._queue.qsize()
        return stats


    def mark_failed(self, url: str,  error: str):
        ''' — пометка URL как неудачного'''
        if not isinstance(url, str):
            raise TypeError('Invalid url type')
        if not isinstance(error, str):
            raise TypeError('Invalid resutl type')
        self._failed_urls[url] = error
        self._logger.info('Number of failed urls %s', len(self._failed_urls))



    def make_filtration(self):
        pass
