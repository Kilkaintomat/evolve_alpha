from mdh_efx import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class VoiceAlertRequest(_message.Message):
    __slots__ = ("quantity_base_executed_near", "tier_pattern", "time_span")
    QUANTITY_BASE_EXECUTED_NEAR_FIELD_NUMBER: _ClassVar[int]
    TIER_PATTERN_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    quantity_base_executed_near: float
    tier_pattern: str
    time_span: _time_span_pb2.TimeSpan
    def __init__(self, quantity_base_executed_near: _Optional[float] = ..., tier_pattern: _Optional[str] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ...) -> None: ...
