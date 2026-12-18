"""Regression tests for deployment verification, with no network or credentials."""

from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import unquote, urlsplit

import deploy_netlify as deploy


class ServedHTMLTests(unittest.TestCase):
    def test_host_comments_and_pretty_links_preserve_content(self):
        source = b'<html><head></head><body><a class="test" href="index.html?phase=simulation">Practice</a></body></html>'
        served = b"<html><head><!-- Hosting comment --></head><body><a href='/?phase=simulation' class='test'>Practice</a></body></html>"
        self.assertEqual(deploy.ServedHTML(source).nodes, deploy.ServedHTML(served).nodes)

    def test_changed_question_text_is_rejected(self):
        source = b'<p>Der Kurs beginnt erst am Montag.</p>'
        changed = b'<p>Der Kurs beginnt schon am Montag.</p>'
        self.assertNotEqual(deploy.ServedHTML(source).nodes, deploy.ServedHTML(changed).nodes)

    def test_changed_script_url_is_rejected(self):
        source = b'<script src="assets/preparation.abc123.js"></script>'
        changed = b'<script src="assets/preparation.def456.js"></script>'
        self.assertNotEqual(deploy.ServedHTML(source).nodes, deploy.ServedHTML(changed).nodes)


class DeploymentVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.files = {
            "index.html": b'<html><body><a href="index.html">Practice</a></body></html>',
            "assets/app.css": b'body{color:white}',
            "assets/preparation.js": b'const study=true;',
            "assets/simulation.js": b'const simulation=true;',
            "resources/listening.m4a": b'audio-content',
        }
        for name, content in self.files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        self.report = self.root / "report.json"
        self.report.write_text(json.dumps({
            "styles": "assets/app.css", "preparation": "assets/preparation.js",
            "simulation": "assets/simulation.js",
            "media": {"original.m4a": "resources/listening.m4a"},
        }))
        self.remote_files = [{"path": "/" + name, "sha": hashlib.sha1(content).hexdigest()}
                             for name, content in self.files.items()]
        for target, value in [("OUTPUT", self.root), ("REPORT", self.report)]:
            patcher = patch.object(deploy, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch.dict(os.environ, {"NETLIFY_AUTH_TOKEN": "test-token", "GITHUB_STEP_SUMMARY": ""})
        patcher.start()
        self.addCleanup(patcher.stop)

    def api(self, path):
        if path == "/deploys/test-deploy/files":
            return self.remote_files
        if path == "/deploys/test-deploy":
            return {"site_id": deploy.SITE_ID, "state": "ready", "deploy_ssl_url": "https://preview.example"}
        if path == "/sites/" + deploy.SITE_ID:
            return {"published_deploy": {"id": "test-deploy"}}
        raise AssertionError(f"Unexpected API request: {path}")

    def fetch(self, url, token=""):
        path = unquote(urlsplit(url).path)
        name = path.split("/files/", 1)[1] if "/files/" in path else path.lstrip("/")
        return self.files[name]

    def verify(self, production):
        with patch.object(deploy, "api", side_effect=self.api), patch.object(deploy, "fetch", side_effect=self.fetch):
            return deploy.verify({"deploy_id": "test-deploy", "deploy_url": "https://preview.example"}, production)

    def test_production_reports_file_count(self):
        output = io.StringIO()
        with redirect_stdout(output):
            url = self.verify(production=True)
        self.assertEqual(url, deploy.SITE_URL)
        self.assertIn("Verified 5 deployed files.", output.getvalue())

    def test_missing_audio_is_rejected(self):
        self.remote_files = [item for item in self.remote_files if not item["path"].endswith(".m4a")]
        with self.assertRaisesRegex(ValueError, "Uploaded file differs.*listening.m4a"):
            self.verify(production=False)

    def test_changed_audio_is_rejected(self):
        self.remote_files[-1]["sha"] = hashlib.sha1(b'wrong recording').hexdigest()
        with self.assertRaisesRegex(ValueError, "Uploaded file differs.*listening.m4a"):
            self.verify(production=False)


if __name__ == "__main__":
    unittest.main()
