from google.protobuf import timestamp_pb2 as _timestamp_pb2
from mdh_quanta import price_level_pb2 as _price_level_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class OBSnapshotFlatFADS(_message.Message):
    __slots__ = ("ulid", "time", "symbol", "state", "type", "capture_time", "sending_time", "settlement_date", "sender", "receiver", "account", "tier", "tenor", "security_type", "reset_reason", "seq_num", "kafka_offset", "price_levels", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    SENDING_TIME_FIELD_NUMBER: _ClassVar[int]
    SETTLEMENT_DATE_FIELD_NUMBER: _ClassVar[int]
    SENDER_FIELD_NUMBER: _ClassVar[int]
    RECEIVER_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    SECURITY_TYPE_FIELD_NUMBER: _ClassVar[int]
    RESET_REASON_FIELD_NUMBER: _ClassVar[int]
    SEQ_NUM_FIELD_NUMBER: _ClassVar[int]
    KAFKA_OFFSET_FIELD_NUMBER: _ClassVar[int]
    PRICE_LEVELS_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    symbol: str
    state: int
    type: int
    capture_time: _timestamp_pb2.Timestamp
    sending_time: _timestamp_pb2.Timestamp
    settlement_date: _timestamp_pb2.Timestamp
    sender: str
    receiver: str
    account: str
    tier: str
    tenor: str
    security_type: str
    reset_reason: str
    seq_num: int
    kafka_offset: int
    price_levels: _containers.RepeatedCompositeFieldContainer[_price_level_pb2.PriceLevel]
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., state: _Optional[int] = ..., type: _Optional[int] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., sending_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., settlement_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., sender: _Optional[str] = ..., receiver: _Optional[str] = ..., account: _Optional[str] = ..., tier: _Optional[str] = ..., tenor: _Optional[str] = ..., security_type: _Optional[str] = ..., reset_reason: _Optional[str] = ..., seq_num: _Optional[int] = ..., kafka_offset: _Optional[int] = ..., price_levels: _Optional[_Iterable[_Union[_price_level_pb2.PriceLevel, _Mapping]]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
