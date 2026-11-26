from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class SbertradeSecurityDefinition(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "security_id", "security_id_source", "security_desc", "cfi_code", "long_name_eng", "security_type", "currency", "settl_currency", "round_lot", "trd_session_id", "min_trade_vol", "settlement_date", "accrued_interest", "face_value", "min_price_increment", "min_price_increment_amount", "instr_attrib_type", "instr_attrib_value", "capture_time", "reader_write_db_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ID_FIELD_NUMBER: _ClassVar[int]
    SECURITY_ID_SOURCE_FIELD_NUMBER: _ClassVar[int]
    SECURITY_DESC_FIELD_NUMBER: _ClassVar[int]
    CFI_CODE_FIELD_NUMBER: _ClassVar[int]
    LONG_NAME_ENG_FIELD_NUMBER: _ClassVar[int]
    SECURITY_TYPE_FIELD_NUMBER: _ClassVar[int]
    CURRENCY_FIELD_NUMBER: _ClassVar[int]
    SETTL_CURRENCY_FIELD_NUMBER: _ClassVar[int]
    ROUND_LOT_FIELD_NUMBER: _ClassVar[int]
    TRD_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    MIN_TRADE_VOL_FIELD_NUMBER: _ClassVar[int]
    SETTLEMENT_DATE_FIELD_NUMBER: _ClassVar[int]
    ACCRUED_INTEREST_FIELD_NUMBER: _ClassVar[int]
    FACE_VALUE_FIELD_NUMBER: _ClassVar[int]
    MIN_PRICE_INCREMENT_FIELD_NUMBER: _ClassVar[int]
    MIN_PRICE_INCREMENT_AMOUNT_FIELD_NUMBER: _ClassVar[int]
    INSTR_ATTRIB_TYPE_FIELD_NUMBER: _ClassVar[int]
    INSTR_ATTRIB_VALUE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    security_id: str
    security_id_source: str
    security_desc: str
    cfi_code: str
    long_name_eng: str
    security_type: str
    currency: str
    settl_currency: str
    round_lot: int
    trd_session_id: str
    min_trade_vol: int
    settlement_date: _timestamp_pb2.Timestamp
    accrued_interest: int
    face_value: int
    min_price_increment: int
    min_price_increment_amount: int
    instr_attrib_type: int
    instr_attrib_value: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., security_id: _Optional[str] = ..., security_id_source: _Optional[str] = ..., security_desc: _Optional[str] = ..., cfi_code: _Optional[str] = ..., long_name_eng: _Optional[str] = ..., security_type: _Optional[str] = ..., currency: _Optional[str] = ..., settl_currency: _Optional[str] = ..., round_lot: _Optional[int] = ..., trd_session_id: _Optional[str] = ..., min_trade_vol: _Optional[int] = ..., settlement_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., accrued_interest: _Optional[int] = ..., face_value: _Optional[int] = ..., min_price_increment: _Optional[int] = ..., min_price_increment_amount: _Optional[int] = ..., instr_attrib_type: _Optional[int] = ..., instr_attrib_value: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
