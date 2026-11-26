from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class FadsDepositTrade(_message.Message):
    __slots__ = ("ulid", "time", "currency", "term", "trade_date", "start_date", "maturity_date", "volume", "end_volume", "core_rate", "sales_rate", "sales_markup", "source", "tier", "quote", "product", "rollover", "early_repay", "confirmed_by", "modified_by", "ibl_mx_book", "client_name", "client_side", "user_note", "account", "account_type", "id", "trade_id", "order_id", "ref_trade_id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    CURRENCY_FIELD_NUMBER: _ClassVar[int]
    TERM_FIELD_NUMBER: _ClassVar[int]
    TRADE_DATE_FIELD_NUMBER: _ClassVar[int]
    START_DATE_FIELD_NUMBER: _ClassVar[int]
    MATURITY_DATE_FIELD_NUMBER: _ClassVar[int]
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    END_VOLUME_FIELD_NUMBER: _ClassVar[int]
    CORE_RATE_FIELD_NUMBER: _ClassVar[int]
    SALES_RATE_FIELD_NUMBER: _ClassVar[int]
    SALES_MARKUP_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    QUOTE_FIELD_NUMBER: _ClassVar[int]
    PRODUCT_FIELD_NUMBER: _ClassVar[int]
    ROLLOVER_FIELD_NUMBER: _ClassVar[int]
    EARLY_REPAY_FIELD_NUMBER: _ClassVar[int]
    CONFIRMED_BY_FIELD_NUMBER: _ClassVar[int]
    MODIFIED_BY_FIELD_NUMBER: _ClassVar[int]
    IBL_MX_BOOK_FIELD_NUMBER: _ClassVar[int]
    CLIENT_NAME_FIELD_NUMBER: _ClassVar[int]
    CLIENT_SIDE_FIELD_NUMBER: _ClassVar[int]
    USER_NOTE_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_TYPE_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    TRADE_ID_FIELD_NUMBER: _ClassVar[int]
    ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    REF_TRADE_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    currency: str
    term: str
    trade_date: _timestamp_pb2.Timestamp
    start_date: _timestamp_pb2.Timestamp
    maturity_date: _timestamp_pb2.Timestamp
    volume: int
    end_volume: int
    core_rate: int
    sales_rate: int
    sales_markup: int
    source: str
    tier: str
    quote: str
    product: str
    rollover: str
    early_repay: str
    confirmed_by: str
    modified_by: str
    ibl_mx_book: str
    client_name: str
    client_side: int
    user_note: str
    account: str
    account_type: str
    id: int
    trade_id: int
    order_id: str
    ref_trade_id: str
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., currency: _Optional[str] = ..., term: _Optional[str] = ..., trade_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., start_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., maturity_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., volume: _Optional[int] = ..., end_volume: _Optional[int] = ..., core_rate: _Optional[int] = ..., sales_rate: _Optional[int] = ..., sales_markup: _Optional[int] = ..., source: _Optional[str] = ..., tier: _Optional[str] = ..., quote: _Optional[str] = ..., product: _Optional[str] = ..., rollover: _Optional[str] = ..., early_repay: _Optional[str] = ..., confirmed_by: _Optional[str] = ..., modified_by: _Optional[str] = ..., ibl_mx_book: _Optional[str] = ..., client_name: _Optional[str] = ..., client_side: _Optional[int] = ..., user_note: _Optional[str] = ..., account: _Optional[str] = ..., account_type: _Optional[str] = ..., id: _Optional[int] = ..., trade_id: _Optional[int] = ..., order_id: _Optional[str] = ..., ref_trade_id: _Optional[str] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
