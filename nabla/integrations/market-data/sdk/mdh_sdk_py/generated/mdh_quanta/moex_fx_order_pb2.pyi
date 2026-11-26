from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class MoexFxOrder(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "order_id", "price", "entry_type", "size", "order_status", "trd_session_id", "trd_session", "no_trd_session", "security_statistics", "md_update_action", "seq_num", "rpt_seq", "sending_time", "capture_time", "collector_decode_time", "collector_queue_time", "collector_sending_time", "reader_capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    PRICE_FIELD_NUMBER: _ClassVar[int]
    ENTRY_TYPE_FIELD_NUMBER: _ClassVar[int]
    SIZE_FIELD_NUMBER: _ClassVar[int]
    ORDER_STATUS_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_FIELD_NUMBER: _ClassVar[int]
    NO_TRD_SESSION_FIELD_NUMBER: _ClassVar[int]
    SECURITY_STATISTICS_FIELD_NUMBER: _ClassVar[int]
    MD_UPDATE_ACTION_FIELD_NUMBER: _ClassVar[int]
    SEQ_NUM_FIELD_NUMBER: _ClassVar[int]
    RPT_SEQ_FIELD_NUMBER: _ClassVar[int]
    SENDING_TIME_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    COLLECTOR_DECODE_TIME_FIELD_NUMBER: _ClassVar[int]
    COLLECTOR_QUEUE_TIME_FIELD_NUMBER: _ClassVar[int]
    COLLECTOR_SENDING_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    order_id: int
    price: int
    entry_type: int
    size: int
    order_status: str
    trd_session_id: str
    trd_session: str
    no_trd_session: str
    security_statistics: str
    md_update_action: int
    seq_num: int
    rpt_seq: int
    sending_time: _timestamp_pb2.Timestamp
    capture_time: _timestamp_pb2.Timestamp
    collector_decode_time: _timestamp_pb2.Timestamp
    collector_queue_time: _timestamp_pb2.Timestamp
    collector_sending_time: _timestamp_pb2.Timestamp
    reader_capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., order_id: _Optional[int] = ..., price: _Optional[int] = ..., entry_type: _Optional[int] = ..., size: _Optional[int] = ..., order_status: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., trd_session: _Optional[str] = ..., no_trd_session: _Optional[str] = ..., security_statistics: _Optional[str] = ..., md_update_action: _Optional[int] = ..., seq_num: _Optional[int] = ..., rpt_seq: _Optional[int] = ..., sending_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., collector_decode_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., collector_queue_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., collector_sending_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
