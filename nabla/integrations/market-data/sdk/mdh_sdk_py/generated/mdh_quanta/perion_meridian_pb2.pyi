from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class PerionMeridian(_message.Message):
    __slots__ = ("time", "v_10m_ask_range", "v_10m_bid_range", "v_20m_ask_range", "v_20m_bid_range", "v_30m_ask_range", "v_30m_bid_range", "v_50m_ask_range", "v_50m_bid_range")
    TIME_FIELD_NUMBER: _ClassVar[int]
    V_10M_ASK_RANGE_FIELD_NUMBER: _ClassVar[int]
    V_10M_BID_RANGE_FIELD_NUMBER: _ClassVar[int]
    V_20M_ASK_RANGE_FIELD_NUMBER: _ClassVar[int]
    V_20M_BID_RANGE_FIELD_NUMBER: _ClassVar[int]
    V_30M_ASK_RANGE_FIELD_NUMBER: _ClassVar[int]
    V_30M_BID_RANGE_FIELD_NUMBER: _ClassVar[int]
    V_50M_ASK_RANGE_FIELD_NUMBER: _ClassVar[int]
    V_50M_BID_RANGE_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    v_10m_ask_range: float
    v_10m_bid_range: float
    v_20m_ask_range: float
    v_20m_bid_range: float
    v_30m_ask_range: float
    v_30m_bid_range: float
    v_50m_ask_range: float
    v_50m_bid_range: float
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., v_10m_ask_range: _Optional[float] = ..., v_10m_bid_range: _Optional[float] = ..., v_20m_ask_range: _Optional[float] = ..., v_20m_bid_range: _Optional[float] = ..., v_30m_ask_range: _Optional[float] = ..., v_30m_bid_range: _Optional[float] = ..., v_50m_ask_range: _Optional[float] = ..., v_50m_bid_range: _Optional[float] = ...) -> None: ...
