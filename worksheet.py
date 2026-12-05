"""Generate a worksheet and, optionally, a portable KiCad project."""

import json
from math import isfinite
from uuid import uuid4

from eskd_layout import PAPER, DrawingSheet, Settings, number


MAX_SCHEMATIC_SIDE = 3048
MAX_PCB_SIDE = 1219.2
DRAWING_PRESETS = {"drawing-pcb": "Printed circuit board", "drawing-enclosure": "Enclosure assembly drawing"}
TEXT_PRESETS = {"text-note": "Explanatory note", "text-test": "Test program and procedure",
                "text-calculation": "Calculation", "text-instructions": "Instructions", "text-table": "Table"}
TABLE_FORMS = {"spec-auto": ("text", "spec"), "spec-first": ("text-first", "spec"),
               "spec-next": ("text-next", "spec"), "parts-auto": ("text", "parts"),
               "parts-first": ("text-first", "parts"), "parts-next": ("text-next", "parts"),
               "parts-zones": ("text", "parts-zones"), "change-record": ("text-next", "change-record"),
               "register-specifications": ("text", "register-specifications"),
               "register-references": ("text", "register-references"),
               "register-approvals": ("text", "register-approvals")}
TABLE_PAPER = {name: ("A3", "landscape") if name in {"register-specifications", "register-approvals"}
               else ("A4", "portrait") for name in TABLE_FORMS}
OUTLINE_ONLY = '''(kicad_wks (version 20231118) (generator eskd_sheet)
  (setup (textsize 2.5 2.5) (linewidth 0.25) (textlinewidth 0.25)
    (left_margin 0) (right_margin 0) (top_margin 0) (bottom_margin 0))
  (rect (start 0 0 lbcorner) (end 0 0 rtcorner) (linewidth 0.25) (name "Внешняя рамка формата"))
)
'''


def standard_fields(form):
    if form.startswith("drawing"):
        fields = {"outer", "zones", "33", "35"}
        return fields if form == "drawing-next" else fields | {"24", "25", "27", "28", "29", "30"}
    if form.startswith("spds-"):
        fields = {"outer"}
        if form != "spds-6":
            fields.add("spds27")
        if form in {"spds-3", "spds-5"}:
            fields.add("approval")
        return fields
    if form.startswith("text") and form != "text-next":
        return {"outer", "24", "25", "27", "28", "29", "30"}
    return {"outer", "24", "25"}


def build_sheet(options):
    """Return the filename stem, worksheet, page dimensions and project text variables."""
    options = dict(options)
    form = options["form"]
    specification = form in TABLE_FORMS
    document_table = TABLE_FORMS[form][1] if specification else ""
    spds = form.startswith("spds-")
    if options.get("rules") == "standard":
        allowed = standard_fields(form)
        for flag in {"zones", "24", "25", "27", "28", "29", "30", "33", "34", "35", "spds27", "approval"} - allowed:
            options[flag] = False
        options.update(edition="2023", inner=True, top_position="auto", top=form.startswith("drawing"),
                       inventory=form != "frame", footer=form != "frame", footer_inside=False)
        if options["paper"] == "custom":
            raise ValueError("Choose a listed paper format in Standard forms mode.")
        if not spds and options["paper"] == "A4":
            options.update(paper="A4", orientation="portrait")
        if options["paper"] in {"A4", "A5"}:
            options.update(zones=False, **{"33": False})
    if specification:
        options["paper"], options["orientation"] = TABLE_PAPER[form]
    paper = options["paper"]
    if paper == "custom":
        try:
            width, height = (float(options[key].replace(",", ".")) for key in ("width", "height"))
        except ValueError as error:
            raise ValueError("Enter width and height in millimetres.") from error
        if not all(isfinite(side) and 0 < side <= MAX_SCHEMATIC_SIDE for side in (width, height)):
            raise ValueError("Enter page dimensions greater than 0 and at most 3048 mm.")
        format_name = f"{number(width)}x{number(height)}"
        page_label = f"{number(width)}×{number(height)} мм"
    else:
        width, height = PAPER[paper]
        if options["orientation"] == "landscape":
            width, height = height, width
        format_name = paper.lower()
        page_label = paper
    dimensions = (width, height)
    if specification:
        if not options["inner"] or options["top"] or options.get("footer_inside") or any(options[str(key)] for key in (27, 28, 29, 34)):
            raise ValueError("The specification table requires the inner frame and a clear upper drawing area.")
        form = TABLE_FORMS[form][0]
    if form in DRAWING_PRESETS:
        form = "drawing"
    if form in TEXT_PRESETS:
        form = "text"
    graphs = frozenset(key for key in (24, 25, 27, 28, 29, 30, 33, 34, 35) if options.get(str(key)))
    if specification:
        graphs -= {30, 33}
    if spds:
        graphs = frozenset()
    if not form.startswith("drawing"):
        graphs -= {33}
    if form == "frame" or options["edition"] != "2023":
        graphs -= {35}
    if form not in {"drawing", "drawing-first", "drawing-all", "text", "text-first"}:
        graphs -= {30}
    has_content = (options["inner"] or options["inventory"] or options["top"] or options["footer"]
                   or options["zones"] or bool(graphs) or form != "frame")
    if not has_content:
        if not options["outer"]:
            raise ValueError("Choose at least one frame, title block or field.")
        outline = OUTLINE_ONLY.replace("Внешняя рамка формата", "Outer outline") if options.get("english") else OUTLINE_ONLY
        return f"eskd-{format_name}-outline-only", outline, dimensions, {}
    orientation = "landscape" if width > height else "portrait"
    settings = Settings(
        width, height, page_label, edition=options["edition"], profile=form, graphs=graphs,
        cut=options["outer"], inner_frame=options["inner"], inventory_lower=options["inventory"],
        top_identifier=options["top"] and not spds, top_position=options["top_position"],
        zones=options["zones"] and not specification and not spds,
        footer="inside" if options.get("footer_inside") and not spds else "outside" if options["footer"] else "none",
        live=options["export"] == "project", specification=specification,
        spds_extra=spds and form != "spds-6" and options.get("spds27", False),
        spds_approval=spds and form in {"spds-3", "spds-5"} and options.get("approval", False),
        standard_layout=options.get("rules") == "standard",
        document_table=document_table, english=options.get("english", False),
    )
    sheet = DrawingSheet(settings)
    contents = sheet.render()
    return f"eskd-{format_name}-{orientation}-{options['form']}", contents, dimensions, sheet.variables


