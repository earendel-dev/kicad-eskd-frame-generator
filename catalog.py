"""Create Russian drawing sheets and English KiCad project-template descriptions."""

import sys
from html import escape
from pathlib import Path

from app import CHECKBOXES
from worksheet import build_sheet, save_output


def create_catalog(root):
    worksheets = root / "drawing-sheets"
    templates = root / "project-templates"
    worksheets.mkdir(parents=True)
    templates.mkdir()
    base = {key: False for key, _ in CHECKBOXES}
    base.update(top_position="auto", rules="standard", outer=True)

    def add(name, title, form, edition, paper="A4", orientation="portrait", *, reference=False, **fields):
        options = base | {
            "form": form, "edition": edition, "paper": paper, "orientation": orientation,
            "inventory": True, "footer": True, "35": edition == "2023",
        } | fields
        _, worksheet, size, _ = build_sheet(options | {"export": "sheet"}, use_reference_layout=reference)
        (worksheets / f"{name}.kicad_wks").write_text(worksheet, encoding="utf-8")
        _, worksheet, size, variables = build_sheet(options | {"export": "project"}, use_reference_layout=reference)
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

    heading = "| File or template | Purpose | Page size |\n| --- | --- | --- |\n"
    references = [
        add("gost-2006-a1-schematic", "Electrical schematic, form 1", "drawing-schematic",
            "2006", "A1", "landscape", reference=True, outer=False),
        add("gost-2006-a1-drawing", "Drawing, form 1, reference and first-application fields at the top", "drawing-first",
            "2006", "A1", "landscape", reference=True, outer=False),
    ]
    sections = []
    for edition, standard in (("2006", "GOST 2.104-2006"), ("2023", "GOST R 2.104-2023")):
        entries = list(references) if edition == "2006" else []
        for paper in ("A4", "A3", "A2", "A1", "A0"):
            orientations = ("portrait",) if paper == "A4" else ("portrait", "landscape")
            for orientation in orientations:
                prefix = f"gost-{edition}-{paper.lower()}-{orientation}"
                for form, description in (
                    ("drawing", "Drawing sheets, forms 1 and 2a"),
                    ("drawing-first", "First drawing sheet, form 1"),
                    ("drawing-next", "Later drawing sheet, form 2a"),
                ):
                    entries.append(add(f"{prefix}-{form}", description, form, edition, paper, orientation))
        for form, description in (
            ("drawing-all", "Form 1 on every drawing sheet"),
            ("text", "Text sheets, forms 2 and 2a"),
            ("text-first", "First text sheet, form 2"),
            ("text-next", "Later text sheet, form 2a"),
            ("duplex-odd", "Odd duplex page, form 2b"),
            ("duplex-even", "Even duplex page, form 2b"),
        ):
            entries.append(add(f"gost-{edition}-a4-{form}", description, form, edition))
        approval = {str(graph): True for graph in (24, 25, 27, 28, 29, 30)}
        for form, description in (
            ("drawing-first", "First drawing sheet with customer fields, form 1"),
            ("text-first", "First text sheet with customer fields, form 2"),
        ):
            entries.append(add(f"gost-{edition}-a4-{form}-approval", description, form, edition, **approval))
        sections.append((standard, entries))

    listing = "\n\n".join(f"## {name}\n\n{heading}" + "\n".join(entries) for name, entries in sections) + "\n"
    (worksheets / "README.md").write_text(
        "# Drawing sheets\n\nOpen **File → Page Settings**, set the page size listed below, and select a worksheet "
        "under **Drawing Sheet** to replace the built-in frame.\n\nIf a frame is already drawn as graphics, "
        "use `a4-outline-only.kicad_wks` to add just the A4 paper outline. "
        "Clear **Print drawing sheet** or **Plot drawing sheet** to omit the worksheet completely from output.\n\n"
        + listing, encoding="utf-8")
    (templates / "README.md").write_text("# KiCad project templates\n\nCopy the template directories to `KICAD_USER_TEMPLATE_DIR`. "
                                         "In KiCad select **File → New Project from Template → User Templates**.\n\n"
                                         + listing, encoding="utf-8")
    return sum(len(entries) for _, entries in sections)


if __name__ == "__main__":
    print(f"Generated {create_catalog(Path(sys.argv[1]))} template pairs.")
