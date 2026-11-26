from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class Stat(_message.Message):
    __slots__ = ("symbol", "trd_session_id", "security_id", "currency", "settl_currency")
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ID_FIELD_NUMBER: _ClassVar[int]
    CURRENCY_FIELD_NUMBER: _ClassVar[int]
    SETTL_CURRENCY_FIELD_NUMBER: _ClassVar[int]
    symbol: str
    trd_session_id: str
    security_id: str
    currency: str
    settl_currency: str
    def __init__(self, symbol: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., security_id: _Optional[str] = ..., currency: _Optional[str] = ..., settl_currency: _Optional[str] = ...) -> None: ...
