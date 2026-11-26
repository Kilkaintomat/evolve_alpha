from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class RfsRfqQuoteMarketPrice(_message.Message):
    __slots__ = ("ulid", "time", "near_trd_ask_forward_point", "near_trd_bid_forward_point", "far_trd_ask_forward_point", "far_trd_bid_forward_point", "ask_trd_ref_price", "bid_trd_ref_price", "ask_ref_price", "bid_ref_price", "near_bid_forward_point", "near_ask_forward_point", "far_ask_forward_point", "far_bid_forward_point", "switch_far_leg_points", "got_prices", "near_volume_band", "far_volume_band", "far_trd_volume_band", "near_trd_volume_band", "ref_volume_band", "ref_trd_volume_band", "request_id", "core_source", "capture_time", "reader_write_db_time", "write_time")
    ULID_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    NEAR_TRD_ASK_FORWARD_POINT_FIELD_NUMBER: _ClassVar[int]
    NEAR_TRD_BID_FORWARD_POINT_FIELD_NUMBER: _ClassVar[int]
    FAR_TRD_ASK_FORWARD_POINT_FIELD_NUMBER: _ClassVar[int]
    FAR_TRD_BID_FORWARD_POINT_FIELD_NUMBER: _ClassVar[int]
    ASK_TRD_REF_PRICE_FIELD_NUMBER: _ClassVar[int]
    BID_TRD_REF_PRICE_FIELD_NUMBER: _ClassVar[int]
    ASK_REF_PRICE_FIELD_NUMBER: _ClassVar[int]
    BID_REF_PRICE_FIELD_NUMBER: _ClassVar[int]
    NEAR_BID_FORWARD_POINT_FIELD_NUMBER: _ClassVar[int]
    NEAR_ASK_FORWARD_POINT_FIELD_NUMBER: _ClassVar[int]
    FAR_ASK_FORWARD_POINT_FIELD_NUMBER: _ClassVar[int]
    FAR_BID_FORWARD_POINT_FIELD_NUMBER: _ClassVar[int]
    SWITCH_FAR_LEG_POINTS_FIELD_NUMBER: _ClassVar[int]
    GOT_PRICES_FIELD_NUMBER: _ClassVar[int]
    NEAR_VOLUME_BAND_FIELD_NUMBER: _ClassVar[int]
    FAR_VOLUME_BAND_FIELD_NUMBER: _ClassVar[int]
    FAR_TRD_VOLUME_BAND_FIELD_NUMBER: _ClassVar[int]
    NEAR_TRD_VOLUME_BAND_FIELD_NUMBER: _ClassVar[int]
    REF_VOLUME_BAND_FIELD_NUMBER: _ClassVar[int]
    REF_TRD_VOLUME_BAND_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    CORE_SOURCE_FIELD_NUMBER: _ClassVar[int]
    CAPTURE_TIME_FIELD_NUMBER: _ClassVar[int]
    READER_WRITE_DB_TIME_FIELD_NUMBER: _ClassVar[int]
    WRITE_TIME_FIELD_NUMBER: _ClassVar[int]
    ulid: str
    time: _timestamp_pb2.Timestamp
    near_trd_ask_forward_point: int
    near_trd_bid_forward_point: int
    far_trd_ask_forward_point: int
    far_trd_bid_forward_point: int
    ask_trd_ref_price: int
    bid_trd_ref_price: int
    ask_ref_price: int
    bid_ref_price: int
    near_bid_forward_point: int
    near_ask_forward_point: int
    far_ask_forward_point: int
    far_bid_forward_point: int
    switch_far_leg_points: int
    got_prices: int
    near_volume_band: int
    far_volume_band: int
    far_trd_volume_band: int
    near_trd_volume_band: int
    ref_volume_band: int
    ref_trd_volume_band: int
    request_id: str
    core_source: str
    capture_time: _timestamp_pb2.Timestamp
    reader_write_db_time: _timestamp_pb2.Timestamp
    write_time: _timestamp_pb2.Timestamp
    def __init__(self, ulid: _Optional[str] = ..., time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., near_trd_ask_forward_point: _Optional[int] = ..., near_trd_bid_forward_point: _Optional[int] = ..., far_trd_ask_forward_point: _Optional[int] = ..., far_trd_bid_forward_point: _Optional[int] = ..., ask_trd_ref_price: _Optional[int] = ..., bid_trd_ref_price: _Optional[int] = ..., ask_ref_price: _Optional[int] = ..., bid_ref_price: _Optional[int] = ..., near_bid_forward_point: _Optional[int] = ..., near_ask_forward_point: _Optional[int] = ..., far_ask_forward_point: _Optional[int] = ..., far_bid_forward_point: _Optional[int] = ..., switch_far_leg_points: _Optional[int] = ..., got_prices: _Optional[int] = ..., near_volume_band: _Optional[int] = ..., far_volume_band: _Optional[int] = ..., far_trd_volume_band: _Optional[int] = ..., near_trd_volume_band: _Optional[int] = ..., ref_volume_band: _Optional[int] = ..., ref_trd_volume_band: _Optional[int] = ..., request_id: _Optional[str] = ..., core_source: _Optional[str] = ..., capture_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., reader_write_db_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., write_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
