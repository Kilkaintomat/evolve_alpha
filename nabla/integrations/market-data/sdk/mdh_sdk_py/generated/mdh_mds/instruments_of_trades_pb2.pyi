from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class InstrumentsOfTrades(_message.Message):
    __slots__ = ("symbol", "trd_session_id")
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    symbol: str
    trd_session_id: str
    def __init__(self, symbol: _Optional[str] = ..., trd_session_id: _Optional[str] = ...) -> None: ...
