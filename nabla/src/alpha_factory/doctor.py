"""Offline preflight for the selected market-data connector."""
from importlib import metadata
import os
import ssl
import sys

from .cli import ROOT, resolve
from .data.cli import profile_for


def run(args):
    failures = []

    def check(label, passed):
        print(f"{'ok' if passed else 'missing/invalid'}  {label}")
        if not passed:
            failures.append(label)

    check("Python 3.12", sys.version_info[:2] == (3, 12))
    for filename in ("requirements-demo.lock.txt", "requirements-data.lock.txt"):
        for line in (ROOT / filename).read_text().splitlines():
            if "==" not in line or line.startswith("#"):
                continue
            package, expected = line.strip().split("==")
            try:
                actual = metadata.version(package)
            except metadata.PackageNotFoundError:
                actual = None
            check(f"{package}=={expected}", actual == expected)

    source = args.source
    try:
        profile = profile_for(resolve(args.profile_file), source, source)
    except (ValueError, KeyError, TypeError, OSError):
        check(f"{source} profile (see config/data.example.json)", False)
        return 1
    if args.kind == "bars-1m":
        from .data.providers import candle_columns, grpc_candle_clock, identifier
        try:
            if source == "grpc":
                grpc_candle_clock(profile)
                sdk = resolve(profile.get("sdk_root", ROOT / "integrations/market-data/sdk"))
                generated = sdk / "mdh_sdk_py/generated/mdh_mds"
                check("aggregate candle protobuf files", all(
                    (generated / f"{rpc}{suffix}_pb2.py").is_file()
                    for rpc in ("aggregated_trades_info", "trade_volume_for_period")
                    for suffix in ("", "_request")))
            elif profile.get("candles_table"):
                candle_columns(profile)
            else:
                identifier(profile.get("table"))
        except ValueError as error:
            check(str(error), False)
        else:
            check("aggregate candle settings", True)
    check("endpoint", bool(os.environ.get(profile["host_env"]) or profile.get("host")))
    if source == "grpc":
        if "sdk_root" in profile:
            sdk = resolve(profile["sdk_root"]) / "mdh_sdk_py/generated"
            check("quant_main generated SDK", all((sdk / f).is_file() for f in
                  ("mdh_mds_api_pb2_grpc.py", "mdh_mds/trades_request_pb2.py", "mdh_mds/time_span_pb2.py")))
        else:
            try:
                from .data.get_trades import SCHEMA, message_types
                message_types(SCHEMA.read_bytes())
            except (ImportError, OSError, ValueError, TypeError, KeyError):
                check("bundled GetTrades protocol", False)
            else:
                check("bundled GetTrades protocol", True)
        try:
            tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            tls.load_verify_locations(cafile=str(resolve(profile["ca_cert"])))
            key = resolve(profile["client_cert_key"])
            if b"ENCRYPTED" in key.read_bytes():
                raise ValueError("encrypted key")
            tls.load_cert_chain(str(resolve(profile["client_cert"])), str(key), password=b"")
        except (OSError, ValueError):
            check("CA and matching client certificate / unencrypted PEM key", False)
        else:
            check("local TLS material", True)
    else:
        for field in ("username_env", "password_env"):
            check(field, bool(os.environ.get(profile[field])))
    return int(bool(failures))
