from mdh_efx import time_span_pb2 as _time_span_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ClientOrderByIdRequest(_message.Message):
    __slots__ = ("efx_order_id", "time_span")
    EFX_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    TIME_SPAN_FIELD_NUMBER: _ClassVar[int]
    efx_order_id: int
    time_span: _time_span_pb2.TimeSpan
    def __init__(self, efx_order_id: _Optional[int] = ..., time_span: _Optional[_Union[_time_span_pb2.TimeSpan, _Mapping]] = ...) -> None: ...
