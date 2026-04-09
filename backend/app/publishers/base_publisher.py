from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class PublishResult:
    ok: bool
    platform_url: str = ""
    error_msg: str = ""


class BasePublisher(ABC):
    @abstractmethod
    async def publish(
        self,
        title: str,
        content_md: str,
        credentials: dict,
    ) -> PublishResult:
        """Publish a post. Return PublishResult."""
        ...
