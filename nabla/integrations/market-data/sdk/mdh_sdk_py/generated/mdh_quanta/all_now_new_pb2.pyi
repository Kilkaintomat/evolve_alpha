from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class AllNowNew(_message.Message):
    __slots__ = ("timestamp", "v_1_vw_ask_value", "v_1_vw_bid_value", "v_10_vw_ask_value", "v_10_vw_bid_value", "v_20_vw_ask_value", "v_20_vw_bid_value", "v_30_vw_ask_value", "v_30_vw_bid_value", "v_50_vw_ask_value", "v_50_vw_bid_value")
    TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    V_1_VW_ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    V_1_VW_BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    V_10_VW_ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    V_10_VW_BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    V_20_VW_ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    V_20_VW_BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    V_30_VW_ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    V_30_VW_BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    V_50_VW_ASK_VALUE_FIELD_NUMBER: _ClassVar[int]
    V_50_VW_BID_VALUE_FIELD_NUMBER: _ClassVar[int]
    timestamp: _timestamp_pb2.Timestamp
    v_1_vw_ask_value: float
    v_1_vw_bid_value: float
    v_10_vw_ask_value: float
    v_10_vw_bid_value: float
    v_20_vw_ask_value: float
    v_20_vw_bid_value: float
    v_30_vw_ask_value: float
    v_30_vw_bid_value: float
    v_50_vw_ask_value: float
    v_50_vw_bid_value: float
    def __init__(self, timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., v_1_vw_ask_value: _Optional[float] = ..., v_1_vw_bid_value: _Optional[float] = ..., v_10_vw_ask_value: _Optional[float] = ..., v_10_vw_bid_value: _Optional[float] = ..., v_20_vw_ask_value: _Optional[float] = ..., v_20_vw_bid_value: _Optional[float] = ..., v_30_vw_ask_value: _Optional[float] = ..., v_30_vw_bid_value: _Optional[float] = ..., v_50_vw_ask_value: _Optional[float] = ..., v_50_vw_bid_value: _Optional[float] = ...) -> None: ...
