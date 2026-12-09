import asyncio
import aiohttp
import logging
import json
import time
from urllib.robotparser import RobotFileParser as RobotFileParser
from urllib.parse import urlparse
import random



class  RobotsParser():
    '''    - 💾 Кэширование правил для каждого домена'''
    def __init__(self, session: aiohttp.ClientSession):
        if not isinstance(session, aiohttp.ClientSession):
            raise TypeError('Wrong type')        
        self._session = session
        self._robot_files: dict[str, RobotFileParser | bool] = dict() # Stores True as value if no robots files, None if error while reading robots.txt
        self._logger = logging.getLogger(f'{__name__}.{self.__class__.__name__} ')

        




    async def fetch_robots(self, base_url: str) -> dict:
        ''' — загрузка robots.txt'''
        if not isinstance(base_url, str):
            raise TypeError('Wrong type')
        domain = self.get_domain(url=base_url)
        if domain not in self._robot_files:
            try:        
                robot_link = domain.rstrip('/') + '/robots.txt'
                async with self._session.get(url=robot_link) as response:
                    if response.status == 404:
                        self._robot_files[domain] = True
                        self._logger.info('No robots.txt avialble at %s', robot_link)
                        return self._robot_files[domain] 
                    response.raise_for_status()
                    robot_file = await response.text()
                parcer = RobotFileParser()
                parcer.parse(robot_file.splitlines())
                self._robot_files[domain] = parcer
                self._logger.info('Parced robots.txt  at %s', robot_link)
                return  self._robot_files[domain]
            except aiohttp.ClientResponseError as e:
                self._logger.error("HTTP error while reading robots.txt %s: %s", e.status, domain)
                self._robot_files[domain] = None
                return self._robot_files[domain]
            
            except asyncio.TimeoutError:
                self._logger.error("Waiting time exeecded while reading robots.txt: %s", domain)
                self._robot_files[domain] = None
                return self._robot_files[domain]            

            except aiohttp.ClientError as e:
                self._logger.error("Network error while reading robots.txt %s: %s", domain, e)
                self._robot_files[domain] = None
                return self._robot_files[domain]
        else:
            return self._robot_files[domain]

  
    
    def can_fetch(self, url: str, user_agent: str = "*") -> bool:
        '''— проверка разрешения'''
        if not isinstance(url, str):
            raise TypeError('Wrong type')
        if not isinstance(user_agent, str):
            raise TypeError('Wrong type')
        domain = self.get_domain(url=url)
        if domain not in self._robot_files:
            return False
        if self._robot_files[domain] is True:
            return True
        if self._robot_files[domain] is None:
            return False
        parser = self._robot_files[domain]
        return parser.can_fetch(useragent=user_agent, url=url)


    def get_crawl_delay(self, url: str, user_agent: str = "*") -> float | None:
        ''' — получение задержки из robots.txt'''
        if not isinstance(url, str):
            raise TypeError('Wrong type')
        if not isinstance(user_agent, str):
            raise TypeError('Wrong type')
        domain = self.get_domain(url=url)
        if domain not in self._robot_files:
            return None
        if self._robot_files[domain] is True:
            return None
        if self._robot_files[domain] is None:
            return None        
        delay = self._robot_files[domain].crawl_delay(user_agent)
        return delay




    def get_domain(self, url: str) -> str:
        if not isinstance(url, str):
            raise TypeError('Wrong type')

        parsed = urlparse(url)
        return f"{parsed.scheme}://{parsed.netloc}"
    
    async def close(self):
        '''sesion close method'''
        await self._session.close()    
    

