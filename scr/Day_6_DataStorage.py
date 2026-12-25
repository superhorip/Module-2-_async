from abc import ABC, abstractmethod
import aiofiles as file
import json
import asyncio
import logging
import io
import csv
from pathlib import Path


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

class CSVStorage(DataStorage):
    '''
    - Автоматическое определение заголовков
    - Асинхронная запись строк
    - Поддержка различных кодировок
    - Обработка специальных символов
'''
    def __init__(self, file_name: str = "csv_parse_result.csv", encoding: str = "utf-8"):
        if not isinstance(file_name, str):
            raise ValueError('Wrong format')
        if not isinstance(encoding, str):
            raise ValueError('Wrong format')        
        self._filename = file_name
        self._lock = asyncio.Lock()
        self._csv_headers = list()
        csv_dir = 'csv parsed files'
        csv_path = Path(csv_dir)
        csv_path.mkdir(parents=True, exist_ok=True)

        self._csv_file_path = Path(csv_path, file_name)
        self._encoding = encoding



        super().__init__()


    async def save(self, data):
        if not isinstance(data, dict):
            raise TypeError('Wrong type')
        async with self._lock:
            if not self._csv_file_path.is_file():
                self._csv_headers = data.keys()
                buffer = io.StringIO(newline="")
                writer = csv.DictWriter(buffer, fieldnames=self._csv_headers)
                writer.writeheader()
                writer.writerow(data)
                csv_text = buffer.getvalue()
                async with file.open(self._csv_file_path, mode="a", encoding=self._encoding, newline="") as f:
                    await f.write(csv_text)
            else:
                buffer = io.StringIO(newline="")
                writer = csv.DictWriter(buffer, fieldnames=self._csv_headers)
                writer.writerow(data)
                csv_text = buffer.getvalue()
                async with file.open(self._csv_file_path, mode="a", encoding=self._encoding, newline="") as f:
                    await f.write(csv_text)



        
            


                

        
    async def close(self) -> None:
        ''' close connection'''
        pass    


        
 
    pass
    



