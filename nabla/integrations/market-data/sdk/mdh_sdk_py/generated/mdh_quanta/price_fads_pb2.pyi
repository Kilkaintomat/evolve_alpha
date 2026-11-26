from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class PriceFads(_message.Message):
    __slots__ = ("time", "symbol", "sender", "tier", "tenor", "type", "state", "receiver", "account", "security_type", "capture_time", "sending_time", "settlement_date", "seq_num", "kafka_offset", "reset_reason", "bid_price_1", "bid_size_1", "ask_price_1", "ask_size_1")
    TIME_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    SENDER_FIELD_NUMBER: _ClassVar[int]
    TIER_FIELD_NUMBER: _ClassVar[int]
    TENOR_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    RECEIVER_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_FIELD_NUMBER: _ClassVar[int]
    SECURITY_TYPE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    SENDING_TIME_FIELD_NUMBER: _ClassVar[int]
    SETTLEMENT_DATE_FIELD_NUMBER: _ClassVar[int]
    SEQ_NUM_FIELD_NUMBER: _ClassVar[int]
    KAFKA_OFFSET_FIELD_NUMBER: _ClassVar[int]
    RESET_REASON_FIELD_NUMBER: _ClassVar[int]
    BID_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    BID_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    ASK_PRICE_1_FIELD_NUMBER: _ClassVar[int]
    ASK_SIZE_1_FIELD_NUMBER: _ClassVar[int]
    time: _timestamp_pb2.Timestamp
    symbol: str
    sender: str
    tier: str
    tenor: str
    type: int
    state: int
    receiver: str
    account: str
    security_type: str
    capture_time: _timestamp_pb2.Timestamp
    sending_time: _timestamp_pb2.Timestamp
    settlement_date: _timestamp_pb2.Timestamp
    seq_num: int
    kafka_offset: int
    reset_reason: str
    bid_price_1: int
    bid_size_1: int
    ask_price_1: int
    ask_size_1: int
    def __init__(self, time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., symbol: _Optional[str] = ..., sender: _Optional[str] = ..., tier: _Optional[str] = ..., tenor: _Optional[str] = ..., type: _Optional[int] = ..., state: _Optional[int] = ..., receiver: _Optional[str] = ..., account: _Optional[str] = ..., security_type: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., sending_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., settlement_date: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., seq_num: _Optional[int] = ..., kafka_offset: _Optional[int] = ..., reset_reason: _Optional[str] = ..., bid_price_1: _Optional[int] = ..., bid_size_1: _Optional[int] = ..., ask_price_1: _Optional[int] = ..., ask_size_1: _Optional[int] = ...) -> None: ...
