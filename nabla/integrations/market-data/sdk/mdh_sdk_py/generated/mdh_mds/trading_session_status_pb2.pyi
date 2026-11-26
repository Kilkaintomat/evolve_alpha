from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class TradingSessionStatus(_message.Message):
    __slots__ = ("ulid", "time", "type", "trd_session_id", "trd_session_status", "text", "trd_session_open_time", "trd_session_close_time", "trd_session_interm_clearing_start_time", "trd_session_interm_clearing_end_time", "exchange_trd_session_id", "market_id", "market_segment_id", "trd_session_event", "stream_type", "seq_num", "sending_time", "capture_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_STATUS_FIELD_NUMBER: _ClassVar[int]
    TEXT_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_OPEN_TIME_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_CLOSE_TIME_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_INTERM_CLEARING_START_TIME_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_INTERM_CLEARING_END_TIME_FIELD_NUMBER: _ClassVar[int]
    EXCHANGE_TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    MARKET_ID_FIELD_NUMBER: _ClassVar[int]
    MARKET_SEGMENT_ID_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_EVENT_FIELD_NUMBER: _ClassVar[int]
    STREAM_TYPE_FIELD_NUMBER: _ClassVar[int]
    SEQ_NUM_FIELD_NUMBER: _ClassVar[int]
    SENDING_TIME_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    type: str
    trd_session_id: str
    trd_session_status: int
    text: str
    trd_session_open_time: _timestamp_pb2.Timestamp
    trd_session_close_time: _timestamp_pb2.Timestamp
    trd_session_interm_clearing_start_time: str
    trd_session_interm_clearing_end_time: str
    exchange_trd_session_id: int
    market_id: str
    market_segment_id: str
    trd_session_event: int
    stream_type: str
    seq_num: int
    sending_time: _timestamp_pb2.Timestamp
    capture_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., type: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., trd_session_status: _Optional[int] = ..., text: _Optional[str] = ..., trd_session_open_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., trd_session_close_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., trd_session_interm_clearing_start_time: _Optional[str] = ..., trd_session_interm_clearing_end_time: _Optional[str] = ..., exchange_trd_session_id: _Optional[int] = ..., market_id: _Optional[str] = ..., market_segment_id: _Optional[str] = ..., trd_session_event: _Optional[int] = ..., stream_type: _Optional[str] = ..., seq_num: _Optional[int] = ..., sending_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
