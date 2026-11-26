from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class CurrencyPnl(_message.Message):
    __slots__ = ("ulid", "time", "currency", "cost", "position_value", "position", "realised_pnl", "unrealised_pnl", "pnl", "realised_desk_pnl", "realised_sales_pnl", "book", "mdc_extra_params", "pos_price", "pip_pl", "last_trade_id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    CURRENCY_FIELD_NUMBER: _ClassVar[int]
    COST_FIELD_NUMBER: _ClassVar[int]
    POSITION_VALUE_FIELD_NUMBER: _ClassVar[int]
    POSITION_FIELD_NUMBER: _ClassVar[int]
    REALISED_PNL_FIELD_NUMBER: _ClassVar[int]
    UNREALISED_PNL_FIELD_NUMBER: _ClassVar[int]
    PNL_FIELD_NUMBER: _ClassVar[int]
    REALISED_DESK_PNL_FIELD_NUMBER: _ClassVar[int]
    REALISED_SALES_PNL_FIELD_NUMBER: _ClassVar[int]
    BOOK_FIELD_NUMBER: _ClassVar[int]
    MDC_EXTRA_PARAMS_FIELD_NUMBER: _ClassVar[int]
    POS_PRICE_FIELD_NUMBER: _ClassVar[int]
    PIP_PL_FIELD_NUMBER: _ClassVar[int]
    LAST_TRADE_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    currency: str
    cost: int
    position_value: int
    position: int
    realised_pnl: int
    unrealised_pnl: int
    pnl: int
    realised_desk_pnl: int
    realised_sales_pnl: int
    book: str
    mdc_extra_params: str
    pos_price: int
    pip_pl: int
    last_trade_id: str
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., currency: _Optional[str] = ..., cost: _Optional[int] = ..., position_value: _Optional[int] = ..., position: _Optional[int] = ..., realised_pnl: _Optional[int] = ..., unrealised_pnl: _Optional[int] = ..., pnl: _Optional[int] = ..., realised_desk_pnl: _Optional[int] = ..., realised_sales_pnl: _Optional[int] = ..., book: _Optional[str] = ..., mdc_extra_params: _Optional[str] = ..., pos_price: _Optional[int] = ..., pip_pl: _Optional[int] = ..., last_trade_id: _Optional[str] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
