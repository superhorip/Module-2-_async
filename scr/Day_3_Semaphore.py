import asyncio
import aiohttp
import logging
from urllib.parse import urlparse


class SemaphoreManager():
    def __init__(self, max_concurrent: int = 20):
        if not isinstance(max_concurrent, int):
            raise ValueError('Wrong type for semaphore limitation')
        if max_concurrent <= 0:
            raise ValueError('Number of semaphores zero or even below zero')
        self._global_semaphore = asyncio.Semaphore(value=max_concurrent)
        self._domain_semaphore_limit = 3
        self._domain_semaphores: dict[str, asyncio.Semaphore] = dict()
        self._logger = logging.getLogger(f'{__name__}.{self.__class__.__name__} ')

    def get_global_semaphore(self) -> asyncio.Semaphore:
        return self._global_semaphore




    def get_semaphore(self, url: str) -> asyncio.Semaphore:
         if not isinstance(url, str):
             raise TypeError('Invalid url type')
         domain = self.get_domain(url=url)
         if domain in self._domain_semaphores:
             return self._domain_semaphores[domain]
         else:
             self._domain_semaphores[domain] = asyncio.Semaphore(self._domain_semaphore_limit)
             self._logger.info('Request for semaphore for %s', domain)
             return self._domain_semaphores[domain]
             
             

    def get_domain(self, url: str) -> str:
        if not isinstance(url, str):
            raise TypeError('Wrong type')
        result = urlparse(url=url).hostname
        if result is None:
            raise ValueError('Wrong domain signature')
        else:
            return  result

