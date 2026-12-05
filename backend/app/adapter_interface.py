from abc import ABC, abstractmethod


class adapter(ABC):
    @abstractmethod
    async def fetch(self):
        pass

    @abstractmethod
    def normalize(self, response):
        pass
