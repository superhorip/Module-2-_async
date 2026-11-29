import asyncio
import aiohttp
import logging
import Day_2_html_parser as parser
import Day_3_queue






class AsyncCrawler():
    def __init__(self, max_concurrent: int = 20):
        self._max_concurrent = max_concurrent
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._session = aiohttp.ClientSession(timeout = aiohttp.ClientTimeout(total=5, connect=5, sock_read=2))
        self._logger = logging.getLogger(f'{__name__}.{self.__class__.__name__} ')
        self._n_workers = 10
        self._parser = parser.HTMLParser()
        self._queue = Day_3_queue.CrawlerQueue()
        self._max_depth = 4
        self._url_depths: dict[str, int] = dict()
        self._pages_conuter = 0
        

        

    async def crawl(self, start_urls: list[str], max_pages: int = 100):
        '''— основной метод краулинга
        - 📋 Использование очереди для управления URL
        - ➕ Автоматическое добавление найденных ссылок в очередь
        - 📏 Ограничение глубины обхода (max_depth)
        - 🔍 Фильтрация уже посещённых URL'''
        if not isinstance(start_urls, list):
            raise TypeError('Wrong type')
        if not isinstance(max_pages, int):
            raise TypeError('Wrong type')
        self._url_depths = {url : 0  for url in start_urls}
        self._pages_conuter += len(start_urls)
        # self._pages_conuter  check < limit
        #tasks = [asyncio.create_task(self._)]
        pass

    async def _worker(self, queue: Day_3_queue.CrawlerQueue):
        ''' Start fetching and parsing
        Adds new urls to queue
        makes task done 
        '''
        while True:
            if not isinstance(queue, Day_3_queue.CrawlerQueue):
                raise TypeError('Wrong type')
            url = await self._queue.get_next()
            self._logger.info('Trying to fetch %s', url )        
            try:

                url_depth = self._url_depths[url]
                if url_depth <= self._max_depth:
                    result = await self.fetch_and_parse(url=url)
                    self._queue._processed_urls[url] = result
                if result is None:
                    self._queue.mark_failed(url=url, error='Fetch failed')
                    continue
                
                fetched_urls = result['links']
                self._queue.mark_processed(url=url)

                for url in fetched_urls:
                    self._url_depths[url] = url_depth + 1
                    self._queue.add_url(url=url, priority=2)
                self._pages_conuter += 1
            except ValueError as e:
                self._logger.error("Wrong link type")
            finally:
                self._queue._queue.task_done()

        
        





    async def fetch_url(self, url: str) -> str | None:
        if not isinstance(url, str):
            raise TypeError('Wrong type')
        try:
            async with self._semaphore:
                self._logger.info('Starting response to %s', url)
                async with self._session.get(url=url) as response:
                    self._logger.info('Making response to %s', url)
                    response.raise_for_status()
                    html = await response.text()
                    self._logger.info('Response recieved from %s', url)
                    return html
        except aiohttp.ClientResponseError as e:
            self._logger.error("HTTP ошибка %s: %s", e.status, url)
            return None
        
        except asyncio.TimeoutError:
            self._logger.error("Превышено время ожидания: %s", url)
            return None            

        except aiohttp.ClientError as e:
            self._logger.error("Сетевая ошибка %s: %s", url, e)
            return None



        

    async def fetch_urls(self, urls: list[str]) -> dict[str, str]:
        ''' async loading of urls '''
        if not isinstance(urls, list):
            raise TypeError('Wrong type')
        result_dict: dict[str, str] = dict()
        corutines_list = []
        for url in urls:
            corutines_list.append(self.fetch_url(url=url))
        results = await asyncio.gather(*corutines_list)
        result_dict = {url:result for url, result in zip(urls, results) if result is not None}
        return result_dict

    async def fetch_and_parse(self, url: str) -> dict | None:
        if not isinstance(url, str):
            raise TypeError('Wrong type')
        html = await self.fetch_url(url=url)
        if html is None:
            return None
        parser_obj = parser.HTMLParser(logger=self._logger)
        parsed_results = await parser_obj.parse_html(html=html, url=url)
        return parsed_results




            






    async def close(self):
        '''sesion close method'''
        await self._session.close()










