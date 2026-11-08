from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from word_to_mermaid import convert_one


class TestGoldenMaster(unittest.TestCase):
    def setUp(self) -> None:
        self.repo_root = Path(__file__).resolve().parents[1]
        self.input_docx = self.repo_root / "literature_review_mermaid_branching_demo.docx"
        self.ref_dir = self.repo_root / "output" / "mermaid" / "literature_review_mermaid_branching_demo"

        self.assertTrue(self.input_docx.is_file(), f"Missing input fixture: {self.input_docx}")
        self.assertTrue(self.ref_dir.is_dir(), f"Missing reference directory: {self.ref_dir}")

    def test_default_conversion_matches_tracked_reference_outputs_byte_for_byte(self) -> None:
        """Verify that default conversion mode produces 100% byte-for-byte identical output to tracked files."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_out = Path(tmp)
            convert_one(self.input_docx, tmp_out, make_html=True, overwrite=True)

            gen_dir = tmp_out / "literature_review_mermaid_branching_demo"
            self.assertTrue(gen_dir.is_dir())

            ref_files = ["branching_literature_review_workflow.mmd", "simple_linear_version.mmd", "index.html"]
            for fname in ref_files:
                ref_path = self.ref_dir / fname
                gen_path = gen_dir / fname
                self.assertTrue(gen_path.is_file(), f"Generated file missing: {fname}")

                ref_bytes = ref_path.read_bytes()
                gen_bytes = gen_path.read_bytes()
                self.assertEqual(
                    ref_bytes,
                    gen_bytes,
                    f"Golden master mismatch in {fname}:\nExpected ({len(ref_bytes)} bytes)\nGot ({len(gen_bytes)} bytes)",
                )

    def test_offline_conversion_generates_valid_self_contained_html_and_identical_mmd(self) -> None:
        """Verify that offline mode produces byte-identical .mmd files and self-contained HTML embedding vendor script."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_out = Path(tmp)
            convert_one(self.input_docx, tmp_out, make_html=True, overwrite=True, offline=True)

            gen_dir = tmp_out / "literature_review_mermaid_branching_demo"
            self.assertTrue(gen_dir.is_dir())

            # .mmd files must be byte-for-byte identical to the golden master in offline mode as well
            for fname in ["branching_literature_review_workflow.mmd", "simple_linear_version.mmd"]:
                ref_bytes = (self.ref_dir / fname).read_bytes()
                gen_bytes = (gen_dir / fname).read_bytes()
                self.assertEqual(ref_bytes, gen_bytes, f"MMD file mismatch in offline mode for {fname}")

            # HTML must contain the inlined vendor script and no external CDN import
            html_text = (gen_dir / "index.html").read_text(encoding="utf-8")
            self.assertIn("<script>", html_text)
            self.assertIn("var __esbuild_esm_mermaid_nm;", html_text)
            self.assertNotIn("https://cdn.jsdelivr.net", html_text)
            self.assertIn("mermaid.initialize({ startOnLoad: true });", html_text)


if __name__ == "__main__":
    unittest.main()

