"""Generate a worksheet and, optionally, a portable KiCad project."""

import json
from math import isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from eskd_layout import DEFAULT_TEXT_SIZES, PAPER, DrawingSheet, Settings, number

GOST_TEXT_HEIGHTS = (1.8, 2.5, 3.5, 5, 7, 10, 14, 20, 28, 40)
FONTS = {
    "gost-a": ("OpenGost Type A TT", False, 1 / 14),
    "gost-a-italic": ("OpenGost Type A TT", True, 1 / 14),
    "gost-b": ("OpenGost Type B TT", False, 0.1),
    "gost-b-italic": ("OpenGost Type B TT", True, 0.1),
    "kicad": ("", True, 0.1),
}


MIN_CUSTOM_SIDE = 25.4
MAX_SCHEMATIC_SIDE = 3048
MAX_PCB_SIDE = 1219.2
DRAWING_PRESETS = {"drawing-pcb": "Печатная плата", "drawing-enclosure": "Сборочный чертёж корпуса"}
TEXT_PRESETS = {"text-note": "Пояснительная записка", "text-test": "Программа и методика испытаний",
                "text-calculation": "Расчёт", "text-instructions": "Инструкция", "text-table": "Таблица"}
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
  (rect (start 0 0 lbcorner) (end 0 0 rtcorner) (linewidth 0.25) (name "Outer sheet outline"))
)
'''


def standard_fields(form):
    if form.startswith("drawing"):
        fields = {"outer", "zones", "33", "35"}
        return fields if form == "drawing-next" else fields | {"24", "25", "27", "28", "29", "30", "34"}
    if form.startswith("spds-"):
        fields = {"outer"}
        if form != "spds-6":
            fields.add("spds27")
        if form in {"spds-3", "spds-5"}:
            fields.add("approval")
        return fields
    if form.startswith("text") and form != "text-next":
        return {"outer", "24", "25", "27", "28", "29", "30", "35"}
    return {"outer", "24", "25", "35"}


def build_sheet(options, *, use_reference_layout=True):
    """Return the filename stem, worksheet, page dimensions and project text variables."""
    options = dict(options)
    form = options["form"]
    specification = form in TABLE_FORMS
    document_table = TABLE_FORMS[form][1] if specification else ""
    spds = form.startswith("spds-")
    rules = options.get("rules")
    edition = options["edition"]
    # The 2006 edition retains the layout of the original construction documents.
    reference = not spds and (
        rules == "reference" or (rules == "standard" and edition == "2006" and use_reference_layout)
    )
    standard = rules == "standard" and not reference
    if reference:
        main_form = TABLE_FORMS[form][0] if specification else form
        first = form not in {"drawing-next", "text-next", "spec-next", "parts-next", "duplex-odd", "duplex-even", "frame"}
        options.update(edition="2006", inner=True, top_position="auto", top=form.startswith("drawing"),
                       zones=False, footer_inside=False, **{"30": False, "35": False})
        options["33"] = options.get("33", False) and options["paper"] not in {"A4", "A5"}
        options["34"] = options.get("34", False) and form.startswith("drawing") and form != "drawing-next"
        options["24"] = options["25"] = first
        if main_form in {"text", "text-first"}:
            options.update({str(key): True for key in (27, 28, 29, 30)})
        elif main_form in {"drawing", "drawing-first", "drawing-all", "drawing-schematic"} or main_form in DRAWING_PRESETS:
            options["30"] = True
        else:
            options.update({str(key): False for key in (27, 28, 29)})
        if options["paper"] == "A4":
            options["orientation"] = "portrait"
        elif options["paper"].startswith("A4x"):
            options["orientation"] = "landscape"
    if standard:
        allowed = standard_fields(form)
        for flag in {"zones", "24", "25", "27", "28", "29", "30", "33", "34", "35", "spds27", "approval"} - allowed:
            options[flag] = False
        options.update(edition="2023" if spds else edition, inner=True, top_position="auto", top=form.startswith("drawing"),
                       inventory=form != "frame", footer=form != "frame", footer_inside=False)
        if options["paper"] == "custom":
            raise ValueError("Choose a listed paper format in GOST mode.")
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
        if not all(isfinite(side) and MIN_CUSTOM_SIDE <= side <= MAX_SCHEMATIC_SIDE for side in (width, height)):
            raise ValueError("Enter page dimensions from 25.4 to 3048 mm.")
        format_name = f"{number(width)}x{number(height)}"
        page_label = f"{number(width)}×{number(height)} мм"
    else:
        width, height = PAPER[paper]
        if options["orientation"] == "landscape":
            width, height = height, width
        format_name = paper.lower()
        page_label = paper
    dimensions = (width, height)
    if form == "outline":
        return f"eskd-{format_name}-outline-only", OUTLINE_ONLY, dimensions, {}
    if specification:
        if not options["inner"] or options["top"] or options.get("footer_inside") or (
                not reference and any(options[str(key)] for key in (27, 28, 29, 34))):
            raise ValueError("The specification table requires the inner frame and a clear upper drawing area.")
        form = TABLE_FORMS[form][0]
    if form in DRAWING_PRESETS:
        form = "drawing"
    elif form == "drawing-schematic":
        form = "drawing-first"
    if form in TEXT_PRESETS:
        form = "text"
    graphs = frozenset(key for key in (24, 25, 27, 28, 29, 30, 33, 34, 35) if options.get(str(key)))
    if specification:
        graphs -= {33} if reference else {30, 33}
        if reference and document_table != "spec":
            graphs -= {27, 28, 29, 30}
    if spds:
        graphs = frozenset()
    if not form.startswith("drawing"):
        graphs -= {33}
    if form == "frame" or options["edition"] != "2023":
        graphs -= {35}
    if form not in {"drawing", "drawing-first", "drawing-all", "text", "text-first"}:
        graphs -= {30}
    pcad_e3 = reference and paper == "A1" and form == "drawing-first" and (
        options["form"] == "drawing-schematic" or options.get("pcad_e3", False)
    )
    if pcad_e3:
        graphs |= {27, 28, 29}
    has_content = (options["inner"] or options["inventory"] or options["top"] or options["footer"]
                   or options["zones"] or bool(graphs) or form != "frame")
    if not has_content:
        if not options["outer"]:
            raise ValueError("Choose at least one frame, title block or field.")
        return f"eskd-{format_name}-outline-only", OUTLINE_ONLY, dimensions, {}
    orientation = "landscape" if width > height else "portrait"
    font_style = options.get("font_style", "auto")
    if font_style == "auto":
        font_style = "gost-b-italic" if rules == "standard" else "kicad"
    text_sizes = tuple(map(float, options.get("text_sizes", DEFAULT_TEXT_SIZES)))
    if len(text_sizes) != len(DEFAULT_TEXT_SIZES) or any(size not in GOST_TEXT_HEIGHTS for size in text_sizes):
        raise ValueError("Choose text heights from the listed sizes.")
    font, italic, stroke_ratio = FONTS[font_style]
    settings = Settings(
        width, height, page_label, edition=options["edition"], profile=form, graphs=graphs,
        cut=options["outer"], inner_frame=options["inner"], inventory_lower=options["inventory"],
        top_identifier=options["top"] and not spds, top_position=options["top_position"],
        zones=options["zones"] and not specification and not spds,
        footer="inside" if options.get("footer_inside") and not spds else "outside" if options["footer"] else "none",
        live=options["export"] in {"attach", "project"}, specification=specification,
        font=font, italic=italic, stroke_ratio=stroke_ratio, text_sizes=text_sizes,
        spds_extra=spds and form != "spds-6" and options.get("spds27", False),
        spds_approval=spds and form in {"spds-3", "spds-5"} and options.get("approval", False),
        standard_layout=standard,
        document_table=document_table, reference_layout=reference,
        pcad_e3=pcad_e3, wrap_title=options.get("wrap_title", True),
    )
    sheet = DrawingSheet(settings)
    contents = sheet.render()
    return f"eskd-{format_name}-{orientation}-{options['form']}", contents, dimensions, sheet.variables


def attach_sheet(drawing, stem, worksheet, variables):
    """Install the worksheet and its editable fields in an existing KiCad project."""
    section = {".kicad_sch": "schematic", ".kicad_pcb": "pcbnew"}.get(drawing.suffix.lower())
    project_path = drawing.with_suffix(".kicad_pro")
    if not section or not drawing.is_file() or not project_path.is_file():
        raise ValueError("Select a schematic or board with a matching .kicad_pro project.")
    original = project_path.read_bytes()
    try:
        project = json.loads(original)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("The selected .kicad_pro file has an invalid project structure.") from error
    if isinstance(project, dict):
        section_settings = project.setdefault(section, {})
        project_variables = project.get("text_variables", {})
    else:
        section_settings = project_variables = None
    if not all(isinstance(value, dict) for value in (section_settings, project_variables)):
        raise ValueError("The selected .kicad_pro file has an invalid project structure.")
    project["text_variables"] = variables | project_variables
    sheet_path = save_output(drawing.parent, stem, worksheet, (), {}, False)
    temporary_path = None
    try:
        section_settings["page_layout_descr_file"] = sheet_path.name
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", delete=False,
                                dir=drawing.parent, prefix=f".{project_path.name}.") as stream:
            temporary_path = Path(stream.name)
            json.dump(project, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        if project_path.read_bytes() != original:
            raise ValueError("The KiCad project changed while the worksheet was being attached. Try again.")
        temporary_path.replace(project_path)
    except (OSError, ValueError):
        sheet_path.unlink(missing_ok=True)
        raise
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return sheet_path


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
            pass
        except PermissionError:
            # Opening a directory with exclusive creation raises EACCES on Windows.
            if not path.is_dir():
                raise
        else:
            break
        index += 1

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
