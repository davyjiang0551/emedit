from abc import ABC, abstractmethod
from typing import AsyncIterator


class AIProvider(ABC):
    @abstractmethod
    async def complete(self, messages: list[dict], **kwargs) -> str:
        pass

    @abstractmethod
    async def complete_stream(self, messages: list[dict], **kwargs) -> AsyncIterator[str]:
        pass
