from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class VWAPOrders(_message.Message):
    __slots__ = ("symbol", "trd_session_id", "bid_value", "ask_value")
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    symbol: str
    trd_session_id: str
    bid_value: float
    ask_value: float
    def __init__(self, symbol: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., bid_value: _Optional[float] = ..., ask_value: _Optional[float] = ...) -> None: ...