class RateLimiter():
    ''' - 🔄 Отдельные лимиты для каждого домена
- 🌍 Глобальный лимит (если per_domain=False)
    '''
    def __init__(self, requests_per_second: float = 1.0, per_domain: bool = True, respect_robots: bool = True, min_delay: float = 1 | None):
        if not isinstance(requests_per_second, float):
            raise TypeError('Wrong type')        
        if not isinstance(per_domain, bool):
            raise TypeError('Wrong type')
        if not isinstance(min_delay, float):
            raise TypeError('Wrong type')        

        if requests_per_second <= 0:
            raise ValueError('Zero or below zero values are not allowed')
        if min_delay <= 0:
            raise ValueError('Zero or below zero values are not allowed')        
        

        self._global_request_per_second = requests_per_second
        self._per_domain = per_domain      
        self._global_timer = time.perf_counter()
        self._lock = asyncio.Lock()
        self._last_domen_request_time: dict[str, float] = dict()
        self._last_global_request_time = time.perf_counter()
        self._domain_locks: dict[str, asyncio.Lock] = dict() # stores domain: lock
        self._respect_robots = respect_robots
        self._min_delay = min_delay

    async def acquire(self, robot_parser: RobotsParser, domain: str = None, user_agent: str = "*"):
        ''' — ожидание разрешения на запрос'''
        if not isinstance(domain, str):
            raise TypeError('Wrong type')
        if not isinstance(robot_parser, RobotsParser):
            raise TypeError('Wrong type')                    
        if self._per_domain is False:
            await self.global_ticker()
        if self._per_domain is True:
            await self.domain_ticker(robot_parser=robot_parser, user_agent=user_agent, domain=domain)
        
        

    async def global_ticker(self) -> bool:
        async with self._lock:
            current_time = time.perf_counter()
            jitter = random.uniform(1, 3)
            result, time_to_wait = self.check_time_dif(start_time=self._last_global_request_time, end_time=current_time, domain_request_per_sec=None)
            if not result:
                await asyncio.sleep(time_to_wait + jitter)
                self._last_global_request_time = time.perf_counter()
                return True
            else:
                await asyncio.sleep(jitter)
                self._last_global_request_time = time.perf_counter()
                return True


    async def domain_ticker(self, domain, robot_parser: RobotsParser, user_agent: str = '*') -> bool:
        if not isinstance(user_agent, str):
            raise TypeError('Wrong type')
        if domain not in self._domain_locks:
            self._domain_locks[domain] = asyncio.Lock()
        
        if domain not in self._last_domen_request_time:
            self._last_domen_request_time[domain] = time.perf_counter()
        async with self._domain_locks[domain]:
            if self._respect_robots == True:
                must_time_to_wait_within_domain = robot_parser.get_crawl_delay(url=domain, user_agent=user_agent)
            else:
                must_time_to_wait_within_domain = None

            if must_time_to_wait_within_domain is None or must_time_to_wait_within_domain == 0:
                domain_request_per_sec = self._global_request_per_second
            else:
                domain_request_per_sec = 1/must_time_to_wait_within_domain

            last_request_time = self._last_domen_request_time[domain]
            current_time = time.perf_counter()
            result, time_to_wait = self.check_time_dif(start_time=last_request_time, end_time=current_time, domain_request_per_sec=domain_request_per_sec)
            jitter = random.uniform(1, 3)            
            if not result:
                await asyncio.sleep(time_to_wait + jitter)
                self._last_domen_request_time[domain] = time.perf_counter()
                return True
            else:
                await asyncio.sleep(jitter)
                self._last_domen_request_time[domain] = time.perf_counter()
                return True        


    def check_time_dif(self, start_time: float, end_time: float, domain_request_per_sec: float | None) -> tuple[bool, float]:
        '''counts time wait or not to wait 
        if domain_request_per_sec is None method counts  for global requests_per_second parameter
        if domain_request_per_sec is value it counts using domain limitations from RobotParser
        '''
        if not isinstance(start_time, float):
            raise TypeError('Wrong type')
        if not isinstance(end_time, float):
            raise TypeError('Wrong type')
        if not isinstance(domain_request_per_sec, float) and domain_request_per_sec is not None:
            raise TypeError('Wrong type')
        if domain_request_per_sec is None:
            if self._min_delay is not None:
                max_delay = max(self._min_delay, 1/self._global_request_per_second)
            else:
                max_delay = 1/self._global_request_per_second
        if domain_request_per_sec is not None:
            if self._min_delay is not None:
                max_delay = max(self._min_delay, 1/domain_request_per_sec)
            else:
                max_delay = 1/domain_request_per_sec

        time_to_wait = max_delay
        if time_to_wait <= (end_time - start_time):
            return True , (time_to_wait -(end_time - start_time))
        else:
            return False, (time_to_wait-(end_time - start_time))
      
          

    # def check_time_dif(self, start_time: float, end_time: float, domain_request_per_sec: float | None) -> tuple[bool, float]:
    #     '''counts time wait or not to wait 
    #     if domain_request_per_sec is None method counts  for global requests_per_second parameter
    #     if domain_request_per_sec is value it counts using domain limitations from RobotParser
    #     '''
    #     if not isinstance(start_time, float):
    #         raise TypeError('Wrong type')
    #     if not isinstance(end_time, float):
    #         raise TypeError('Wrong type')
    #     if not isinstance(domain_request_per_sec, float) and domain_request_per_sec is not None:
    #         raise TypeError('Wrong type')
    #     if domain_request_per_sec is None:
    #         time_to_wait = 1 / self._global_request_per_second
            
    #         if time_to_wait <= (end_time - start_time):
    #             return True , (time_to_wait -(end_time - start_time))
    #         else:
    #             return False, (time_to_wait-(end_time - start_time))
    #     if domain_request_per_sec is not None:
    #         time_to_wait = 1 / domain_request_per_sec
    #         if time_to_wait <= (end_time - start_time):
    #             return True , (time_to_wait -(end_time - start_time))
    #         else:
    #             return False, (time_to_wait-(end_time - start_time))            




            



