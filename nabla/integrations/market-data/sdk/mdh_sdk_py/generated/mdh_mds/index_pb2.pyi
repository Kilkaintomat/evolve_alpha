from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Index(_message.Message):
    __slots__ = ("time", "symbol", "security_id_source", "entry_type", "price", "trade_value", "trade_condition", "index_cross_rate", "trd_session_id", "security_statistics", "md_update_action", "seq_num", "rpt_seq", "sending_time", "capture_time")
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ID_SOURCE_FIELD_NUMBER: _ClassVar[int]
    ENTRY_TYPE_FIELD_NUMBER: _ClassVar[int]
    PRICE_FIELD_NUMBER: _ClassVar[int]
    TRADE_VALUE_FIELD_NUMBER: _ClassVar[int]
    TRADE_CONDITION_FIELD_NUMBER: _ClassVar[int]
    INDEX_CROSS_RATE_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    SECURITY_STATISTICS_FIELD_NUMBER: _ClassVar[int]
    MD_UPDATE_ACTION_FIELD_NUMBER: _ClassVar[int]
    SEQ_NUM_FIELD_NUMBER: _ClassVar[int]
    RPT_SEQ_FIELD_NUMBER: _ClassVar[int]
    SENDING_TIME_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    symbol: str
    security_id_source: int
    entry_type: str
    price: int
    trade_value: int
    trade_condition: str
    index_cross_rate: int
    trd_session_id: str
    security_statistics: str
    md_update_action: int
    seq_num: int
    rpt_seq: int
    sending_time: _timestamp_pb2.Timestamp
    capture_time: _timestamp_pb2.Timestamp
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., security_id_source: _Optional[int] = ..., entry_type: _Optional[str] = ..., price: _Optional[int] = ..., trade_value: _Optional[int] = ..., trade_condition: _Optional[str] = ..., index_cross_rate: _Optional[int] = ..., trd_session_id: _Optional[str] = ..., security_statistics: _Optional[str] = ..., md_update_action: _Optional[int] = ..., seq_num: _Optional[int] = ..., rpt_seq: _Optional[int] = ..., sending_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
