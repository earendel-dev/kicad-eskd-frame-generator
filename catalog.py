"""Create Russian drawing sheets and English KiCad project-template descriptions."""

from html import escape
from pathlib import Path
import sys

from app import CHECKBOXES
from worksheet import build_sheet, save_output


def create_catalog(root):
    worksheets = root / "drawing-sheets"
    templates = root / "project-templates"
    worksheets.mkdir(parents=True)
    templates.mkdir()
    base = {key: False for key, _ in CHECKBOXES}
    base.update(edition="2023", top_position="auto", rules="standard", outer=True)

    def add(name, title, form, paper="A4", orientation="portrait", **fields):
        options = base | {"form": form, "paper": paper, "orientation": orientation} | fields
        _, worksheet, size, _ = build_sheet(options | {"export": "sheet"})
        (worksheets / f"{name}.kicad_wks").write_text(worksheet, encoding="utf-8")
        _, worksheet, size, variables = build_sheet(options | {"export": "project"})
        project = save_output(templates, name, worksheet, size, variables, True)
        local_sheet = project.with_suffix(".kicad_wks")
        local_sheet.rename(project.parent / "frame.kicad_wks")
        project.write_text(project.read_text(encoding="utf-8").replace(local_sheet.name, "frame.kicad_wks"), encoding="utf-8")
        meta = project.parent / "meta"
        meta.mkdir()
        dimensions = f"{size[0]:g} x {size[1]:g} mm"
        (meta / "info.html").write_text(
            f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{escape(title)}</title>'
            f'<body><h1>{escape(title)}</h1><p>{dimensions}.</p></body></html>\n', encoding="utf-8")
        return f"| `{name}` | {title} | {dimensions} |"

    entries = []
    for paper in ("A4", "A3", "A2", "A1", "A0"):
        for orientation in (("portrait",) if paper == "A4" else ("portrait", "landscape")):
            prefix = f"{paper.lower()}-{orientation}"
            entries.append(add(f"{prefix}-drawing", "Drawing: first and later sheets", "drawing", paper, orientation))
            if paper in {"A4", "A3"}:
                entries.append(add(f"{prefix}-first-application", "Drawing with reference number and first application",
                                   "drawing", paper, orientation, **{"24": True, "25": True}))
            if paper != "A4":
                entries.append(add(f"{prefix}-zoned", "Drawing with coordinate zones", "drawing", paper, orientation,
                                   zones=True, **{"33": True}))
    entries.extend([
        add("a4-pcb", "Printed circuit board", "drawing-pcb"),
        add("a4-enclosure", "Enclosure assembly drawing", "drawing-enclosure"),
        add("a4-customer-approval", "Drawing with customer approval fields", "drawing", **{str(n): True for n in (24, 25, 27, 28, 29, 30)}),
        add("a4-text-customer-approval", "Text document with customer approval fields", "text", **{str(n): True for n in (27, 28, 29, 30)}),
        add("a4-text", "Text document: first and later sheets", "text"),
        add("a4-text-odd", "Text document: odd duplex sheet", "duplex-odd"),
        add("a4-text-even", "Text document: even duplex sheet", "duplex-even"),
        add("a4-specification", "Specification: first and later sheets", "spec-auto"),
        add("a4-list-of-elements", "List of elements", "parts-auto"),
        add("a4-list-of-elements-zoned", "List of elements with zones", "parts-zones"),
        add("a4-change-record", "Change record", "change-record"),
        add("a3-register-specifications", "Register of specifications", "register-specifications"),
        add("a4-register-references", "List of referenced documents", "register-references"),
        add("a3-register-approvals", "Purchased-part approval register", "register-approvals"),
        add("a4-explanatory-note", "Explanatory note", "text-note"),
        add("a4-test-program", "Test program and procedure", "text-test"),
        add("a4-calculation", "Calculation", "text-calculation"),
        add("a4-instructions", "Instructions", "text-instructions"),
        add("a4-inner-frame", "A4 inner frame", "frame", outer=False),
        add("a4-outline-only", "Outer format outline", "frame", rules="free"),
    ])
    for form in (3, 4, 5, 6):
        entries.append(add(f"a4-spds-form-{form}", f"SPDS title block form {form}", f"spds-{form}"))
    entries.append(add("a4-spds-form-3-approval", "SPDS form 3 with side approval table", "spds-3", approval=True))
    entries.append(add("a4-landscape-spds-form-3-approval", "SPDS form 3 with top binding and approval table",
                       "spds-3", orientation="landscape", approval=True))
    heading = "| File or template | Purpose | Page size |\n| --- | --- | --- |\n"
    listing = heading + "\n".join(entries) + "\n"
    (worksheets / "README.md").write_text(
        "# Drawing sheets\n\nOpen **File → Page Settings**, set the page size listed below, and select a worksheet "
        "under **Drawing Sheet** to replace the built-in frame.\n\nIf a frame is already drawn as graphics, "
        "use `a4-outline-only.kicad_wks` to add just the A4 paper outline. "
        "Clear **Print drawing sheet** or **Plot drawing sheet** to omit the worksheet completely from output.\n\n"
        + listing, encoding="utf-8")
    (templates / "README.md").write_text("# KiCad project templates\n\nCopy the template directories to `KICAD_USER_TEMPLATE_DIR`. "
                                         "In KiCad select **File → New Project from Template → User Templates**.\n\n"
                                         + listing, encoding="utf-8")
    return len(entries)


if __name__ == "__main__":
    print(f"Generated {create_catalog(Path(sys.argv[1]))} template pairs.")
