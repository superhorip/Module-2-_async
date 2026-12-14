import asyncio
import aiohttp
import logging
import json
import time
from urllib.robotparser import RobotFileParser as RobotFileParser
from urllib.parse import urlparse
import random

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



class RertySAtrategy():
    def __init__(self,  max_retries: int = 3, backoff_factor: float = 2.0, retry_on: list =['TransientError', 'NetworkError']):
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
        Правило для остальных HTTP-ошибок: любой статус от 400 до 599, которого нет в списке TransientError, тоже относим сюда и не повторяем.

        4. ParseError — ошибки парсинга
        Не повторять запрос
        Здесь нет фиксированного универсального HTTP-кода или исключения.
        Ошибка возникает в fetch_and_parse(), когда HTML уже загружен, но parse_html() не смог его корректно обработать.
        Если парсер явно сообщает о невозможности обработать HTML, относишь эту ситуацию к ParseError.
        Важно: не записывай все ValueError и TypeError в ошибки парсинга — они могут означать обычную ошибку в твоём Python-коде.
        '''
        pass

    async def execute_with_retry(self, coro, *args, **kwargs):
         pass
         