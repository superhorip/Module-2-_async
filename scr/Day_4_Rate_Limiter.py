import asyncio
import aiohttp
import logging
import json
import time
from urllib.robotparser import RobotFileParser as RobotFileParser
from urllib.parse import urlparse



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
    def __init__(self, requests_per_second: float = 1.0, per_domain: bool = True):
        if not isinstance(requests_per_second, float):
            raise TypeError('Wrong type')        
        if not isinstance(per_domain, bool):
            raise TypeError('Wrong type')   
        

        self._default_request_per_second = requests_per_second
        self._per_domain = per_domain      
        self._global_timer = time.perf_counter()
        self._lock = asyncio.Lock()
        self._last_domen_request_time: dict[str, float]
        self._last_global_request_time = time.perf_counter()

    async def acquire(self, robot_parser: RobotsParser, domain: str = None, ):
        ''' — ожидание разрешения на запрос'''
        if not isinstance(domain, str):
            raise TypeError('Wrong type')
        if not isinstance(robot_parser, RobotsParser):
            raise TypeError('Wrong type')                    
        if self._per_domain == False:
            await self.global_ticker()
        
        

    async def global_ticker(self) -> bool:
        async with self._lock:
            current_time = time.perf_counter()
            result, time_to_sleep = self.check_time_dif(start_time=self._last_global_request_time, end_time=current_time)
            if not result:
                await asyncio.sleep(time_to_sleep)
                self._last_global_request_time = time.perf_counter()
                return True
            else:
                self._last_global_request_time = time.perf_counter()
                return True


    async def domain_ticker(self, domain, robot_parser: RobotsParser) -> bool:
        if domain not in self._last_domen_request_time:
            self._last_domen_request_time[domain] = time.perf_counter()
        last_request_time = self._last_domen_request_time[domain]
        current_time = time.perf_counter()
        result, time_to_sleep = self.check_time_dif(start_time=self._last_global_request_time, end_time=current_time)
        #Тут надо получть количество операций в секунду для этого сайты
        #КАжется функцию ниже нужно доработать чтоб она брала на вход количество операций в сек или сделать будликат но для доменов
        


    def check_time_dif(self, start_time: float, end_time: float) -> tuple[bool, float]:
        '''counts time dif > '''
        if not isinstance(start_time, float):
            raise TypeError('Wrong type')
        if not isinstance(end_time, float):
            raise TypeError('Wrong type')
        dif = 1 / self._default_request_per_second
        if dif <= (end_time - start_time):
            return True , (dif -(end_time - start_time))
        else:
            return False, (dif-(end_time - start_time))

            



