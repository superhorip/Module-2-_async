import asyncio
import aiohttp
import logging
import json
import time
from urllib.robotparser import RobotFileParser as RobotFileParser
from urllib.parse import urlparse
import random
from collections import Counter

class TransientError(Exception):
    def __init__(self, status: int | None = None):
        self.status = status
        super().__init__(status)
    


class PermanentError(Exception):
    def __init__(self, status: int | None = None):
            self.status = status
            super().__init__(status)


class NetworkError(Exception):
    def __init__(self, status: int | None = None):
            self.status = status
            super().__init__(status)        
     



class ParseError(Exception):
    def __init__(self, status: int | None = None):
        self.status = status
        super().__init__(status)



class RetryStrategy():
    def __init__(self,  connect: int, sock_read: int, total: int, max_retries: int = 3 , backoff_factor: float = 2.0 , retry_on: list =[TransientError, NetworkError]):
        if not isinstance(backoff_factor, float):
            raise TypeError('Wrong type')
        if backoff_factor <= 0:
            raise ValueError('Zero or below zero values are not allowed')
        if not isinstance(max_retries, int):
            raise TypeError('Wrong type')
        if max_retries <= 0:
            raise ValueError('Zero or below zero values are not allowed')
        if not isinstance(retry_on, list):
            raise TypeError('Wrong type')          
        self._back_off_factor = backoff_factor
        self._connect = connect
        self._sock_read = sock_read
        self._total = total
        self._max_retries = max_retries
        self._logger = logging.getLogger(f'{__name__}.{self.__class__.__name__} ')

        self._retry_on = retry_on
        self._back_off_retries_counter: dict[str, int] = dict()
        self._request_timout = aiohttp.ClientTimeout(connect=connect,  sock_read=sock_read, total=total )

        self._backoff_errors_log: dict[str, list[str]] = dict()
        self._permamnent_errors_urls: list = list()
        self._success_repeats_counter: int = 0
        self._retry_start_time: float = 0
        self._retry_delay_list: list = list()


        '''
        -⏰ TransientError — временные ошибки (таймауты, 503, 429)
        - ❌ PermanentError — постоянные ошибки (404, 403, 401)
        - 🌐 NetworkError — сетевые ошибки (connection refused, DNS)
        - 📄 ParseError — ошибки парсинга

        Реализовать разные стратегии:
        - 🔄 Повторять только TransientError и NetworkError
        - 🚫 Не повторять PermanentError
        - 🔢 Ограниченное количество повторов для каждого типа
        - ⚡️ Разные backoff для разных типов ошибок

        1. TransientError — временные ошибки

        Повторять запрос
        HTTP-статусы:
        - 408 — сервер не дождался запроса вовремя.
        - 429 — слишком много запросов.
        - 500 — внутренняя ошибка сервера.
        - 502 — промежуточный сервер получил некорректный ответ.
        - 503 — сервер временно недоступен.
        - 504 — промежуточный сервер не дождался ответа.
        Исключение Python:
        - asyncio.TimeoutError — превышено установленное время ожидания запроса.
        Правило: ограниченное количество повторов с exponential backoff. 

        NetworkError — сетевые ошибки
        Повторять запрос
        Исключения Python:
        - aiohttp.ClientConnectorError — не удалось установить соединение, например DNS или connection refused.
        - aiohttp.ServerDisconnectedError — сервер разорвал соединение.
        - aiohttp.ClientConnectionResetError — соединение сброшено.
        - aiohttp.ClientPayloadError — тело ответа передано не полностью либо повреждено при передаче.
        Первые три входят в семейство aiohttp.ClientConnectionError. Отдельно повторно проверять каждое необязательно. 
        Правило: ограниченное количество повторов с backoff.

        3. PermanentError — неповторяемые ошибки
        Не повторять запрос
        HTTP-статусы:
        Правило для о стальных HTTP-ошибок: любой статус от 400 до 599, которого нет в списке TransientError, тоже относим сюда и не повторяем.

        4. ParseError — ошибки парсинга
        Не повторять запрос
        Здесь нет фиксированного универсального HTTP-кода или исключения.
        Ошибка возникает в fetch_and_parse(), когда HTML уже загружен, но parse_html() не смог его корректно обработать.
        Если парсер явно сообщает о невозможности обработать HTML, относишь эту ситуацию к ParseError.
        Важно: не записывай все ValueError и TypeError в ошибки парсинга — они могут означать обычную ошибку в твоём Python-коде.
        '''
        pass



    async def execute_with_retry(self, coro, *args, **kwargs):
        '''
        '''

        fetch_url = coro # getting coroutine
        url = args[0]
        transient: bool = False # If false means network error
        
        
        for i in range(self._max_retries + 1):
            if url not in self._back_off_retries_counter:
                self._back_off_retries_counter[url] = 1
            try:
                self._logger.info('Making request for %s , attempt num: %s', url, i+1)
                request_timout = self.calculate_timout(num_of_retry=i)
                html = await fetch_url(url = url, timeout = request_timout)
                if i > 0 and html is not None:
                    self._success_repeats_counter += 1
                    self._logger.info('Sucksess for %s , attempt num: %s', url, i+1)
                return html
            except (TransientError, NetworkError, PermanentError) as e:
                if self._retry_start_time == 0:
                    self._retry_start_time = time.perf_counter()
                if self._retry_delay_list:
                    average_delay_time = (time.perf_counter() - self._retry_start_time) / len(self._retry_delay_list) 
                    self._logger.info('Average delay time is %s', average_delay_time)
                if url not in self._backoff_errors_log:
                    self._backoff_errors_log[url] = []
                if isinstance(e, PermanentError):
                    self._logger.info('Got %s error for %s', e.status, url)
                    self._permamnent_errors_urls.append(url)
                    raise
                if isinstance(e, TransientError):
                    if TransientError in self._retry_on:
                        self._backoff_errors_log[url].append(e.status)
                        transient = True
                        error = e
                        self._back_off_retries_counter[url] = i + 1
                        if i != self._max_retries:
                            back_off = self.calculate_back_off(transient=transient, error=error, url=url)
                            self._retry_delay_list.append(back_off)
                            self._logger.info('Got %s error for %s, making backoff for %s seconds', e.status, url, back_off)
                            await asyncio.sleep(back_off)
                        else:
                            self._logger.info('Maximum attempts for %s stopping making backoff', url)
                            raise 
                    else:
                        raise 
                if isinstance(e, NetworkError):
                    if NetworkError in self._retry_on:
                        self._backoff_errors_log[url].append(e.status)
                        transient = False
                        error = e
                        self._back_off_retries_counter[url] = i + 1
                        if i != self._max_retries:
                            back_off = self.calculate_back_off(transient=transient, error=error, url=url)
                            self._retry_delay_list.append(back_off)
                            self._logger.info('Got %s error for %s, making backoff for %s seconds', e.status, url, back_off)
                            await asyncio.sleep(back_off)
                        else:
                            self._logger.info('Maximum attempts for %s stopping making backoff', url)
                            raise
                    else:
                        raise 


            



    def calculate_back_off(self, transient: bool, error: Exception, url: str) -> float:
        if transient and error.status in (408, 500, 502, 503, 504):
            return (self._back_off_factor ** (self._back_off_retries_counter[url] - 1))
        if transient and error.status == 429:
            return (self._back_off_factor ** (self._back_off_retries_counter[url] - 1))*2
        if transient and error.status is None:
            return (self._back_off_factor ** (self._back_off_retries_counter[url] - 1))
        if not transient:
            return (self._back_off_factor ** (self._back_off_retries_counter[url] - 1))*0.5 

    def calculate_timout(self, num_of_retry: int) -> aiohttp.ClientTimeout:
        connect = self._connect * 2 ** num_of_retry
        sock_read = self._sock_read * 2 ** num_of_retry
        total = self._total * 2 ** num_of_retry
        request_timout = aiohttp.ClientTimeout(connect=connect,  sock_read=sock_read, total=total )
        return request_timout








    # async def back_off(self, url, error_status: int):
    #     '''1 проверить был ли уже back_off для этого урл
    #     2 если нет добавить в словарь прибавить задержку сделать await запустить self.fetch_url
    #     3 если был высчитать задержку по счетчику сделать await self.fetch_url
    #     4 если счетчик попытко закончился return None'''
    #     if error_status not in (429, 500, 502, 503, 504):
    #         return None
    #     if url not in self._back_off_retries_counter:
    #         self._back_off_retries_counter[url] = 1
    #         self._logger.info('Making back off number %s  for %s ', self._back_off_retries_counter[url], url)
    #         await asyncio.sleep(1)
    #         html = await self.fetch_url(url=url)
    #         return html
    #     if self._back_off_retries_counter[url] == self._back_off_max_retries:
    #         return None
    #     else:
    #         self._logger.info('Making back off number %s  for %s ', self._back_off_retries_counter[url] + 1, url)
    #         self._back_off_retries_counter[url] += 1
    #         await asyncio.sleep(2 ** (self._back_off_retries_counter[url] - 1))
    #         html = await self.fetch_url(url=url)
    #         return html