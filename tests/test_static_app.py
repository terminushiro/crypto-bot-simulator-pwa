from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class StaticAppTests(unittest.TestCase):
    def test_manifest_references_existing_icons_and_entrypoint(self) -> None:
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))

        start_url = manifest["start_url"].removeprefix("./")
        self.assertTrue((ROOT / start_url).is_file())
        self.assertEqual(manifest["display"], "standalone")
        self.assertEqual(manifest["lang"], "ja")
        for icon in manifest["icons"]:
            self.assertTrue((ROOT / icon["src"]).is_file(), icon["src"])

    def test_html_references_manifest_and_service_worker(self) -> None:
        html = (ROOT / "strategy_mobile.html").read_text(encoding="utf-8")

        self.assertIn('rel="manifest" href="manifest.json"', html)
        self.assertIn("navigator.serviceWorker.register('sw.js')", html)
        self.assertIn("localStorage", html)
        self.assertNotRegex(
            html,
            re.compile(
                r"(?:sk-[A-Za-z0-9_-]{20,}|"
                r"gh[pousr]_[A-Za-z0-9_]{20,}|"
                r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)"
            ),
        )

    def test_service_worker_precaches_complete_local_shell(self) -> None:
        worker = (ROOT / "sw.js").read_text(encoding="utf-8")

        expected = {
            "./",
            "./index.html",
            "./strategy_mobile.html",
            "./manifest.json",
            "./icon-192.png",
            "./icon-512.png",
        }
        app_shell_match = re.search(
            r"const APP_SHELL = \[(.*?)\];",
            worker,
            flags=re.DOTALL,
        )
        self.assertIsNotNone(app_shell_match)
        app_shell = set(re.findall(r"'([^']+)'", app_shell_match.group(1)))
        self.assertEqual(app_shell, expected)
        self.assertIn("Promise.allSettled", worker)
        self.assertIn("event.request.mode === 'navigate'", worker)

    def test_index_links_to_app(self) -> None:
        index = (ROOT / "index.html").read_text(encoding="utf-8")

        self.assertIn("./strategy_mobile.html", index)


if __name__ == "__main__":
    unittest.main()
