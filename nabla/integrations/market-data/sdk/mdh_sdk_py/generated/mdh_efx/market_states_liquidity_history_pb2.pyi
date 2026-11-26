from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class MarketStatesLiquidityHistory(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "signal", "vwap_bid_calculated", "vwap_ask_calculated", "vwap_bid_threshold", "vwap_ask_threshold", "vwap_low_amount", "vwap_high_amount", "vwap_mid_amount", "comment", "updated_by", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    SIGNAL_FIELD_NUMBER: _ClassVar[int]
    VWAP_BID_CALCULATED_FIELD_NUMBER: _ClassVar[int]
    VWAP_ASK_CALCULATED_FIELD_NUMBER: _ClassVar[int]
    VWAP_BID_THRESHOLD_FIELD_NUMBER: _ClassVar[int]
    VWAP_ASK_THRESHOLD_FIELD_NUMBER: _ClassVar[int]
    VWAP_LOW_AMOUNT_FIELD_NUMBER: _ClassVar[int]
    VWAP_HIGH_AMOUNT_FIELD_NUMBER: _ClassVar[int]
    VWAP_MID_AMOUNT_FIELD_NUMBER: _ClassVar[int]
    COMMENT_FIELD_NUMBER: _ClassVar[int]
    UPDATED_BY_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    signal: str
    vwap_bid_calculated: int
    vwap_ask_calculated: int
    vwap_bid_threshold: int
    vwap_ask_threshold: int
    vwap_low_amount: int
    vwap_high_amount: int
    vwap_mid_amount: int
    comment: str
    updated_by: str
    id: int
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., signal: _Optional[str] = ..., vwap_bid_calculated: _Optional[int] = ..., vwap_ask_calculated: _Optional[int] = ..., vwap_bid_threshold: _Optional[int] = ..., vwap_ask_threshold: _Optional[int] = ..., vwap_low_amount: _Optional[int] = ..., vwap_high_amount: _Optional[int] = ..., vwap_mid_amount: _Optional[int] = ..., comment: _Optional[str] = ..., updated_by: _Optional[str] = ..., id: _Optional[int] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
