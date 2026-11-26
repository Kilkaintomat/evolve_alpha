from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Imbalance(_message.Message):
    __slots__ = ("time", "symbol", "entry_type", "size", "trd_session", "trd_session_id", "md_update_action", "seq_num", "rpt_seq", "sending_time", "capture_time")
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    ENTRY_TYPE_FIELD_NUMBER: _ClassVar[int]
    SIZE_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    MD_UPDATE_ACTION_FIELD_NUMBER: _ClassVar[int]
    SEQ_NUM_FIELD_NUMBER: _ClassVar[int]
    RPT_SEQ_FIELD_NUMBER: _ClassVar[int]
    SENDING_TIME_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    symbol: str
    entry_type: str
    size: int
    trd_session: str
    trd_session_id: str
    md_update_action: int
    seq_num: int
    rpt_seq: int
    sending_time: _timestamp_pb2.Timestamp
    capture_time: _timestamp_pb2.Timestamp
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., entry_type: _Optional[str] = ..., size: _Optional[int] = ..., trd_session: _Optional[str] = ..., trd_session_id: _Optional[str] = ..., md_update_action: _Optional[int] = ..., seq_num: _Optional[int] = ..., rpt_seq: _Optional[int] = ..., sending_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
