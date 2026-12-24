from abc import ABC, abstractmethod
import aiofiles as file
import json
import asyncio
import logging


class DataStorage(ABC):
    def __init__(self):
        self._logger = logging.getLogger(f'{__name__}.{self.__class__.__name__} ')        
        

    @abstractmethod
    async def save(self, data: dict) -> None:
        '''saves data'''
        pass

    @abstractmethod
    async def close(self) -> None:
        ''' close connection'''
        pass


class JSONStorage(DataStorage):
    def __init__(self, file_name: str = "json_parse_result.jsonl"):
        if not isinstance(file_name, str):
            raise ValueError('Wrong format')
        self._filename = file_name
        self._lock = asyncio.Lock()
        super().__init__()
    ''' - Буферизация для файлов
    - Использование aiofiles для асинхронной записи
    - Поддержка форматированного вывода
    - Асинхронная запись без блокировки основного потока
    '''
    async def save(self, data):
        async with self._lock:
            json_string = json.dumps(data, ensure_ascii=False)
            self._logger.info('Writing to jsonl')
            async with file.open(self._filename, mode="a", encoding="utf-8") as f:
                await f.write(json_string + '\n')
                

        
    async def close(self) -> None:
        ''' close connection'''
        pass    


        
 
    pass


    



