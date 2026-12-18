"""End-to-end builds. They need a Racket with `sciencelogo`, named by the
SCIENCELOGO_DOCUMENTER_RACKET environment variable (the `bin` folder)."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from sciencelogo_documenter.build import BuildError, build

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "examples" / "pendulum" / "workflow.rkt"


@unittest.skipUnless(os.environ.get("SCIENCELOGO_DOCUMENTER_RACKET"), "needs SCIENCELOGO_DOCUMENTER_RACKET")
class BuildTest(unittest.TestCase):
    def test_example_builds_a_site_with_the_booklet(self):
        out = Path(tempfile.mkdtemp())
        site = build(EXAMPLE, out)
        self.assertEqual(site, out / "site")
        self.assertTrue((site / "index.html").is_file())
        self.assertTrue((site / "stages" / "observe.html").is_file())
        self.assertEqual((site / "booklet.pdf").read_bytes()[:5], b"%PDF-")
        if shutil.which("pdftotext"):
            pages = subprocess.check_output(
                ["pdftotext", str(site / "booklet.pdf"), "-"], text=True
            ).split("\f")
            title = " ".join(pages[0].split())
            self.assertIn("Method described by Riccardo Boero", title)
            self.assertIn("ORCID 0000-0002-7468-9096", title)
            self.assertIn("Wrote the ScienceLogo description of the pendulum experiment.", title)
            self.assertNotIn("Riccardo Boero", " ".join(pages[1:]))
        for page in site.rglob("*.html"):
            text = page.read_text()
            self.assertNotIn(str(ROOT), text)
            self.assertNotIn(".rkt", text)

    def test_authors_keep_declaration_order_and_optional_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry = Path(tmp) / "workflow.rkt"
            entry.write_text(
                '#lang sciencelogo\nworkflow "Two authors"\n'
                'author [name = "Zoë Lee" orcid = "0000-0000-0000-0001"\n'
                '  affiliation = "A & B" contribution = "Compared x < y."]\n'
                'author [name = "Ari Li"]\n'
                'stage Compare about "Compare two values."\n'
            )
            site = build(entry, Path(tmp) / "out")
            html = (site / "index.html").read_text()
            self.assertEqual(html.count("Method described by"), 1)
            self.assertLess(html.index("Zoë Lee"), html.index("Ari Li"))
            self.assertIn("A &amp; B", html)
            self.assertIn("ORCID 0000-0000-0000-0001", html)
            self.assertIn("Compared x &lt; y.", html)
            self.assertIn("<li><strong>Ari Li</strong></li>", html)

    def test_an_invalid_workflow_stops_the_build(self):
        folder = Path(tempfile.mkdtemp())
        subprocess.run(["git", "init", "-q"], cwd=folder, check=True)
        entry = folder / "workflow.rkt"
        entry.write_text("#lang sciencelogo\nstage Broken by nobody from state []\nend stage with state []\n")
        out = folder / "out"
        with self.assertRaises(BuildError) as error:
            build(entry, out)
        self.assertIn("unknown performer nobody", str(error.exception))
        self.assertFalse(out.exists())

    def test_a_workflow_outside_git_builds(self):
        folder = Path(tempfile.mkdtemp())
        (folder / "stage.rkt").write_text('#lang sciencelogo\nstage Only about "The only stage."\n')
        entry = folder / "workflow.rkt"
        entry.write_text('#lang sciencelogo\nworkflow "Outside Git"\ninclude "stage.rkt"\n')
        site = build(entry, folder / "out")
        self.assertTrue((site / "stages" / "only.html").is_file())
        self.assertNotIn("Method described by", (site / "index.html").read_text())


if __name__ == "__main__":
    unittest.main()
