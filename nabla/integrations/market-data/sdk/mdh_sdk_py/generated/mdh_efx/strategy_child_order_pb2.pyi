from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class StrategyChildOrder(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "side", "forward_points", "price_average", "order_price", "price_last", "quantity_cumulative", "quantity_order", "quantity_last", "iceberg_display_quantity", "iceberg_display_variance_quantity", "settlement", "settlement_date", "iceberg_on", "status", "status_reason", "time_in_force", "sending_time", "transact_time", "id", "market_id", "lp_order_id", "strategy_id", "market_symbol_id", "parent_order_id", "child_order_id", "client_order_id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    SIDE_FIELD_NUMBER: _ClassVar[int]
    FORWARD_POINTS_FIELD_NUMBER: _ClassVar[int]
    PRICE_AVERAGE_FIELD_NUMBER: _ClassVar[int]
    ORDER_PRICE_FIELD_NUMBER: _ClassVar[int]
    PRICE_LAST_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_CUMULATIVE_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_ORDER_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_LAST_FIELD_NUMBER: _ClassVar[int]
    ICEBERG_DISPLAY_QUANTITY_FIELD_NUMBER: _ClassVar[int]
    ICEBERG_DISPLAY_VARIANCE_QUANTITY_FIELD_NUMBER: _ClassVar[int]
    SETTLEMENT_FIELD_NUMBER: _ClassVar[int]
    SETTLEMENT_DATE_FIELD_NUMBER: _ClassVar[int]
    ICEBERG_ON_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    STATUS_REASON_FIELD_NUMBER: _ClassVar[int]
    TIME_IN_FORCE_FIELD_NUMBER: _ClassVar[int]
    SENDING_TIME_FIELD_NUMBER: _ClassVar[int]
    TRANSACT_TIME_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    MARKET_ID_FIELD_NUMBER: _ClassVar[int]
    LP_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_ID_FIELD_NUMBER: _ClassVar[int]
    MARKET_SYMBOL_ID_FIELD_NUMBER: _ClassVar[int]
    PARENT_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    CHILD_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    CLIENT_ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    side: str
    forward_points: int
    price_average: int
    order_price: int
    price_last: int
    quantity_cumulative: int
    quantity_order: int
    quantity_last: int
    iceberg_display_quantity: int
    iceberg_display_variance_quantity: int
    settlement: str
    settlement_date: _timestamp_pb2.Timestamp
    iceberg_on: int
    status: str
    status_reason: str
    time_in_force: str
    sending_time: _timestamp_pb2.Timestamp
    transact_time: _timestamp_pb2.Timestamp
    id: int
    market_id: int
    lp_order_id: str
    strategy_id: int
    market_symbol_id: int
    parent_order_id: str
    child_order_id: str
    client_order_id: str
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., side: _Optional[str] = ..., forward_points: _Optional[int] = ..., price_average: _Optional[int] = ..., order_price: _Optional[int] = ..., price_last: _Optional[int] = ..., quantity_cumulative: _Optional[int] = ..., quantity_order: _Optional[int] = ..., quantity_last: _Optional[int] = ..., iceberg_display_quantity: _Optional[int] = ..., iceberg_display_variance_quantity: _Optional[int] = ..., settlement: _Optional[str] = ..., settlement_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., iceberg_on: _Optional[int] = ..., status: _Optional[str] = ..., status_reason: _Optional[str] = ..., time_in_force: _Optional[str] = ..., sending_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., transact_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., id: _Optional[int] = ..., market_id: _Optional[int] = ..., lp_order_id: _Optional[str] = ..., strategy_id: _Optional[int] = ..., market_symbol_id: _Optional[int] = ..., parent_order_id: _Optional[str] = ..., child_order_id: _Optional[str] = ..., client_order_id: _Optional[str] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
