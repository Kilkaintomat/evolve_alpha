from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class VoiceAlert(_message.Message):
    __slots__ = ("time", "side", "quantity_base_executed_near", "tier", "extra_params")
    TIME_FIELD_NUMBER: _ClassVar[int]
    SIDE_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_BASE_EXECUTED_NEAR_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    EXTRA_PARAMS_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    side: str
    quantity_base_executed_near: int
    tier: str
    extra_params: str
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., side: _Optional[str] = ..., quantity_base_executed_near: _Optional[int] = ..., tier: _Optional[str] = ..., extra_params: _Optional[str] = ...) -> None: ...
