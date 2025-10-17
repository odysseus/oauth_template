from typing import Any
from dataclasses import dataclass


@dataclass
class Message:
    status: str
    detail: str
    payload: Any | None = None


@dataclass
class FailMsg(Message):
    def __init__(self, detail: str, payload: Any | None = None):
        super().__init__("failure", detail, payload)


@dataclass
class SuccessMsg(Message):
    def __init__(self, detail: str, payload: Any | None = None):
        super().__init__("success", detail, payload)
