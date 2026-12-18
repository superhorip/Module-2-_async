from abc import ABC, abstractmethod
import aiofiles
import json


class DataStorage(ABC):

    @abstractmethod
    async def save(self, data: dict) -> None:
        '''saves data'''
        pass


    async def close(self) -> None:
        ''' close connection'''
        pass


class JSONStorage(DataStorage):
    self._filename = 'json_parse_result.jsonl'

    pass


    



