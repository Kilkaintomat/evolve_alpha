"""Result links follow the app origin without launching workers or sockets."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from alpha_view.__main__ import main


class CLIResultURLTests(unittest.TestCase):
    def setUp(self):
        environment = mock.patch.dict(os.environ)
        environment.start()
        self.addCleanup(environment.stop)
        os.environ.pop("ALPHA_VIEW_BASE_URL", None)

    def invoke(self, arguments):
        if ('demo' in arguments or 'submit' in arguments) and '--test-auto-view' not in arguments:
            arguments = [*arguments, '--no-view']
        arguments = [a for a in arguments if a != '--test-auto-view']
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(arguments)
        return code, stdout.getvalue(), stderr.getvalue()

    @mock.patch('alpha_view.store.Store.update_run')
    @mock.patch('alpha_view.launch.start_view', return_value={'url':'http://127.0.0.1:8768/?run=new','port':8768})
    @mock.patch('alpha_view.runner.submit', return_value={'id':'new'})
    def test_default_submit_returns_actual_new_view_port(self, submit, launch, update):
        code, output, error = self.invoke(['demo','--test-auto-view','--view-port','8766'])
        self.assertEqual((code,error),(0,''))
        self.assertEqual(json.loads(output)['url'],'http://127.0.0.1:8768/?run=new')
        self.assertEqual(launch.call_args.kwargs['port'],8766)

    @mock.patch('alpha_view.launch.start_view', side_effect=RuntimeError('view unavailable'))
    @mock.patch('alpha_view.runner.submit', return_value={'id':'still-running'})
    def test_view_failure_preserves_submitted_job_identity(self, submit, launch):
        code, output, error = self.invoke(['demo','--test-auto-view'])
        self.assertEqual((code,error),(0,''))
        self.assertEqual(json.loads(output)['id'],'still-running')
        self.assertEqual(json.loads(output)['viewer_error'],'view unavailable')
        self.assertIsNone(json.loads(output)['url'])

    @mock.patch("alpha_view.runner.submit", return_value={"id": "default-run"})
    def test_default_demo_link(self, submit):
        code, output, error = self.invoke(["demo"])
        self.assertEqual((code, error), (0, ""))
        self.assertEqual(json.loads(output)["url"], "http://127.0.0.1:8765/?run=default-run")
        submit.assert_called_once()

    @mock.patch("alpha_view.runner.submit", return_value={"id": "monthly"})
    def test_submit_uses_environment_origin(self, submit):
        os.environ["ALPHA_VIEW_BASE_URL"] = "http://127.0.0.1:8766/"
        with tempfile.TemporaryDirectory() as folder:
            spec = Path(folder) / "run.json"
            spec.write_text(json.dumps({"name": "Monthly alphas"}), encoding="utf-8")
            code, output, error = self.invoke(["submit", str(spec)])
        self.assertEqual((code, error), (0, ""))
        self.assertEqual(json.loads(output)["url"], "http://127.0.0.1:8766/?run=monthly")
        self.assertEqual(submit.call_args.args[1], {"name": "Monthly alphas"})

    @mock.patch("alpha_view.runner.submit", return_value={"id": "run + &?"})
    def test_explicit_origin_overrides_environment_and_encodes_id(self, submit):
        os.environ["ALPHA_VIEW_BASE_URL"] = "http://127.0.0.1:8765"
        code, output, error = self.invoke(["--base-url", "https://alphas.example.org/", "demo"])
        self.assertEqual((code, error), (0, ""))
        self.assertEqual(json.loads(output)["url"], "https://alphas.example.org/?run=run+%2B+%26%3F")

    @mock.patch("alpha_view.sdk.RunWriter.create")
    @mock.patch("alpha_view.importers.load_financial_report", return_value=({"name": "Report"}, []))
    def test_import_report_uses_configured_origin(self, load, create):
        writer = create.return_value.__enter__.return_value
        writer.run_id = "imported"
        code, output, error = self.invoke(["--base-url", "http://[::1]:8766", "import-report", "reports/monthly"])
        self.assertEqual((code, error), (0, ""))
        self.assertEqual(json.loads(output), {"id": "imported", "imported": 0, "url": "http://[::1]:8766/?run=imported"})
        load.assert_called_once()

    @mock.patch("alpha_view.runner.submit")
    def test_invalid_origins_rejected_before_submit(self, submit):
        values = ["", "localhost:8766", "ftp://example.org", "http://", "http:///example.org",
                  "http://user:secret@example.org", "http://user@example.org", "http://example.org/app",
                  "http://example.org/?run=old", "http://example.org/#old", "http://example.org?",
                  "http://example.org#", "http://bad host", "http://example.org\n", "http://example.org\\app",
                  "http://example.org:invalid", "http://example.org:99999", "http://example.org:0",
                  "http://example.org:", "http://[::1"]
        for origin in values:
            with self.subTest(origin=origin):
                code, output, error = self.invoke(["--base-url", origin, "demo"])
                self.assertEqual((code, output), (2, ""))
                self.assertTrue(json.loads(error)["error"].startswith("ValueError:"))
        submit.assert_not_called()

    @mock.patch("alpha_view.runner.submit")
    def test_invalid_environment_origin_is_rejected(self, submit):
        os.environ["ALPHA_VIEW_BASE_URL"] = "http://example.org/app"
        code, output, error = self.invoke(["demo"])
        self.assertEqual((code, output), (2, ""))
        self.assertIn("Base URL", json.loads(error)["error"])
        submit.assert_not_called()

    @mock.patch("alpha_view.server.serve")
    def test_serve_port_is_independent_of_result_origin(self, serve):
        code, output, error = self.invoke(["--root", "store", "--base-url", "https://alphas.example.org", "serve", "--port", "8766"])
        self.assertEqual((code, output, error), (0, "", ""))
        serve.assert_called_once_with("store", port=8766, open_browser=False)


if __name__ == "__main__":
    unittest.main()
