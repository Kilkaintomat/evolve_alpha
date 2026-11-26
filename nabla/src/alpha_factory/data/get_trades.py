"""Load only the GetTrades message definitions in an isolated protobuf pool."""
from google.protobuf import descriptor_pb2, descriptor_pool, message_factory, text_format, timestamp_pb2

from alpha_factory.cli import ROOT

SCHEMA = ROOT / "integrations/market-data/protocol/get_trades.textproto"
METHOD = "/mdh_mds.MarketDataService/GetTrades"


def message_types(schema):
    definitions = descriptor_pb2.FileDescriptorSet()
    try:
        text_format.Parse(schema.decode("utf-8"), definitions)
    except text_format.ParseError as exc:
        raise ValueError("Invalid bundled GetTrades schema") from exc
    pool = descriptor_pool.DescriptorPool()
    pool.AddSerializedFile(timestamp_pb2.DESCRIPTOR.serialized_pb)
    for definition in definitions.file:
        pool.Add(definition)
    return tuple(message_factory.GetMessageClass(pool.FindMessageTypeByName("mdh_mds." + name))
                 for name in ("TradesRequest", "TimeSpan", "Trades"))
