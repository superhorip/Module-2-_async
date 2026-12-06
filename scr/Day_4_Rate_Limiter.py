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
        self._robot_files: dict[str, RobotFileParser | bool] = dict() # Stores True as value if no robots files

        

    

    # async def fetch_robots(self, base_url: str) -> dict:
    #     ''' — загрузка robots.txt'''
    #     if not isinstance(base_url, str):
    #         raise TypeError('Wrong type')
    #     domain = self.get_domain(url=base_url)
    #     if domain not in self._robot_files:        
    #         robot_link = domain.rstrip('/') + '/robots.txt'
    #         async with self._session.get(url=robot_link) as response:
    #             if response.status == 404:
    #                 self._robot_files[domain] = True
    #                 return self._robot_files[domain] #кен фетч кадлый 
    #             response.raise_for_status()
    #             robot_file = await response.text()
    #         parcer = RobotFileParser()
    #         parcer.parse(robot_file.splitlines())
    #         self._robot_files[domain] = parcer
    #         return  self._robot_files[domain]
    #     else:
    #         return self._robot_files[domain]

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
                        return self._robot_files[domain] #кен фетч кадлый 
                    response.raise_for_status()
                    robot_file = await response.text()
                parcer = RobotFileParser()
                parcer.parse(robot_file.splitlines())
                self._robot_files[domain] = parcer
                return  self._robot_files[domain]
            except aiohttp.ClientResponseError as e:
                self._logger.error("HTTP ошибка %s: %s", e.status, domain)
                return None
            
            except asyncio.TimeoutError:
                self._logger.error("Превышено время ожидания: %s", domain)
                return None            

            except aiohttp.ClientError as e:
                self._logger.error("Сетевая ошибка %s: %s", domain, e)
                return None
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
        if domain in self._robot_files and self._robot_files[domain] is True:
            return True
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
        pass

    async def acquire(self, domain: str = None):
        ''' — ожидание разрешения на запрос'''
        pass

