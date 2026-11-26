"""Data worker: do not persist provider exceptions containing endpoints/credentials."""
import sys
from pathlib import Path

from alpha_factory.cli import read_json
from .cli import mark_failed, profile_for
from .core import DataError, materialize
from .providers import provider_factory


def main():
    output, profile_path = Path(sys.argv[1]), Path(sys.argv[2])
    try:
        request = read_json(output/'request.json')
        if request['kind'] == 'candles-1m':
            from .bars import collect
            from .common import write_json
            from .core import provenance, publish
            gaps = any('dataset' not in piece for piece in request['slices'])
            profile = profile_for(profile_path, request['profile'], request['source']) if gaps else None
            bars, quality, source = collect(request, profile, provider_factory)
            manifest = read_json(output/'manifest.json')
            manifest.update(source=source, **provenance())
            publish(output, {'bars.parquet': bars}, quality, manifest, request['budget'])
        else:
            profile = profile_for(profile_path,request['profile'],request['source'])
            materialize(request,profile,output,provider_factory)
        return 0
    except DataError as error:
        message = str(error)
    except (ImportError, ModuleNotFoundError):
        message = 'Dependency import failed; install requirements-data.lock.txt and verify any configured sdk_root'
    except FileNotFoundError:
        message = 'Local profile/SDK/certificate file is missing; verify profile paths'
    except Exception as error:
        # gRPC status code is safe to report; server details may contain credentials/query data.
        grpc = sys.modules.get("grpc")
        if grpc is not None and isinstance(error, grpc.RpcError):
            message = f'gRPC {error.code().name}; check credentials, access and timeout budget'
        else:
            message = f'Provider/data error ({type(error).__name__}); check access, schema, units and server limits'
    mark_failed(output,message)
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
