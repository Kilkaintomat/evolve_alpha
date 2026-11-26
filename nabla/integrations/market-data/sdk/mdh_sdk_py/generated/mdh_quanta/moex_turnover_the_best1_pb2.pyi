from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class MOEXTurnoverTheBest1(_message.Message):
    __slots__ = ("timestamp", "date", "cny", "eur", "usd", "cny_share", "usd_share", "eur_share", "total")
    TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    DATE_FIELD_NUMBER: _ClassVar[int]
    CNY_FIELD_NUMBER: _ClassVar[int]
    EUR_FIELD_NUMBER: _ClassVar[int]
    USD_FIELD_NUMBER: _ClassVar[int]
    CNY_SHARE_FIELD_NUMBER: _ClassVar[int]
    USD_SHARE_FIELD_NUMBER: _ClassVar[int]
    EUR_SHARE_FIELD_NUMBER: _ClassVar[int]
    TOTAL_FIELD_NUMBER: _ClassVar[int]
    TRY_FIELD_NUMBER: _ClassVar[int]
    timestamp: _timestamp_pb2.Timestamp
    date: str
    cny: int
    eur: int
    usd: int
    cny_share: int
    usd_share: int
    eur_share: int
    total: int
    def __init__(self, timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., date: _Optional[str] = ..., cny: _Optional[int] = ..., eur: _Optional[int] = ..., usd: _Optional[int] = ..., cny_share: _Optional[int] = ..., usd_share: _Optional[int] = ..., eur_share: _Optional[int] = ..., total: _Optional[int] = ..., **kwargs) -> None: ...
