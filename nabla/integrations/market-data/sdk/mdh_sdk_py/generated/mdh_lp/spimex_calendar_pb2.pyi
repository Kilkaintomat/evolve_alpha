from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class SpimexCalendar(_message.Message):
    __slots__ = ("ulid", "time", "fut_series_code", "fut_series_name", "contract_type_name", "contract_type_code", "fut_type", "underlying_asset", "delivery_basis", "quotation", "price_unit_type", "base_asset_unit", "contract_volume_in_base_unit", "delivery_lot_in_base_unit", "min_price_change_currency", "min_price_change_estimation", "contract_currency_name", "contract_currency_code", "first_trading_day", "last_trading_day", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    FUT_SERIES_CODE_FIELD_NUMBER: _ClassVar[int]
    FUT_SERIES_NAME_FIELD_NUMBER: _ClassVar[int]
    CONTRACT_TYPE_NAME_FIELD_NUMBER: _ClassVar[int]
    CONTRACT_TYPE_CODE_FIELD_NUMBER: _ClassVar[int]
    FUT_TYPE_FIELD_NUMBER: _ClassVar[int]
    UNDERLYING_ASSET_FIELD_NUMBER: _ClassVar[int]
    DELIVERY_BASIS_FIELD_NUMBER: _ClassVar[int]
    QUOTATION_FIELD_NUMBER: _ClassVar[int]
    PRICE_UNIT_TYPE_FIELD_NUMBER: _ClassVar[int]
    BASE_ASSET_UNIT_FIELD_NUMBER: _ClassVar[int]
    CONTRACT_VOLUME_IN_BASE_UNIT_FIELD_NUMBER: _ClassVar[int]
    DELIVERY_LOT_IN_BASE_UNIT_FIELD_NUMBER: _ClassVar[int]
    MIN_PRICE_CHANGE_CURRENCY_FIELD_NUMBER: _ClassVar[int]
    MIN_PRICE_CHANGE_ESTIMATION_FIELD_NUMBER: _ClassVar[int]
    CONTRACT_CURRENCY_NAME_FIELD_NUMBER: _ClassVar[int]
    CONTRACT_CURRENCY_CODE_FIELD_NUMBER: _ClassVar[int]
    FIRST_TRADING_DAY_FIELD_NUMBER: _ClassVar[int]
    LAST_TRADING_DAY_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    fut_series_code: str
    fut_series_name: str
    contract_type_name: str
    contract_type_code: str
    fut_type: str
    underlying_asset: str
    delivery_basis: str
    quotation: str
    price_unit_type: str
    base_asset_unit: str
    contract_volume_in_base_unit: int
    delivery_lot_in_base_unit: int
    min_price_change_currency: int
    min_price_change_estimation: int
    contract_currency_name: str
    contract_currency_code: str
    first_trading_day: _timestamp_pb2.Timestamp
    last_trading_day: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., fut_series_code: _Optional[str] = ..., fut_series_name: _Optional[str] = ..., contract_type_name: _Optional[str] = ..., contract_type_code: _Optional[str] = ..., fut_type: _Optional[str] = ..., underlying_asset: _Optional[str] = ..., delivery_basis: _Optional[str] = ..., quotation: _Optional[str] = ..., price_unit_type: _Optional[str] = ..., base_asset_unit: _Optional[str] = ..., contract_volume_in_base_unit: _Optional[int] = ..., delivery_lot_in_base_unit: _Optional[int] = ..., min_price_change_currency: _Optional[int] = ..., min_price_change_estimation: _Optional[int] = ..., contract_currency_name: _Optional[str] = ..., contract_currency_code: _Optional[str] = ..., first_trading_day: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., last_trading_day: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
