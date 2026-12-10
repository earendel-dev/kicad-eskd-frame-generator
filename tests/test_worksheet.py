import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from worksheet import OUTLINE_ONLY, attach_sheet, build_sheet, save_output


class WorksheetTests(unittest.TestCase):
    def test_custom_size_limits(self):
        options = {
            "form": "outline", "rules": "free", "edition": "2006",
            "paper": "custom", "width": "25,4", "height": "3048",
        }
        _, _, size, _ = build_sheet(options)
        self.assertEqual(size, (25.4, 3048))
        for invalid in ("", "\u043e\u0448\u0438\u0431\u043a\u0430", "NaN", "inf", "-1", "25.39", "3048.1", "1e-30"):
            with self.subTest(height=invalid), self.assertRaises(ValueError):
                build_sheet(options | {"height": invalid})

    def test_save_skips_an_existing_folder_and_file(self):
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "frame.kicad_wks").mkdir()
            previous = directory / "frame-2.kicad_wks"
            previous.write_text("original", encoding="utf-8")
            saved = save_output(directory, "frame", OUTLINE_ONLY, (210, 297), {}, False)
            self.assertEqual(saved.name, "frame-3.kicad_wks")
            self.assertEqual(saved.read_text(encoding="utf-8"), OUTLINE_ONLY)
            self.assertEqual(previous.read_text(encoding="utf-8"), "original")

    def test_malformed_project_cannot_leave_an_orphan_worksheet(self):
        invalid_projects = (
            b"{", b"null", b"false", b"[]", b"123", b'"text"', b"\xff",
            b'{"text_variables":null}', b'{"text_variables":[]}',
            b'{"schematic":null}', b'{"schematic":[]}', b'{"schematic":"text"}',
        )
        with TemporaryDirectory() as temp:
            drawing = Path(temp) / "Project.kicad_sch"
            drawing.write_text("(kicad_sch)", encoding="utf-8")
            project = drawing.with_suffix(".kicad_pro")
            for content in invalid_projects:
                with self.subTest(content=content):
                    project.write_bytes(content)
                    with self.assertRaisesRegex(ValueError, "invalid project structure"):
                        attach_sheet(drawing, "frame", OUTLINE_ONLY, {})
                    self.assertEqual(project.read_bytes(), content)
                    self.assertEqual(set(drawing.parent.iterdir()), {drawing, project})

    def test_attach_preserves_existing_fields_and_design(self):
        with TemporaryDirectory() as temp:
            drawing = Path(temp) / "\u041f\u0440\u043e\u0435\u043a\u0442 \u0441 \u043f\u0440\u043e\u0431\u0435\u043b\u043e\u043c.kicad_pcb"
            design = b"(kicad_pcb)"
            drawing.write_bytes(design)
            project = drawing.with_suffix(".kicad_pro")
            data = {
                "schematic": {"page_layout_descr_file": "schematic.kicad_wks"},
                "pcbnew": {"other_setting": True},
                "text_variables": {"ESKD_G25": "\u041f\u0420.25", "other": "kept"},
            }
            project.write_text(json.dumps(data), encoding="utf-8-sig")
            saved = attach_sheet(drawing, "frame", OUTLINE_ONLY, {"ESKD_G25": "", "ESKD_G31": ""})
            self.assertEqual(drawing.read_bytes(), design)
            self.assertEqual(json.loads(project.read_bytes()), data | {
                "pcbnew": {"other_setting": True, "page_layout_descr_file": saved.name},
                "text_variables": data["text_variables"] | {"ESKD_G31": ""},
            })

    def test_attach_rolls_back_the_new_worksheet_after_external_change(self):
        with TemporaryDirectory() as temp:
            drawing = Path(temp) / "Project.kicad_sch"
            drawing.touch()
            project = drawing.with_suffix(".kicad_pro")
            project.write_bytes(b"{}")
            original_read = Path.read_bytes

            def read_after_external_edit(path):
                if path == project and list(path.parent.glob("frame*.kicad_wks")):
                    project.write_bytes(b'{"external":true}')
                return original_read(path)

            with (patch.object(Path, "read_bytes", read_after_external_edit),
                  self.assertRaisesRegex(ValueError, "changed while")):
                attach_sheet(drawing, "frame", OUTLINE_ONLY, {})
            self.assertEqual(project.read_bytes(), b'{"external":true}')
            self.assertEqual(set(drawing.parent.iterdir()), {drawing, project})

    def test_failed_project_install_leaves_previous_files_intact(self):
        with TemporaryDirectory() as temp:
            drawing = Path(temp) / "Project.kicad_sch"
            drawing.touch()
            project = drawing.with_suffix(".kicad_pro")
            before = b'{"schematic":{"page_layout_descr_file":"previous.kicad_wks"}}'
            project.write_bytes(before)
            previous = drawing.parent / "previous.kicad_wks"
            previous.write_text("old layout", encoding="utf-8")
            with (patch.object(Path, "replace", side_effect=PermissionError("simulated file lock")),
                  self.assertRaises(PermissionError)):
                attach_sheet(drawing, "frame", OUTLINE_ONLY, {})
            self.assertEqual(project.read_bytes(), before)
            self.assertEqual(previous.read_text(encoding="utf-8"), "old layout")
            self.assertEqual(set(drawing.parent.iterdir()), {drawing, project, previous})


if __name__ == "__main__":
    unittest.main()