def save_output(destination, stem, worksheet, dimensions, variables, as_project):
    """Save beside the launcher without overwriting any existing sheet or project."""
    index = 1
    while True:
        name = stem if index == 1 else f"{stem}-{index}"
        path = destination / (name if as_project else f"{name}.kicad_wks")
        try:
            if as_project:
                path.mkdir()
            else:
                stream = path.open("x", encoding="utf-8", newline="\n")
        except FileExistsError:
            index += 1
            continue
        break

    if not as_project:
        try:
            with stream:
                stream.write(worksheet)
        except OSError:
            path.unlink(missing_ok=True)
            raise
        return path

    width, height = dimensions
    paper = f'(paper "User" {number(width)} {number(height)})'
    titles = DRAWING_PRESETS | TEXT_PRESETS
    title = next((title for preset, title in titles.items() if stem.endswith(preset)), "")
    title_block = f' (title_block (title {json.dumps(title, ensure_ascii=False)}))' if title else ""
    project = {"meta": {"filename": f"{name}.kicad_pro", "version": 1},
               "schematic": {"page_layout_descr_file": f"{name}.kicad_wks"},
               "text_variables": variables}
    files = {
        f"{name}.kicad_wks": worksheet,
        f"{name}.kicad_sch": ('(kicad_sch (version 20250114) (generator eeschema)\n'
                             f'  (uuid "{uuid4()}") {paper}{title_block}\n'
                             '  (lib_symbols) (sheet_instances (path "/" (page "1"))))\n'),
    }
    if max(dimensions) <= MAX_PCB_SIDE:
        project["pcbnew"] = {"page_layout_descr_file": f"{name}.kicad_wks"}
        files[f"{name}.kicad_pcb"] = ('(kicad_pcb (version 20241229) (generator pcbnew)\n'
                                      f'  (general (thickness 1.6)) {paper}{title_block}\n'
                                      '  (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (44 "Edge.Cuts" user))\n'
                                      '  (setup (pad_to_mask_clearance 0)))\n')
    project_name = f"{name}.kicad_pro"
    files[project_name] = json.dumps(project, indent=2) + "\n"
    created = []
    try:
        for filename, text in files.items():
            child = path / filename
            with child.open("x", encoding="utf-8", newline="\n") as stream:
                created.append(child)
                stream.write(text)
    except OSError:
        for child in reversed(created):
            child.unlink(missing_ok=True)
        path.rmdir()
        raise
    return path / project_name
