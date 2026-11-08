from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from word_to_mermaid import get_mermaid_js, html_page


class TestHtmlRenderer(unittest.TestCase):
    def setUp(self) -> None:
        self.sample_diagrams = [
            ("Diagram One", "flowchart TD\nA --> B"),
            ("Diagram Two", "sequenceDiagram\nAlice->>Bob: Hello"),
        ]

    def test_default_html_uses_cdn_script(self) -> None:
        html_out = html_page("My Collection", self.sample_diagrams, offline=False)
        self.assertIn("<!doctype html>", html_out)
        self.assertIn("<h1>My Collection</h1>", html_out)
        self.assertIn("<h2>Diagram One</h2>", html_out)
        self.assertIn("<h2>Diagram Two</h2>", html_out)
        self.assertIn("https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs", html_out)
        self.assertIn("mermaid.initialize({ startOnLoad: true });", html_out)

    def test_offline_html_inlines_vendor_asset(self) -> None:
        html_out = html_page("Offline Collection", self.sample_diagrams, offline=True)
        self.assertIn("<!doctype html>", html_out)
        self.assertIn("<script>", html_out)
        self.assertIn("var __esbuild_esm_mermaid_nm;", html_out)
        self.assertNotIn("https://cdn.jsdelivr.net", html_out)
        self.assertIn("mermaid.initialize({ startOnLoad: true });", html_out)

    def test_custom_vendor_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            custom_js = Path(tmp) / "mock_mermaid.js"
            custom_js.write_text("/* mock custom mermaid bundle */", encoding="utf-8")

            loaded = get_mermaid_js(custom_js)
            self.assertEqual(loaded, "/* mock custom mermaid bundle */")

            html_out = html_page("Custom Collection", self.sample_diagrams, offline=True, vendor_path=custom_js)
            self.assertIn("/* mock custom mermaid bundle */", html_out)

    def test_fallback_to_cdn_if_custom_vendor_missing(self) -> None:
        non_existent_path = Path("/non/existent/path/mermaid.js")
        self.assertIsNone(get_mermaid_js(non_existent_path))

        html_out = html_page("Fallback Collection", self.sample_diagrams, offline=True, vendor_path=non_existent_path)
        self.assertIn("https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs", html_out)

    def test_html_escaping_prevents_xss_breakout(self) -> None:
        malicious_diagrams = [
            (
                'Malicious <h2> & <script>alert("title")</script>',
                'flowchart TD\nA["Test </pre><script>alert(\'code\')</script>"] --> B',
            )
        ]
        html_out = html_page('Doc <script>alert("h1")</script>', malicious_diagrams)
        self.assertNotIn('<script>alert("h1")</script>', html_out)
        self.assertNotIn('<script>alert("title")</script>', html_out)
        self.assertNotIn('</pre><script>alert(\'code\')</script>', html_out)
        self.assertIn("&lt;script&gt;alert(&quot;h1&quot;)&lt;/script&gt;", html_out)
        self.assertIn("&lt;/pre&gt;&lt;script&gt;alert(&#x27;code&#x27;)&lt;/script&gt;", html_out)


if __name__ == "__main__":
    unittest.main()

