from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class TradeVolumeForPeriod(_message.Message):
    __slots__ = ("symbol", "trd_session_id", "value", "security_id", "value_in_units")
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    VALUE_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ID_FIELD_NUMBER: _ClassVar[int]
    VALUE_IN_UNITS_FIELD_NUMBER: _ClassVar[int]
    symbol: str
    trd_session_id: str
    value: int
    security_id: str
    value_in_units: int
    def __init__(self, symbol: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., value: _Optional[int] = ..., security_id: _Optional[str] = ..., value_in_units: _Optional[int] = ...) -> None: ...
