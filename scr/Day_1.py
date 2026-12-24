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
import Day_5_retry
import Day_6_DataStorage
from datetime import datetime







class AsyncCrawler():
    def __init__(self, max_concurrent: int = 20, max_depth: int =3,  exclude_patterns: list = [], include_patterns: list =[], user_agent: str = '*', 
                 requests_per_second=5.0, per_domain=True, respect_robots: bool = True, min_delay: float = 1.0, jitter_max: float = 3.0,
                 backoff_factor: float = 3.0, max_retries: int = 3, retry_on=[Day_5_retry.TransientError, Day_5_retry.NetworkError],
                 connect: int = 5, sock_read: int = 2, total: int = 5, storage: Day_6_DataStorage = Day_6_DataStorage.JSONStorage
                 ):
        if not isinstance(max_concurrent, int):
            raise TypeError('Wrong type')
        if not isinstance(max_depth, int):
            raise TypeError('Wrong type')                  
        if not isinstance(exclude_patterns, list):
            raise TypeError('Wrong type')         
        if not isinstance(include_patterns, list):
            raise TypeError('Wrong type')                 
        if not isinstance(user_agent, str):
            raise TypeError('Wrong type')        
        if not isinstance(requests_per_second, float):
            raise TypeError('Wrong type')        
        if not isinstance(per_domain, bool):
            raise TypeError('Wrong type')
        if not isinstance(respect_robots, bool):
            raise TypeError('Wrong type')
        if not isinstance(min_delay, float):
            raise TypeError('Wrong type')        
        if not isinstance(jitter_max, float):
            raise TypeError('Wrong type') 
        
        if min_delay <= 0:
            raise ValueError('Zero or below zero values are not allowed')         
        if jitter_max <= 0:
            raise ValueError('Zero or below zero values are not allowed')  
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
        if not isinstance(connect, int):
            raise TypeError('Wrong type')                                        
        if not isinstance(total, int):
            raise TypeError('Wrong type')        
        if not isinstance(sock_read, int):
            raise TypeError('Wrong type')
        if connect <= 0:
            raise ValueError('Zero or below zero values are not allowed')
        if total <= 0:
            raise ValueError('Zero or below zero values are not allowed')
        if sock_read <= 0:
            raise ValueError('Zero or below zero values are not allowed')                                
        
        self._max_concurrent = max_concurrent
        self._respect_robots = respect_robots
        self._same_domain_only = False
        self._exclude_patterns = exclude_patterns
        self._include_patterns = include_patterns
        self._semaphore = Day_3_Semaphore.SemaphoreManager(max_concurrent=max_concurrent)
        self._global_semaphore = self._semaphore.get_global_semaphore()
        self._user_agent = user_agent        
        self._logger = logging.getLogger(f'{__name__}.{self.__class__.__name__} ')
        self._n_workers = 10
        self._parser = parser.HTMLParser(logger=self._logger)
        self._queue = Day_3_queue.CrawlerQueue()
        self._max_depth = max_depth
        self._url_depths: dict[str, int] = dict()
        self._pages_conuter = 0 # Finished pages counter
        self._begin_pages_counter = 0 # Counter for starting a page
        self._lock = asyncio.Lock()
        self._max_pages = 0
        self._number_of_https_requests = 0
        self._timer_start = 0
        self._num_of_blocked_urls_by_robots = 0
        self._requests_counter = 0
        self._requests_counter_timer = time.perf_counter()
        self._last_request_times: dict[str, float] = dict()
        self._total_delay: float = 0
        self._delay_count: int = 0
        self._per_domain = per_domain
        self._back_off_factor = backoff_factor
        self._max_retries = max_retries
        self._retry_on = retry_on
        self._connect = connect
        self._sock_read = sock_read
        self._total = total
        self._retry_strategy = Day_5_retry.RetryStrategy(connect=self._connect, total=self._total, sock_read=self._sock_read,
                                                          max_retries=self._max_retries, backoff_factor=self._back_off_factor, retry_on=self._retry_on)
        self._session = aiohttp.ClientSession(timeout = aiohttp.ClientTimeout(total=self._total, connect=self._connect, sock_read=self._sock_read), headers={"User-Agent": self._user_agent} )
        self._rate_limiter = Day_4_Rate_Limiter.RateLimiter(requests_per_second=requests_per_second, per_domain=per_domain, respect_robots=self._respect_robots, min_delay = min_delay, jitter_max = jitter_max)
        self._robot_parser = Day_4_Rate_Limiter.RobotsParser(session=self._session)
        self._storage = storage
        self._max_save_retries = 3





    async def crawl(self, start_urls: list[str], max_pages: int = 300, same_domain_only: bool = False) -> dict:
        '''— основной метод краулинга
        - 📋 Использование очереди для управления URL
        - ➕ Автоматическое добавление найденных ссылок в очередь
        - 📏 Ограничение глубины обхода (max_depth)
        - 🔍 Фильтрация уже посещённых URL'''
        if not isinstance(start_urls, list):
            raise TypeError('Wrong type')
        if not isinstance(max_pages, int):
            raise TypeError('Wrong type')
        if not isinstance(same_domain_only, bool):
            raise TypeError('Wrong type')    
        self._same_domain_only = same_domain_only        
        self._max_pages = max_pages
        self._timer_start = time.perf_counter()
        self._url_depths = {url : 0  for url in start_urls}
        for start_url in start_urls:
            self._queue.add_url(url=start_url, priority=0)

        

        tasks = [
            asyncio.create_task(self._worker(self._queue, max_pages=max_pages))
            for _ in range(self._n_workers)
        ]
        await self._queue._queue.join() #Waiting fo queue finish it happens when task done is set for each task (worker)
        for task in tasks:
            task.cancel()    #Request for workers to finish (not immidiate)
        await asyncio.gather(*tasks, return_exceptions=True)
        self._logger.info("I'm done with this shit boss")
        with open('parsing_result.json', 'w', encoding='utf-8') as file:
            json.dump(self._queue._processed_urls, file, indent=4, default=str)
        return self._queue._processed_urls
        

    async def _worker(self, queue: Day_3_queue.CrawlerQueue, max_pages: int):
        ''' Start fetching and parsing
        Adds new urls to queue
        makes task done 
        '''
        if not isinstance(queue, Day_3_queue.CrawlerQueue):
            raise TypeError('Wrong type')

        while True:

            url = await self._queue.get_next()
            self._logger.info('Trying to fetch %s', url )        
            try:

                url_depth = self._url_depths[url]                
                if url_depth > self._max_depth:
                    continue
                async with self._lock:
                    if self._begin_pages_counter >= max_pages:
                        self._logger.info('Max pages reached')
                        continue
                    self._begin_pages_counter += 1


                result = await self.fetch_and_parse(url=url)
                self._logger.info("Fetch and parse result for %s: %s", url, type(result).__name__)
                
                if result is None:
                    self._queue.mark_failed(url=url, error='Fetch failed')
                    continue


              
                await self.save_with_retry(result=result)
                self._logger.info('Got parsed html from  %s', url )                
                #self._queue._processed_urls[url] = result return here if mark_processed_url() signature will be banned
                fetched_urls = result['links']
                self._queue.mark_processed(url=url, result=result)
                filtered_urls = []
                for fetched_url in fetched_urls:
                    if self.filter_url(parent_url=url, child_url=fetched_url):
                        filtered_urls.append(fetched_url)
                

                for found_url in filtered_urls:
                    if found_url not in self._url_depths:
                        self._url_depths[found_url] = url_depth + 1
                        self._queue.add_url(url=found_url, priority=1)
                self._pages_conuter += 1
            except Exception as e:
                self._logger.exception("Worker failed for URL %s", url)
                error_text= 'Fetch failed' + str(e)
                self._queue.mark_failed(url=url, error=error_text)
                # пометить как неудачный
            finally:
                self._queue._queue.task_done()



    async def fetch_url(self, url: str, timeout: aiohttp.ClientTimeout | None = None) -> dict | None:
        if not isinstance(url, str):
            raise TypeError('Wrong type')
        domain = self._robot_parser.get_domain(url=url)
        try:
            local_semaphore = self._semaphore.get_semaphore(url=url)
            async with local_semaphore:
                async with self._global_semaphore:
                    if self._respect_robots:
                        await self._robot_parser.fetch_robots(base_url=url)
                        can_fetch = self._robot_parser.can_fetch(url=url, user_agent=self._user_agent)
                        if not can_fetch:
                            self._num_of_blocked_urls_by_robots += 1
                            logging.info('URL is blocked by robor %s  :' , url )
                            logging.info('Total number of blocked URLs by robots is %s :' , self._num_of_blocked_urls_by_robots )
                            return None

                    await self._rate_limiter.acquire(domain=domain,robot_parser=self._robot_parser, user_agent=self._user_agent)
                    self.calculate_delay(domain=domain)
                    self._number_of_https_requests = self._number_of_https_requests + 1
                    
                    try:
                        self._logger.info('Making HTTPS request %s', url)
                        self._logger.info('Number of active requests are: %s', self._number_of_https_requests)
                        self.requests_rate_counter()
                        async with self._session.get(url=url, timeout=timeout) as response:
                            self._logger.info('Making response to %s', url)
                            response.raise_for_status()
                            html = await response.text()
                            self._logger.info('Response recieved from %s', url)
                            return_dict = dict()
                            return_dict['html'] = html
                            return_dict['status_code'] = response.status
                            return_dict['content_type'] = response.content_type
                            return_dict['crawled_at'] = datetime.now().isoformat()
                            return return_dict
                    finally:
                            self._number_of_https_requests = self._number_of_https_requests - 1
                            self._logger.info('Number of active requests are: %s', self._number_of_https_requests)
                            local_time_finish = time.perf_counter()
                            time_from_begining = local_time_finish - self._timer_start
                            speed = len(self._queue._processed_urls) / time_from_begining
                            self._logger.info('Current average speed in pages per second from start is: %s', speed)


                        
 


        except aiohttp.ClientResponseError as e:
            self._logger.error("HTTP ошибка %s: %s", e.status, url)
            if e.status in (408, 429, 500, 502, 503, 504):
                raise Day_5_retry.TransientError(status=e.status) from e
            else:
                raise Day_5_retry.PermanentError(status=e.status) from e


        
        except asyncio.TimeoutError as e:
            self._logger.error("Превышено время ожидания: %s", url)
            raise Day_5_retry.TransientError() from e
       

        except aiohttp.ClientError as e:
            self._logger.error("Сетевая ошибка %s: %s", url, e)
            raise Day_5_retry.NetworkError() from e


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
        try:

            data_dict = await self._retry_strategy.execute_with_retry(self.fetch_url, url)
        except (Day_5_retry.TransientError, Day_5_retry.NetworkError, Day_5_retry.PermanentError) as e:
            raise

        if data_dict is None:
            return None
        try:
            parser_obj = parser.HTMLParser(logger=self._logger)
            parsed_results = await parser_obj.parse_html(html=data_dict['html'], url=url)
        except Exception as e:
            raise Day_5_retry.ParseError() from e            

        data_dict.pop("html", None)
        return parsed_results | data_dict


    def get_domain(self, url: str) -> str:
        if not isinstance(url, str):
            raise TypeError('Wrong type')
        return urlparse(url=url).hostname


    def check_same_domain(self, url_1: str, url_2: str) -> bool:
        if not isinstance(url_1, str):
            raise TypeError('Wrong type')
        if not isinstance(url_2, str):
            raise TypeError('Wrong type')                
        if self.get_domain(url=url_1) == self.get_domain(url=url_2):
            return True
        else:
            return False

    def check_include_pattern_in_url(self, url: str) ->bool:
        if not isinstance(url, str):
            raise TypeError('Wrong type')
        if len(self._include_patterns) == 0:
            return True
        for pattern in self._include_patterns:
            if pattern in url:
                return True
        return False   
    
    def check_exclude_pattern_in_url(self, url: str) ->bool:
        if not isinstance(url, str):
            raise TypeError('Wrong type')    
        if len(self._exclude_patterns) != 0:
            for pattern in self._exclude_patterns:
                if pattern in url:
                    return True
        return False      



    async def close(self):
        '''sesion close method'''
        await self._session.close()


    def filter_url(self, parent_url: str, child_url: str) ->bool:
        if not isinstance(parent_url, str):
            raise TypeError('Wrong type')
        if not isinstance(child_url, str):
            raise TypeError('Wrong type')
        if self._same_domain_only:
            if not self.check_same_domain(url_1=parent_url, url_2=child_url):
                return False
        if self.check_exclude_pattern_in_url(url=child_url):
            return False
        if self.check_include_pattern_in_url(url=child_url):
            return True
        return False
            


    def requests_rate_counter(self):
        time_dif = time.perf_counter() - self._requests_counter_timer
        self._requests_counter += 1
        if time_dif < 2:
            
            return
        else:
            num_of_requests_per_sec = self._requests_counter / time_dif
            self._logger.info('Num of requests per sec: %s', num_of_requests_per_sec )
            self._requests_counter = 0
            self._requests_counter_timer = time.perf_counter()
            return 

    def calculate_delay(self, domain: str):
        ''' calculates average delay between http request'''
        if self._per_domain == False:
            domain = 'Global'
        else:
            domain = domain

        if domain not in self._last_request_times:
               self._last_request_times[domain] = time.perf_counter()
               return
        last_request_time = self._last_request_times[domain]
        time_now = time.perf_counter()
        time_between_delays = time_now - last_request_time
        self._total_delay += time_between_delays
        self._delay_count += 1
        average_delay = self._total_delay / self._delay_count
        self._logger.info('Average delay between requests for domain %s  is:  %s', domain, average_delay)
        self._last_request_times[domain] = time.perf_counter()

        
    async def save_with_retry(self, result) -> None:
        for i in range(self._max_save_retries):
            try:
                await self._storage.save(result)
                break
            except (PermissionError, FileNotFoundError, OSError) as e:
                self._logger.info('Data saving error %s, trying more', e)
        

            

    











 