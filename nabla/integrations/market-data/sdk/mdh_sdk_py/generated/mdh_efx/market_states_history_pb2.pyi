from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class MarketStatesHistory(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "tier", "market_state", "return_i", "r_i_interval", "q_1_left", "q_2_left", "q_3_left", "q_1_right", "q_2_right", "q_3_right", "vwap_bid_calculated", "vwap_ask_calculated", "vwap_bid_threshold", "vwap_ask_threshold", "vwap_low_amount", "vwap_high_amount", "vwap_mid_amount", "comment", "updated_by", "id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    MARKET_STATE_FIELD_NUMBER: _ClassVar[int]
    RETURN_I_FIELD_NUMBER: _ClassVar[int]
    R_I_INTERVAL_FIELD_NUMBER: _ClassVar[int]
    Q_1_LEFT_FIELD_NUMBER: _ClassVar[int]
    Q_2_LEFT_FIELD_NUMBER: _ClassVar[int]
    Q_3_LEFT_FIELD_NUMBER: _ClassVar[int]
    Q_1_RIGHT_FIELD_NUMBER: _ClassVar[int]
    Q_2_RIGHT_FIELD_NUMBER: _ClassVar[int]
    Q_3_RIGHT_FIELD_NUMBER: _ClassVar[int]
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
    tier: str
    market_state: str
    return_i: int
    r_i_interval: int
    q_1_left: int
    q_2_left: int
    q_3_left: int
    q_1_right: int
    q_2_right: int
    q_3_right: int
    vwap_bid_calculated: int
    vwap_ask_calculated: int
    vwap_bid_threshold: int
    vwap_ask_threshold: int
    vwap_low_amount: int
    vwap_high_amount: int
    vwap_mid_amount: int
    comment: str
    updated_by: str
    id: str
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., tier: _Optional[str] = ..., market_state: _Optional[str] = ..., return_i: _Optional[int] = ..., r_i_interval: _Optional[int] = ..., q_1_left: _Optional[int] = ..., q_2_left: _Optional[int] = ..., q_3_left: _Optional[int] = ..., q_1_right: _Optional[int] = ..., q_2_right: _Optional[int] = ..., q_3_right: _Optional[int] = ..., vwap_bid_calculated: _Optional[int] = ..., vwap_ask_calculated: _Optional[int] = ..., vwap_bid_threshold: _Optional[int] = ..., vwap_ask_threshold: _Optional[int] = ..., vwap_low_amount: _Optional[int] = ..., vwap_high_amount: _Optional[int] = ..., vwap_mid_amount: _Optional[int] = ..., comment: _Optional[str] = ..., updated_by: _Optional[str] = ..., id: _Optional[str] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
