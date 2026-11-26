"""Print the RPC catalog from one MDH SDK checkout, in descriptor order by name."""
import argparse
import csv
from contextlib import redirect_stdout
from importlib import import_module
from pathlib import Path
import sys


def write_catalog(sdk_root, output):
    generated = sdk_root / "mdh_sdk_py/generated"
    if not generated.is_dir():
        raise ValueError(f"Missing mdh_sdk_py/generated under {sdk_root}")
    sys.path.insert(0, str(sdk_root))
    rows = []
    for path in sorted(generated.rglob("*_pb2.py")):
        module = ".".join(path.relative_to(sdk_root).with_suffix("").parts)
        # Some upstream snapshots announce their import path on stdout.
        with redirect_stdout(sys.stderr):
            descriptor = import_module(module).DESCRIPTOR
        for service in descriptor.services_by_name.values():
            for method in service.methods:
                rpc = f"/{service.full_name}/{method.name}"
                cli = ""
                check = "descriptor"
                if rpc == "/mdh_mds.MarketDataService/GetTrades":
                    cli = "data fetch --source grpc --kind trades"
                    check = "local-mtls"
                elif rpc in ("/mdh_mds.MarketDataService/GetAggregatedTradesInfo",
                             "/mdh_mds.MarketDataService/GetTradeVolumeForPeriod"):
                    cli = "data fetch --source grpc --kind bars-1m"
                    check = "local-mtls"
                elif rpc == "/mdh_mds.MarketDataService/GetOBVWAPVolume":
                    cli = "data fetch --source grpc --kind {pair-depth|fx-depth|futures-depth}"
                    check = "local-mtls"
                elif rpc in ("/mdh_mds.MarketDataService/GetOfficialClosingPrice",
                             "/mdh_mds.MarketDataService/GetTradeVolumeForDay"):
                    check = "request-serialization"
                rows.append((rpc, method.input_type.full_name, method.output_type.full_name,
                             "stream" if method.client_streaming else "unary",
                             "stream" if method.server_streaming else "unary",
                             cli, check))
    if not rows or len({r[0] for r in rows}) != len(rows):
        raise ValueError("Empty catalog or repeated RPC path")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("rpc", "request", "response", "request_mode", "response_mode", "nabla_cli", "local_check"))
    writer.writerows(sorted(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk-root", type=Path, default=Path(__file__).resolve().parent / "sdk")
    write_catalog(parser.parse_args().sdk_root.resolve(), sys.stdout)
