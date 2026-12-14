import json
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from eskd_layout import SCHEMATIC_WORD, DrawingSheet, Settings, title_expression
from worksheet import build_sheet, save_output


class TitleTests(unittest.TestCase):
    def test_title_binding(self):
        for profile in ("drawing-first", "text-first"):
            for live in (True, False):
                with self.subTest(profile=profile, live=live):
                    sheet = DrawingSheet(Settings(210, 297, "A4", profile=profile, live=live))
                    output = sheet.render()
                    self.assertIn(json.dumps(title_expression(), ensure_ascii=False), output)
                    self.assertIn('(maxlen 67) (maxheight 23) (name "G1 ', output)
                    self.assertNotIn("ESKD_G1", sheet.variables)
                    self.assertIn('(tbtext "${COMMENT1}"', output)

    def test_plain_and_absent_titles(self):
        options = {"form": "drawing", "rules": "standard", "edition": "2006", "paper": "A4",
                   "orientation": "portrait", "export": "sheet", "inventory": True, "outer": False, "footer": True}
        _, plain, _, _ = build_sheet(options | {"wrap_title": False})
        self.assertIn('(tbtext "${TITLE}"', plain)
        _, later, _, _ = build_sheet(options | {"form": "drawing-next"})
        self.assertNotIn("${TITLE}", later)
        _, repeated, _, _ = build_sheet(options | {"form": "drawing-all"})
        self.assertIn('(tbtext "" (pos 85 27.5 rbcorner)', repeated)

    @unittest.skipUnless(shutil.which("kicad-cli"), "KiCad 10 CLI required for rendered text")
    def test_kicad_reflows_page_settings(self):
        # Exercise the Russian title block keyword as well as plain English titles.
        keyword = SCHEMATIC_WORD
        cases = [
            ("", []),
            ("Module A", ["Module A"]),
            ("Sample circuit board layout", ["Sample circuit", "board layout"]),
            ("Example module assembly with two indicator lights",
             ["Example module assembly", "with two", "indicator lights"]),
            (f"Module A. {keyword} A 01", ["Module A.", f"{keyword} A", "01"]),
            (f"Example module with two channels. {keyword} B 02",
             ["Example module with", "two channels.", f"{keyword} B", "02"]),
            (r"First\nsecond line with manual spacing", ["First", "second line with manual spacing"]),
        ]
        with TemporaryDirectory() as temp:
            root = Path(temp)
            sheet = DrawingSheet(Settings(210, 297, "A4", profile="drawing-first", live=True,
                                          font="OpenGost Type B TT"))
            project = save_output(root, "title", sheet.render(), (210, 297), sheet.variables, True)
            schematic = project.with_suffix(".kicad_sch")
            source = schematic.read_text(encoding="utf-8")
            for title, expected in cases:
                with self.subTest(title=title):
                    block = f"(title_block (title {json.dumps(title, ensure_ascii=False)}))"
                    schematic.write_text(source.replace("(lib_symbols)", block + " (lib_symbols)"), encoding="utf-8")
                    subprocess.run(["kicad-cli", "sch", "export", "svg", "-o", str(root), str(schematic)],
                                   check=True, capture_output=True)
                    svg = ElementTree.parse(root / "title.svg")
                    lines = [node.text for node in svg.iterfind(".//{*}text")
                             if node.text and 85 < float(node.get("x")) < 155 and 252 < float(node.get("y")) < 277]
                    self.assertEqual(lines, expected)
