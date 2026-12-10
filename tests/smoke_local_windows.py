"""Exercise an unpacked local edition against a loopback chat API from its Windows venv."""
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread
from http.server import BaseHTTPRequestHandler
from socketserver import TCPServer

import yaml


class Model(BaseHTTPRequestHandler):
    requests = 0

    def do_POST(self):
        doc = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if (self.path != "/v1/chat/completions" or doc["model"] != "windows-smoke"
                or self.headers.get("Authorization") != "Bearer loopback-only"
                or "trade_saturday=0, trade_sunday=0" not in doc["messages"][0]["content"]):
            self.send_error(400)
            return
        type(self).requests += 1
        result = {"choices": [{"message": {"content": '{"expression":"RANK(TS_MEAN(parent, 3))"}'},
                               "finish_reason": "stop"}]}
        body = json.dumps(result).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    root = Path.cwd()
    cfg = yaml.safe_load((root / "configs/run_local.yaml").read_text(encoding="utf-8"))
    with TCPServer(("127.0.0.1", 0), Model) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        cfg["evolution"]["model"] = "windows-smoke"
        cfg["llm"].update(base_url=f"http://127.0.0.1:{server.server_address[1]}/v1",
                          api_key_env="NABLA_WINDOWS_TEST_KEY")
        config = root / "конфиг теста.yaml"
        config.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
        out = root / "результаты модели"
        command = [sys.executable, "-X", "utf8", "nabla/scripts/af.py", "evo-local",
                   "--panel", "data/demo", "--config", str(config), "--out", str(out),
                   "--mutations", "1", "--seed-limit", "2"]
        env = dict(os.environ, NABLA_WINDOWS_TEST_KEY="loopback-only", NO_PROXY="127.0.0.1")
        try:
            subprocess.run(command, env=env, check=True)
            subprocess.run([*command, "--resume"], env=env, check=True)
            result = json.loads((out / "summary.json").read_text(encoding="utf-8"))
            assert result["pool_size"] == 448 and result["seeds_scored"] == 2, result
            assert result["mutations_scored"] == 1 and Model.requests == 1, result
            assert (out / "best.py").is_file()
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
