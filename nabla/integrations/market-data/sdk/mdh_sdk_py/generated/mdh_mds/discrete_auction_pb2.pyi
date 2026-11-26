from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class DiscreteAuction(_message.Message):
    __slots__ = ("time", "type", "trd_ses_close_time_from", "trd_ses_close_time_till", "trd_ses_open_time", "auction_id", "exchange_trd_session_id", "event_id_open", "event_id_close", "underlying_symbol", "seq_num", "sending_time", "capture_time")
    TIME_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    TRD_SES_CLOSE_TIME_FROM_FIELD_NUMBER: _ClassVar[int]
    TRD_SES_CLOSE_TIME_TILL_FIELD_NUMBER: _ClassVar[int]
    TRD_SES_OPEN_TIME_FIELD_NUMBER: _ClassVar[int]
    AUCTION_ID_FIELD_NUMBER: _ClassVar[int]
    EXCHANGE_TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    EVENT_ID_OPEN_FIELD_NUMBER: _ClassVar[int]
    EVENT_ID_CLOSE_FIELD_NUMBER: _ClassVar[int]
    UNDERLYING_SYMBOL_FIELD_NUMBER: _ClassVar[int]
    SEQ_NUM_FIELD_NUMBER: _ClassVar[int]
    SENDING_TIME_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    type: str
    trd_ses_close_time_from: _timestamp_pb2.Timestamp
    trd_ses_close_time_till: _timestamp_pb2.Timestamp
    trd_ses_open_time: _timestamp_pb2.Timestamp
    auction_id: int
    exchange_trd_session_id: int
    event_id_open: int
    event_id_close: int
    underlying_symbol: str
    seq_num: int
    sending_time: _timestamp_pb2.Timestamp
    capture_time: _timestamp_pb2.Timestamp
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., type: _Optional[str] = ..., trd_ses_close_time_from: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., trd_ses_close_time_till: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., trd_ses_open_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., auction_id: _Optional[int] = ..., exchange_trd_session_id: _Optional[int] = ..., event_id_open: _Optional[int] = ..., event_id_close: _Optional[int] = ..., underlying_symbol: _Optional[str] = ..., seq_num: _Optional[int] = ..., sending_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
