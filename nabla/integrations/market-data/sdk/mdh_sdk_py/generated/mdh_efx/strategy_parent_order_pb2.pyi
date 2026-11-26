from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class StrategyParentOrder(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "side", "price_executed", "quantity_order", "quantity_executed", "trader", "status", "status_reason", "sending_time", "id", "sender_cl_order_id", "parent_order_id", "sender_id", "strategy_id", "strategy_type_id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    SIDE_FIELD_NUMBER: _ClassVar[int]
    PRICE_EXECUTED_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_ORDER_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_EXECUTED_FIELD_NUMBER: _ClassVar[int]
    TRADER_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    STATUS_REASON_FIELD_NUMBER: _ClassVar[int]
    SENDING_TIME_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    SENDER_CL_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    PARENT_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    SENDER_ID_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_ID_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_TYPE_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    side: str
    price_executed: int
    quantity_order: int
    quantity_executed: int
    trader: str
    status: str
    status_reason: str
    sending_time: _timestamp_pb2.Timestamp
    id: int
    sender_cl_order_id: str
    parent_order_id: str
    sender_id: int
    strategy_id: int
    strategy_type_id: str
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., side: _Optional[str] = ..., price_executed: _Optional[int] = ..., quantity_order: _Optional[int] = ..., quantity_executed: _Optional[int] = ..., trader: _Optional[str] = ..., status: _Optional[str] = ..., status_reason: _Optional[str] = ..., sending_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., id: _Optional[int] = ..., sender_cl_order_id: _Optional[str] = ..., parent_order_id: _Optional[str] = ..., sender_id: _Optional[int] = ..., strategy_id: _Optional[int] = ..., strategy_type_id: _Optional[str] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
