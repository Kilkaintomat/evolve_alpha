"""Build two MDH protobuf requests for a Moscow calendar day without opening a connection."""
import argparse
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from mdh_sdk_py.generated.mdh_mds.official_closing_price_request_pb2 import OfficialClosingPriceRequest
from mdh_sdk_py.generated.mdh_mds.trade_volume_for_day_request_pb2 import TradeVolumeForDayRequest


def daily_requests(symbol, day, board):
    if not symbol.strip() or any(char in symbol for char in ("%", "_")):
        raise ValueError("Use one literal symbol without SQL LIKE wildcards")
    start = datetime.combine(day, time.min, tzinfo=ZoneInfo("Europe/Moscow"))
    common = {"db": "STOCKS", "symbol": symbol, "trd_session_id": board}
    closing = OfficialClosingPriceRequest(**common)
    closing.time_span.start_time.FromDatetime(start)
    closing.time_span.end_time.FromDatetime(start + timedelta(days=1))
    volume = TradeVolumeForDayRequest(**common)
    volume.date.FromDatetime(start)
    return closing, volume


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--date", type=date.fromisoformat, required=True)
    parser.add_argument("--board", default="TQBR")
    args = parser.parse_args()
    for request in daily_requests(args.symbol, args.date, args.board):
        print(request.DESCRIPTOR.full_name)
        print(request)
