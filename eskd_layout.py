import json
from dataclasses import dataclass, field
from math import ceil

# Nominal dimensions in millimetres, short side first.
PAPER = {
    "A0": (841, 1189), "A1": (594, 841), "A2": (420, 594),
    "A3": (297, 420), "A4": (210, 297), "A5": (148, 210),
    "A0x2": (1189, 1682), "A0x3": (1189, 2523),
    "A1x3": (841, 1783), "A1x4": (841, 2378),
    "A2x3": (594, 1261), "A2x4": (594, 1682), "A2x5": (594, 2102),
    "A3x3": (420, 891), "A3x4": (420, 1189), "A3x5": (420, 1486),
    "A3x6": (420, 1783), "A3x7": (420, 2080),
    "A4x3": (297, 630), "A4x4": (297, 841), "A4x5": (297, 1051),
    "A4x6": (297, 1261), "A4x7": (297, 1471), "A4x8": (297, 1682),
    "A4x9": (297, 1892),
}
PROFILES = {
    "drawing": "1-2a_Drawing_auto",
    "drawing-all": "1-1_Drawing_auto",
    "drawing-first": "1_Drawing",
    "drawing-next": "2a_Drawing",
    "text": "2-2a_Text_auto",
    "text-first": "2_Text",
    "text-next": "2a_Text",
    "duplex-odd": "2b_Odd",
    "duplex-even": "2b_Even",
    "frame": "Frame",
}
LABELS = {
    "H14": "Изм.", "H15": "Лист", "H16": "Ном. докум.", "H17": "Подп.",
    "H18": "Дата", "H33": "Зона", "H4": "Лит.", "H5": "Масса", "H6": "Масштаб",
    "H7": "Лист", "H7_DUPLEX": "Стр.", "H8": "Листов", "H35": "Вер.",
    "H19": "Инв. ном. подл.", "H20": "Подп. и дата", "H21": "Взам. инв. ном.",
    "H22": "Инв. ном. дубл.", "H23": "Подп. и дата", "H24": "Справ. ном.",
    "H25": "Перв. примен.", "H31": "Копировал", "H32": "Формат",
    "ROLE_1": "Разраб.", "ROLE_2": "Пров.", "ROLE_3": "Т. контр.",
    "ROLE_4": "", "ROLE_5": "Н. контр.", "ROLE_6": "Утв.",
}
BUILTIN = {
    "G1": "${TITLE}", "G2": "${COMMENT1}", "G7": "${#}",
    "G8": "${##}", "G9": "${COMPANY}", "G35": "${REVISION}",
}
OPTIONAL = frozenset({24, 25, 27, 28, 29, 30, 33, 34, 35})
CUSTOMER = frozenset({27, 28, 29, 30})
REFERENCE_LABELS = {
    "H16": "Ном. докум.", "H19": "Инв. ном. подл.", "H21": "Взам. инв. ном.",
    "H22": "Инв. ном. дубл.", "H24": "Справ. ном.",
}
SCHEMATIC_WORD = "Схема"
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DEFAULT_TEXT_SIZES = (2.5, 3.5, 5)


@dataclass(frozen=True)
class Settings:
    width: float
    height: float
    paper: str
    edition: str = "2023"
    profile: str = "drawing"
    graphs: frozenset = frozenset()
    values: dict = field(default_factory=dict)
    labels: dict = field(default_factory=dict)
    boxes: list = field(default_factory=list)
    zones: bool = False
    zone_start: int = 1
    footer: str = "outside"
    ink: str = "paper"
    bleed: float = 0
    cut: bool = True
    change_up: int = 0
    change_left: int = 0
    single: bool = False
    live: bool = False
    font: str = ""
    italic: bool = True
    stroke_ratio: float = 0.1
    text_sizes: tuple[float, float, float] = DEFAULT_TEXT_SIZES
    inner_frame: bool = True
    inventory_lower: bool = True
    top_position: str = "auto"
    top_identifier: bool = True
    specification: bool = False
    spds_extra: bool = False
    spds_approval: bool = False
    standard_layout: bool = False
    document_table: str = ""
    reference_layout: bool = False
    pcad_e3: bool = False
    wrap_title: bool = True

    @property
    def current(self):
        return self.edition == "2023"

    @property
    def spds(self):
        return self.profile.startswith("spds-")

    @property
    def even(self):
        return self.profile == "duplex-even"

    @property
    def graphic(self):
        return self.profile.startswith("drawing")

    @property
    def wide(self):
        return self.width > self.height

    @property
    def spds_top_binding(self):
        return self.spds and self.paper == "A4" and self.wide

    @property
    def frame_width(self):
        return self.width - (10 if self.spds_top_binding else 25)

    @property
    def frame_height(self):
        return self.height - (25 if self.spds_top_binding else 10)

    @property
    def paper_size(self):
        return self.width + 2*self.bleed, self.height + 2*self.bleed

    @property
    def top_vertical(self):
        if self.top_position != "auto":
            return self.top_position in {"left", "right"}
        return self.width < self.height and self.paper not in ("A4", "A5")


def number(value):
    return f"{value:.6f}".rstrip("0").rstrip(".") if value else "0"


def quote(value):
    return json.dumps(str(value), ensure_ascii=False)


def title_expression():
    """Build a KiCad 10 expression so edits in Page Settings reflow field 1."""
    title = f"'{BUILTIN['G1']}'"
    newline = r"'\n'"

    def rest(text):
        return f"afterfirst({text},' ')"

    def head(text):
        return f"beforefirst({text},' ')"

    def prefix(text):
        return f"beforelast({text},' ')"

    def last(text):
        return f"afterlast({text},' ')"

    def wrap(text, lines):
        # KiCad exposes word separators but no glyph measurements. Keep up to
        # three words together, balance four as 2+2 and never drop the tail.
        if lines == 1:
            return text
        second = rest(text)
        third = rest(second)
        fourth = rest(third)
        pair = f"{head(text)},' ',{head(second)}"
        two = f"concat({pair},{newline},{third})"
        three = f"concat({pair},' ',{head(third)},{newline},{wrap(fourth, lines - 1)})"
        return f"if({fourth}=='',{text},if({rest(fourth)}=='',{two},{three}))"

    # Put a trailing three-word schematic type on its own two lines.
    kind = last(prefix(prefix(title)))
    product = prefix(prefix(prefix(title)))
    caption = f"concat({kind},' ',{last(prefix(title))},{newline},{last(title)})"
    schematic = f"if({product}=='',{caption},concat({wrap(product, 2)},{newline},{caption}))"
    # Some KiCad builds only convert ASCII letters with lower().
    word = SCHEMATIC_WORD
    is_scheme = f"if({kind}=='{word}',1,if({kind}=='{word.upper()}',1,{kind}=='{word.lower()}'))"
    automatic = f"if({is_scheme},{schematic},{wrap(title, 4)})"
    return f"@{{if(beforefirst({title},{newline})=={title},{automatic},{title})}}"


def zone_step(settings):
    return (297, 210) if settings.wide else (210, 297)


def validate(s):
    if not 25 < s.width or not 10 < s.height:
        raise ValueError("Page is smaller than the 20/5/5/5 mm margins.")
    if s.ink == "electronic" and (not s.current or s.profile == "frame"):
        raise ValueError("Electronic title blocks require the 2023 edition.")
    if s.profile != "frame":
        if s.frame_width < 185:
            raise ValueError("The 185 mm title block needs a page at least 210 mm wide.")
        stamp = ({"spds-3": 55, "spds-4": 55, "spds-5": 40, "spds-6": 15}[s.profile] if s.spds else
                 55 if s.graphic and s.profile != "drawing-next" else
                 40 if s.profile.startswith("text") and s.profile != "text-next" else 15)
        if s.spds_extra:
            stamp += 10
        if stamp > 15 and 30 in s.graphs:
            stamp += 8
        if s.profile in {"text", "text-first"} and (not s.specification or s.reference_layout) and {27, 28, 29} & s.graphs:
            stamp += 14
        if s.frame_height < stamp:
            raise ValueError("The title block is too tall for the page.")
    else:
        stamp = 0
    binding_length = s.frame_width if s.spds_top_binding else s.frame_height
    if s.spds and binding_length < (150 if s.spds_approval else 85 if s.inventory_lower else 0):
        raise ValueError("The selected SPDS side fields are too tall for the page.")
    if not s.spds and s.inventory_lower and s.frame_height < 145:
        raise ValueError("Side fields 19–23 require 145 mm of height inside the frame.")
    upper_limit = 287 if 25 in s.graphs else 227 if 24 in s.graphs else 0
    if s.reference_layout and s.graphs & {24, 25}:
        upper_limit = (120 if 24 in s.graphs else 60) + (167 if s.inventory_lower else 0)
    if s.frame_height < upper_limit:
        raise ValueError(f"Side field {25 if 25 in s.graphs else 24} requires {upper_limit} mm of height inside the frame.")
    upper_customer_fields = {27, 28, 29} & s.graphs and s.profile not in {"text", "text-first"}
    top_length = 137 if upper_customer_fields else 70 if s.top_identifier or 34 in s.graphs else 0
    if top_length:
        depth = 21 if 34 in s.graphs else 14
        length, cross = (s.frame_height, s.frame_width) if s.top_vertical else (s.frame_width, s.frame_height)
        if length < top_length or cross < depth:
            raise ValueError("The selected upper fields do not fit the page.")
        height_used = top_length if s.top_vertical else depth
        upper_on_left = s.top_position == "left"
        separate_sides = s.top_vertical and upper_on_left != s.even and s.frame_width >= 185 + depth
        if stamp and not separate_sides and s.frame_height < stamp + height_used:
            raise ValueError("The main title block overlaps the upper fields. Enlarge the page or move the upper fields.")
    if s.footer == "outside" and s.frame_width < (130 if s.even else 105):
        raise ValueError("The page is too narrow for footer fields 31–32.")
    if s.footer == "inside" and not s.current:
        raise ValueError("Fields 31–32 inside the frame require the 2023 edition.")
    if 33 in s.graphs and s.frame_width < 205:
        raise ValueError("Field 33 needs a page at least 230 mm wide.")
    if s.footer == "inside":
        clearance = (21 if 34 in s.graphs else 14) if top_length and s.top_vertical and s.top_position != "left" else 0
        if s.frame_width < 48 + clearance or s.frame_height < 14 + stamp:
            raise ValueError("The inner fields 31–32 do not fit the page.")
    if s.change_up and 33 in s.graphs and s.graphic:
        raise ValueError("Under GOST, a change table with field 33 can only extend to the left.")
    if (s.change_up or s.change_left) and s.profile == "frame":
        raise ValueError("A change table requires a title block.")


class DrawingSheet:
    def __init__(self, settings):
        validate(settings)
        self.s = settings
        self.w = settings.frame_width
        self.h = settings.frame_height
        self.left = 5 if settings.even or settings.spds_top_binding else 20
        self.right = 20 if settings.even else 5
        self.top = 20 if settings.spds_top_binding else 5
        self.contents = []
        self.names = {}
        self.variables = {}
        self.text_sizes = dict(zip(DEFAULT_TEXT_SIZES, settings.text_sizes))
        self.visible = ""

    def coord(self, x, y, anchor):
        dx = self.w - x if anchor[0] == "r" else x
        dy = self.h - y if anchor[1] == "t" else y
        return f"{number(dx)} {number(dy)} {anchor}corner"

    def name(self, label):
        self.names[label] = index = self.names.get(label, 0) + 1
        return f"(name {quote(label if index == 1 else f'{label} ({index})')})"

    def item(self, kind, body, name):
        condition = f" (option {self.visible})" if self.visible else ""
        self.contents.append(f"  ({kind} {body} {self.name(name)}{condition})")

    def line(self, x, y, x2, y2, anchor="rb", thick=True, name="Line"):
        if x == x2 and y == y2:
            return
        self.item("line", f"(start {self.coord(x, y, anchor)}) "
                  f"(end {self.coord(x2, y2, anchor)}) (linewidth {0.5 if thick else 0.25})", name)

    def border(self, left, bottom, right, top, thick, name):
        self.item("rect", f"(start {self.coord(left, bottom, 'lb')}) "
                  f"(end {self.coord(right, top, 'rt')}) (linewidth {0.5 if thick else 0.25})", name)

    def text(self, value, name, x, y, width, height, anchor="rb", size=2.5,
             rotate=0, left=False):
        if min(width, height) <= 0:
            raise ValueError(f"Field {name} has no usable area.")
        turn = f" (rotate {rotate})" if rotate else ""
        size = self.text_sizes.get(size, size)
        stroke = number(size * self.s.stroke_ratio)
        face = f"(face {quote(self.s.font)}) " if self.s.font else ""
        italic = " italic" if self.s.italic else ""
        body = (f"{quote(value)} (pos {self.coord(x, y, anchor)})"
                f" (font {face}(linewidth {stroke}) (size {number(size)} {number(size)}){italic})"
                f" (justify {'left' if left else 'center'}) {turn}"
                f" (maxlen {number(width)}) (maxheight {number(height)})")
        self.item("tbtext", body, name)

    def label(self, key, *position, default=None, **style):
        labels = REFERENCE_LABELS if self.s.reference_layout else {}
        value = self.s.labels.get(key, labels.get(key, LABELS.get(key, "")) if default is None else default)
        self.text(value, key + " · " + (LABELS.get(key) or "Label"), *position, **style)

    def value(self, key, *position, default=None, force_empty=False, **style):
        default = BUILTIN.get(key, "") if default is None else default
        value = self.s.values.get(key, default)
        if force_empty and key not in self.s.values:
            value = ""
        if not (force_empty and key not in self.s.values):
            if key == "G1" and self.s.wrap_title and value == BUILTIN["G1"]:
                value = title_expression()
            elif key in {"G7", "G8"}:
                builtin = BUILTIN[key]
                automatic = f'"{builtin}"'
                single_sheet_blank = key == "G7" and (self.s.standard_layout or self.s.reference_layout)
                if single_sheet_blank:
                    automatic = f'if({BUILTIN["G8"]} == 1, "", {automatic})'
                if self.s.live:
                    token = "ESKD_" + key
                    placeholder = "${" + token + "}"
                    self.variables[token] = "auto" if value == builtin else value
                    value = f'@{{if("{placeholder}" == "auto", {automatic}, "{placeholder}")}}'
                elif single_sheet_blank and value == builtin:
                    value = f'@{{{automatic}}}'
            elif self.s.live and value != BUILTIN.get(key):
                token = "ESKD_" + key
                self.variables[token] = value
                value = "${" + token + "}"
        self.text(value, key + " · Value", *position, **style)

    def stamp(self, form, later=False, detached=False):
        even = form == "2be"
        x = 0 if even else self.w - 185
        a = "lb" if even else "rb"
        height = {"1": 55, "2": 40}.get(form, 15)
        version = self.s.current and 35 in self.s.graphs
        no_frame = detached or self.s.ink == "electronic"

        def horizontal(x1, x2, y, thick=True):
            self.line(x + x1, y, x + x2, y, a, thick)

        def vertical(x1, y1, y2, thick=True):
            self.line(x + x1, y1, x + x1, y2, a, thick)

        def cell(key, x1, y1, x2, y2, kind="value", size=2.5, left=False, **kwargs):
            text_x = x + (x1 + 0.7 if left else (x1 + x2)/2)
            renderer = self.value if kind == "value" else self.label
            renderer(key, text_x, (y1 + y2)/2, x2 - x1 - 0.7, y2 - y1 - 0.6,
                     anchor=a, size=size, left=left, **kwargs)

        horizontal(0, 185, height)
        if no_frame:
            horizontal(0, 185, 0)
        if no_frame or x > 0:
            vertical(0, 0, height)
        if no_frame or x + 185 < self.w:
            vertical(185, 0, height)

        if form in ("1", "2"):
            text = form == "2"
            title_base = 25 if text else 40
            physical = 25 if text else 30
            vertical(65, 0, height)
            horizontal(65, 185, title_base)
            vertical(135, 0, title_base)
            designation_end = 175 if version else 185
            if version:
                vertical(175, title_base, height)
                horizontal(175, 185, height - 5, False)
                cell("H35", 175, height - 5, 185, height, "label")
                cell("G35", 175, title_base, 185, height - 5)
            cell("G2", 65, title_base, designation_end, height, size=5)
            blank = later and not self.s.current
            title_bottom = 0 if text else 15
            self.value("G1", x + 100, (title_base + title_bottom)/2, 67, title_base - title_bottom - 2,
                       anchor=a, size=3.5, force_empty=blank)
            cell("G9", 135, 0, 185, 15, size=3.5, force_empty=blank)
            if not text:
                horizontal(65, 135, 15)
                cell("G3", 65, 0, 135, 15, size=3.5, force_empty=blank)

            horizontal(135, 185, 15)
            horizontal(135, 185, 20)
            heading_y = title_base - 5
            if not text:
                horizontal(135, 185, heading_y, False)
            vertical(150, 15 if text else 20, title_base)
            vertical(165 if text else 167, 15 if text else 20, title_base)
            if not text:
                vertical(155, 15, 20)
                for key, start, stop in [("H5", 150, 167), ("H6", 167, 185)]:
                    cell(key, start, heading_y, stop, title_base, "label")
                cell("G5", 150, 20, 167, heading_y, size=3.5, force_empty=blank)
                cell("G6", 167, 20, 185, heading_y, size=3.5, force_empty=blank)
            lit_y = 15 if text else 20
            cell("H4", 135, heading_y, 150, title_base, "label")
            for i in range(3):
                start = 135 + 5*i
                if i:
                    vertical(start, lit_y, heading_y, False)
                cell(f"G4_{i+1}", start, lit_y, start + 5, heading_y, force_empty=blank)

            for key, start, stop in [("7", 150, 165), ("8", 165, 185)] if text else [("7", 135, 155), ("8", 155, 185)]:
                if text:
                    cell("H" + key, start, 20, stop, 25, "label")
                    cell("G" + key, start, 15, stop, 20,
                         force_empty=(key == "7" and self.s.single))
                else:
                    cell("H" + key, start, 15, start + 10, 20, "label")
                    cell("G" + key, start + 10, 15, stop, 20,
                         force_empty=(key == "7" and self.s.single) or (key == "8" and later and not self.s.current))

            for partition in (17, 40, 55):
                vertical(partition, 0, physical)
            roles = (1, 2, 4, 5, 6) if text else (1, 2, 3, 4, 5, 6)
            for i, role in enumerate(roles):
                y = physical - (i + 1)*5
                if y:
                    horizontal(0, 65, y, False)
                role_key = f"ROLE_{role}"
                if self.s.live:
                    defaults = REFERENCE_LABELS if self.s.reference_layout else LABELS
                    duty = self.s.labels.get(role_key, defaults.get(role_key, LABELS[role_key]))
                    cell(f"G10_{role}", 0, y, 17, y + 5, default=duty, left=True)
                else:
                    cell(role_key, 0, y, 17, y + 5, "label", left=True)
                for graph, start, end in [(11, 17, 40), (12, 40, 55), (13, 55, 65)]:
                    cell(f"G{graph}_{role}", start, y, end, y + 5)

            self.changes(x, physical, height, a, form == "1", joined=not no_frame and x == 0)
            if self.s.ink == "paper" and 30 in self.s.graphs:
                self.customer_index(x, height)
            if text and self.s.ink == "paper" and (not self.s.specification or self.s.reference_layout):
                self.text_customer_fields(x, height)
        else:
            page_x = 0 if even else 175
            change_x = 120 if even else 0
            left_code = 10 if even else 65
            right_code = 110 if even and version else 120 if even else 165 if version else 175
            vertical(10 if even else 175, 0, 15)
            vertical(change_x if even else 65, 0, 15)
            header = 10 if self.s.current else 8
            horizontal(page_x, page_x + 10, header, False)
            cell("H7_DUPLEX" if self.s.current and form.startswith("2b") else "H7", page_x, header, page_x + 10, 15, "label")
            cell("G7", page_x, 0, page_x + 10, header)
            if version:
                ver_x = 110 if even else 165
                vertical(ver_x, 0, 15)
                horizontal(ver_x, ver_x + 10, header, False)
                cell("H35", ver_x, header, ver_x + 10, 15, "label")
                cell("G35", ver_x, 0, ver_x + 10, header)
            cell("G2", left_code, 0, right_code, 15, size=5)
            self.changes(x + change_x, 0, 15, a, self.s.graphic, joined=not no_frame and x == 0)

    def changes(self, x, base, top, anchor, graphic, joined):
        zone = graphic and 33 in self.s.graphs and x >= 20 and self.s.ink == "paper"
        edges = [0, 7, 17, 40, 55, 65]
        keys = [14, 15, 16, 17, 18]
        if zone:
            edges.insert(0, -20)
            keys.insert(0, 33)
        if self.s.change_left and x + edges[0] - self.s.change_left*(65 - edges[0]) < 0:
            raise ValueError("There is not enough space to extend the change table to the left.")
        if top + 5*self.s.change_up > self.h - (15 if graphic else 0):
            raise ValueError("There is not enough space to extend the change table upward.")
        for panel in range(self.s.change_left + 1):
            start = x - panel*(65 - edges[0])
            upper = top + (5*self.s.change_up if panel == 0 else 0)
            for edge in edges[1:-1]:
                self.line(start + edge, base, start + edge, upper, anchor)
            if panel or zone:
                self.line(start + edges[0], base, start + edges[0], upper, anchor)
            if panel or zone or self.s.change_up:
                self.line(start + edges[0], upper, start + (65 if panel or self.s.change_up else 0), upper, anchor)
            if base or panel or zone:
                self.line(start + edges[0], base, start + 65, base, anchor)
            for offset in range(5, round(upper - base), 5):
                self.line(start + edges[0], base + offset, start + 65, base + offset, anchor, False)
            if self.s.change_up and not panel:
                for edge in (edges[0], 65):
                    if not (joined and edge == 0):
                        self.line(start + edge, top, start + edge, upper, anchor)
            for graph, x1, x2 in zip(keys, edges, edges[1:]):
                coords = (start + (x1 + x2)/2, x2 - x1 - 0.6)
                self.label(f"H{graph}", coords[0], base + 2.5, coords[1], 4.4, anchor=anchor)
                for row in range(1, round((upper - base)/5)):
                    index = f"{panel+1}_{row}" if panel else str(row)
                    self.value(f"G{graph}_{index}", coords[0], base + 2.5 + row*5,
                               coords[1], 4.4, anchor=anchor)

    def customer_index(self, x, base):
        self.line(x + 65, base, x + 65, base + 8)
        self.line(x + 65, base + 8, x + 185, base + 8)
        self.value("G30", x + 125, base + 4, 118, 7, size=3.5)

    def text_customer_fields(self, x, height):
        # Form 2 places customer fields above the title block, upright.
        base = height + (8 if 30 in self.s.graphs else 0)
        has_previous = False
        right = 175 if self.s.current else 185
        for graph, start, end in ((27, 65, 79), (28, 79, 132), (29, 132, right)):
            selected = graph in self.s.graphs
            if selected:
                self.line(x + start, base + 14, x + end, base + 14, name=f"Field {graph}")
                if 30 not in self.s.graphs:
                    self.line(x + start, base, x + end, base, name=f"Field {graph}")
                self.value(f"G{graph}", x + (start + end)/2, base + 7, end - start - 0.7, 13, size=3.5)
            if selected or has_previous:
                self.line(x + start, base, x + start, base + 14, name=f"Customer field boundary {graph}")
            has_previous = selected
        if has_previous and (right != 185 or not self.s.inner_frame):
            self.line(x + right, base, x + right, base + 14, name="Field 29 boundary")

    def inventory(self, first, lower=True):
        anchor = "rb" if self.s.even else "lb"

        def side_x(x):
            return self.w - x if self.s.even else x

        def line(x1, y1, x2, y2):
            self.line(side_x(x1), y1, side_x(x2), y2, anchor)

        def strip(graph, y, h):
            line(-12, y, -12, y + h)
            line(-7, y, -7, y + h)
            line(-12, y + h, 0, y + h)
            if not self.s.inner_frame:
                line(0, y, 0, y + h)
            self.label(f"H{graph}", side_x(-9.5), y + h/2, h - 0.8, 4.4, anchor=anchor, rotate=90)
            self.value(f"G{graph}", side_x(-3.5), y + h/2, h - 0.8, 6.4, anchor=anchor, rotate=90)

        if self.s.inventory_lower and lower:
            line(-12, 0, 0, 0)
            y = 0
            heights = (25, 35, 25, 26, 34) if self.s.pcad_e3 else (25, 35, 25, 25, 35)
            for graph, height in enumerate(heights, 19):
                strip(graph, y, height)
                y += height
        if first and {24, 25}.intersection(self.s.graphs):
            upper_start = self.h - 120 if self.s.reference_layout and not self.s.pcad_e3 else 167
            upper = ((24, upper_start, 61), (25, upper_start + 61, 59)) if self.s.pcad_e3 else (
                (24, upper_start, 60), (25, upper_start + 60, 60))
            for graph, bottom, height in upper:
                if graph in self.s.graphs:
                    if graph == 24 or 24 not in self.s.graphs:
                        line(-12, bottom, 0, bottom)
                    strip(graph, bottom, height)
            if self.s.pcad_e3:
                self.border(-14, 152, -8, 160, True, "Archive mark")
                self.value("ARCHIVE_MARK", -11, 156, 7, 5, anchor="lb", rotate=90)

    def top_designation(self, first, base=True):
        vertical = self.s.top_vertical
        left = self.s.top_position == "left"
        a = "rt" if vertical and not left else "lt"

        def xy(run, depth):
            if left:
                return depth, self.h - run
            return (self.w - depth, self.h - run) if vertical else (run, self.h - depth)

        def line(start, stop, name):
            self.line(*xy(*start), *xy(*stop), a, name=name)

        def box(key, x1, y1, x2, y2, top, start, size=3.5):
            if top:
                line((x1, y1), (x2, y1), f"Field {key}")
            if start:
                line((x1, y1), (x1, y2), f"Field {key}")
            line((x1, y2), (x2, y2), f"Field {key}")
            line((x2, y1), (x2, y2), f"Field {key}")
            field = "G2" if key == 26 and "G26" not in self.s.values else f"G{key}"
            self.value(field, *xy((x1 + x2)/2, (y1 + y2)/2), x2 - x1 - 0.7, y2 - y1 - 0.7,
                       anchor=a, rotate=-90 if left else 90 if vertical else 180, size=size)

        detached = not self.s.inner_frame
        if self.s.top_identifier and base:
            box(26, 0, 0, 70, 14, top=detached, start=detached, size=5)
        if not first:
            return
        if 34 in self.s.graphs:
            box(34, 0, 14, 70, 21, top=not self.s.top_identifier, start=detached)
        if self.s.profile in {"text", "text-first"}:
            return
        group = {27, 28, 29}.intersection(self.s.graphs)
        if 27 in group:
            box(27, 70, 0, 84, 14, top=detached, start=not self.s.top_identifier)
        if 28 in group:
            box(28, 84, 0, 137, 7, top=detached, start=27 not in group)
        if 29 in group:
            box(29, 84, 7, 137, 14, top=28 not in group, start=27 not in group)

    def footer(self):
        if self.s.footer == "none":
            return
        fmt = self.s.paper.replace("A", "А").replace("x", "×")
        if self.s.footer == "inside":
            next_to_26 = self.s.top_vertical and self.s.top_position != "left" and (
                self.s.top_identifier or {27, 28, 29, 34} & self.s.graphs)
            stop = self.w - (21 if next_to_26 and 34 in self.s.graphs else 14 if next_to_26 else 0)
            start = stop - 48
            self.line(start, self.h, start, self.h - 14, "rt")
            self.line(start, self.h - 14, stop, self.h - 14, "rt")
            self.line(start, self.h - 7, stop, self.h - 7, "rt", False)
            if not self.s.inner_frame:
                self.line(start, self.h, stop, self.h, "rt")
            if not self.s.inner_frame or next_to_26:
                self.line(stop, self.h, stop, self.h - 14, "rt")
            for key, y, default in [(31, self.h - 3.5, ""), (32, self.h - 10.5, fmt)]:
                self.label(f"H{key}", start + 1, y, 17, 5, anchor="rt", left=True)
                self.value(f"G{key}", start + 20, y, 27, 5, anchor="rt", default=default, left=True)
        elif self.s.reference_layout:
            self.label("H31", self.w - 105, -2.5, 16, 4.4, left=True)
            self.value("G31", self.w - 87, -2.5, 22, 4.4, left=True)
            self.label("H32", self.w - 26, -2.5, 14, 4.4, left=True)
            self.value("G32", self.w - 12, -2.5, 12, 4.4, default=fmt, left=True)
        else:
            a = "lb" if self.s.even else "rb"
            start = 46 if self.s.even else self.w - 105
            for key, x, default in [(31, start, ""), (32, start + 64, fmt)]:
                self.label(f"H{key}", x, -2.5, 16, 4.4, anchor=a, left=True)
                self.value(f"G{key}", x + 18, -2.5, 22, 4.4, anchor=a, default=default, left=True)

    def zone_marks(self):
        step_x, step_y = zone_step(self.s)
        for i in range(ceil(self.s.width/step_x)):
            stop = self.w + self.right - i*step_x
            start = max(-self.left, stop - step_x)
            if stop <= 0 or stop - max(start, 0) < 3:
                break
            x = (max(0, start) + min(stop, self.w))/2
            key = f"ZONE_X_{i + 1}"
            value = str(self.s.zone_start + i)
            self.label(key, x, self.h + 2.5, 16, 4.4, default=value)
            lower = x
            if self.s.footer == "outside" and x >= self.w - 110:
                lower = max(max(start, 0) + 5, self.w - 121)
            if self.s.footer != "outside" or lower < self.w - 110:
                self.label(key, lower, -2.5, 16, 4.4, default=value)
            if 0 < start < self.w:
                self.line(start, self.h, start, self.h + 5, thick=False, name="Zone mark")
                if self.s.footer != "outside" or start < self.w - 108:
                    self.line(start, 0, start, -5, thick=False, name="Zone mark")
        first_only = self.s.standard_layout and self.s.profile in {"drawing", "drawing-all"} and {24, 25} & self.s.graphs
        if first_only:
            self.visible = "page1only"
            self.side_zone_marks(step_y, upper=True)
            self.visible = "notonpage1"
            self.side_zone_marks(step_y, upper=False)
            self.visible = ""
        else:
            self.side_zone_marks(step_y, upper=True)

    def side_zone_marks(self, step_y, upper):
        used = [(0, 145)] if self.s.inventory_lower else []
        used += [(167, 227)] if upper and 24 in self.s.graphs else []
        used += [(227, 287)] if upper and 25 in self.s.graphs else []
        free = []
        before = 0
        for start, stop in used + [(self.h, self.h)]:
            if start > before:
                free.append((before, start))
                self.line(-5, before, -5, start, "lb", False, "Left zone boundary")
                if before == 0:
                    self.line(-5, 0, 0, 0, "lb", False, "Left zone boundary")
                if start == self.h:
                    self.line(-5, self.h, 0, self.h, "lb", False, "Left zone boundary")
            before = stop
        for i in range(ceil(self.s.height/step_y)):
            start = i*step_y - 5
            stop = min(self.h + 5, start + step_y)
            if stop <= 0 or stop - max(start, 0) < 3:
                break
            y = (max(0, start) + min(stop, self.h))/2
            letter = ALPHABET[i % 26] if i < 26 else ALPHABET[i//26 - 1] + ALPHABET[i % 26]
            self.label(f"ZONE_Y_{i+1}", self.w + 2.5, y, 4.3, 4.4, default=letter)
            left = max(((max(lo, start), min(hi, stop)) for lo, hi in free),
                       key=lambda interval: interval[1] - interval[0], default=(0, 0))
            if left[1] - left[0] > 5:
                self.label(f"ZONE_Y_{i+1}", -2.5, (left[0] + left[1])/2,
                           4.3, 4.4, anchor="lb", default=letter)
            if 0 < start < self.h:
                self.line(self.w, start, self.w + 5, start, thick=False, name="Zone mark")
                if any(low < start < high for low, high in free):
                    self.line(-5, start, 0, start, "lb", False, "Zone mark")

    def custom_boxes(self):
        for i, box in enumerate(self.s.boxes, 1):
            x, from_top, w, h = (float(box[key]) for key in ("x", "y", "width", "height"))
            label_h = 5 if box.get("label") else 0
            if not 0 <= x < x + w <= self.w or not 0 <= from_top < from_top + h <= self.h or h <= label_h + 1 or w <= 2:
                raise ValueError(f"Extra field {i} is too small or outside the drawing area.")
            y = self.h - from_top
            self.border(x, y - h, x + w, y, False, f"Extra field {i}")
            if label_h:
                self.line(x, y - label_h, x + w, y - label_h, "lt", False)
                self.label(f"CUSTOM_{i}", x + w/2, y - label_h/2, w - 1, 4.4,
                           anchor="lt", default=box["label"])
            self.value(f"CUSTOM_{i}", x + w/2, y - (h + label_h)/2, w - 1, h - label_h - 0.6,
                       anchor="lt", default=box.get("value", ""))

    def spds_stamp(self):
        # GOST R 21.101-2026, Appendix E. Coordinates are measured from the lower-right block.
        form = int(self.s.profile[-1])
        height = {3: 55, 4: 55, 5: 40, 6: 15}[form]
        x = self.w - 185

        def line(x1, y1, x2, y2, thick=True):
            self.line(x + x1, y1, x + x2, y2, thick=thick, name="SPDS line")

        def cell(label, x1, x2, y1, y2, key=None, default=""):
            args = ((2*x + x1 + x2)/2, (y1 + y2)/2, x2 - x1 - 0.6, y2 - y1 - 0.6)
            if default.startswith("${"):
                self.text(default, "SPDS standard variable", *args)
            elif key:
                self.value("SPDS_" + key, *args, default=default)
            else:
                self.text(label, "SPDS label", *args)

        line(0, height, 185, height)
        if not self.s.inner_frame:
            line(0, 0, 185, 0)
            line(185, 0, 185, height)
        if x > 0 or not self.s.inner_frame:
            line(0, 0, 0, height)
        line(65, 0, 65, height)
        header = 0 if form == 6 else 25 if form == 5 else 30
        columns = (0, 10, 20, 30, 40, 55, 65)
        for start, stop, label in zip(columns, columns[1:], ("Изм.", "Кол.уч.", "Лист", "Ном. док.", "Подп.", "Дата")):
            if start:
                line(start, header, start, height)
            cell(label, start, stop, header, header + 5)
        for y in range(header + 5, height, 5):
            line(0, y, 65, y, y == header + 5)
        if form == 6:
            line(175, 0, 175, 15)
            line(175, 8, 185, 8)
            cell("Лист", 175, 185, 8, 15)
            cell("", 175, 185, 0, 8, "7", "${#}")
            cell("", 65, 175, 0, 15, "1", "${COMMENT1}")
        else:
            line(0, header, 65, header)
            for y in range(5, header, 5):
                line(0, y, 65, y, False)
            for col in (20, 40, 55):
                line(col, 0, col, header)
            cell("Разраб.", 0, 20, header - 5, header)
            cell("Н. контр.", 0, 20, 5, 10)
            split = 40 if form == 4 else header
            line(135, 0, 135, split)
            line(135 if form == 5 else 65, 15, 185, 15)
            line(65, split, 185, split)
            cell("", 65, 185, 45 if form == 3 else split, height, "1", "${COMMENT1}")
            if form == 3:
                line(65, 45, 185, 45)
                cell("", 65, 185, 30, 45, "2")
            cell("", 65, 135, 0 if form == 5 else 15, split, "3" if form == 3 else "5", "${TITLE}")
            if form != 5:
                cell("", 65, 135, 0, 15, "23" if form == 4 else "4")
            cell("", 135, 185, 0, 15, "9", "${COMPANY}")
            bottom = 20 if form == 4 else 15
            if form == 4:
                line(135, 20, 185, 20)
                line(155, 15, 155, 20)
                cell("Лист ${#}", 135, 155, 15, 20)
                cell("Листов ${##}", 155, 185, 15, 20)
            for col in (150, 165):
                line(col, bottom, col, split)
            line(135, split - 5, 185, split - 5)
            labels = ("Стадия", "Масса", "Масштаб") if form == 4 else (
                "Вид док." if form == 5 else "Стадия", "Лист", "Листов")
            keys = ("6", "24", "25") if form == 4 else ("6", "7", "8")
            defaults = ("", "", "") if form == 4 else ("", "${#}", "${##}")
            for lo, hi, label, key, default in zip((135, 150, 165), (150, 165, 185), labels, keys, defaults):
                cell(label, lo, hi, split - 5, split)
                cell("", lo, hi, bottom, split - 5, key, default)
        if self.s.spds_extra:
            cell("", 65, 185, height, height + 10, "27")
            for start in range(65, 185, 5):
                line(start, height + 10, start + 3, height + 10, False)
            for side in (65, 185):
                for start in range(height, height + 10, 5):
                    line(side, start, side, start + 3, False)

    def spds_side(self):
        # Appendix Zh, figure Zh.1(c): A4 landscape has the binding strip above the frame.
        anchor = "lt" if self.s.spds_top_binding else "lb"
        rotate = 0 if self.s.spds_top_binding else 90

        def xy(x, y):
            return (y, self.h - x) if self.s.spds_top_binding else (x, y)

        def box(left, bottom, right, top, name):
            self.item("rect", f"(start {self.coord(*xy(left, bottom), anchor)}) "
                      f"(end {self.coord(*xy(right, top), anchor)}) (linewidth 0.5)", name)

        rows = ((0, 25, "Инв. ном. подл.", "20"), (25, 35, "Подп. и дата", "21"), (60, 25, "Взам. инв. ном.", "22"))
        for y, height, label, key in rows if self.s.inventory_lower else ():
            box(-12, y, -7, y + height, "SPDS side label")
            box(-7, y, 0, y + height, "SPDS side value")
            self.text(label, "SPDS side label", *xy(-9.5, y + height / 2), height - 1, 4.4, anchor=anchor, rotate=rotate)
            self.value("SPDS_" + key, *xy(-3.5, y + height / 2), height - 1, 6.4, anchor=anchor, rotate=rotate)
        if self.s.spds_approval:
            box(-15, 85, -10, 150, "SPDS approval caption")
            self.text("Согласовано", "SPDS approval caption", *xy(-12.5, 117.5), 64, 4.4, anchor=anchor, rotate=rotate)
            y = 85
            for key, height in zip((10, 11, 12, 13), (20, 20, 15, 10)):
                for index in range(2):
                    left = -10 + 5*index
                    suffix = "_2" if index else ""
                    box(left, y, left + 5, y + height, "SPDS approval field")
                    self.value(f"SPDS_APPROVAL_{key}{suffix}", *xy(left + 2.5, y + height / 2),
                               height - 1, 4.4, anchor=anchor, rotate=rotate)
                y += height

    def specification_table(self, first):
        # GOST R 2.106-2019 Appendix A and GOST 2.701-2008 figures 4 and 5.
        bottom = 40 if first else 15
        register = self.s.document_table
        header_height = {"register-specifications": 20, "register-references": 20, "register-approvals": 27}.get(register, 15)
        header = self.h - header_height
        parts = self.s.document_table.startswith("parts")
        zoned = self.s.document_table == "parts-zones"
        reference_spec = self.s.reference_layout and register == "spec"
        notes = "Приме-\nчание" if reference_spec else "Примечание"
        columns = ((6, "Формат"), (6, "Зона"), (8, "Поз."), (70, "Обозначение"),
                   (63, "Наименование"), (10, "Кол."), (22, notes))
        if parts:
            columns = (((8, "Зона"),) if zoned else ()) + (
                (20, "Поз. обозначение"), (110, "Наименование"), (10, "Кол."), (37 if zoned else 45, "Примечание"))
        register_columns = {
            "register-specifications": ((7, "Строка"), (70, "Обозначение"), (130, "Наименование"),
                                        (70, "Обозначение"), (10, "Кол."), (12, "Общее количество"), (96, "Примечание")),
            "register-references": ((7, "Строка"), (70, "Обозначение"), (108, "Наименование")),
            "register-approvals": ((7, "Строка"), (95, "Наименование"), (70, "Документ на поставку"),
                                   (75, "Организация"), (38, "Протокол и дата"), (70, "Куда входит"), (40, "Примечание")),
        }
        is_register = self.s.document_table in register_columns
        columns = register_columns.get(self.s.document_table, columns)
        if reference_spec and first:
            bottom = 71
        row_count = (24 if first else 29) if is_register else int((header - bottom) // 8)
        rows_bottom = header - 8 * row_count if is_register else bottom
        x = 0
        for index, (width, label) in enumerate(columns):
            grouped = register == "register-specifications" and index in (3, 4)
            height = header_height - (6 if grouped else 0)
            rotated = width <= 8 or (reference_spec and width == 10) or (register == "register-specifications" and index == 5)
            self.text(label, f"Specification header {index + 1}", x + width / 2, header + height / 2,
                      height - 1 if rotated else width - 0.7, width - 0.7 if rotated else height - 1,
                      anchor="lt", rotate=90 if rotated else 0)
            x += width
            if x < self.w:
                column_top = self.h - 6 if register == "register-specifications" and index == 3 else self.h
                self.line(x, rows_bottom, x, column_top, "lt", name="Specification column")
        if register == "register-specifications":
            self.text("Куда входит", "Where used group", 247, self.h - 3, 79, 5, anchor="lt")
            self.line(207, self.h - 6, 287, self.h - 6, "lt", name="Where used group")
        self.line(0, header, self.w, header, "lt", name="Specification header baseline")
        if is_register:
            self.line(0, rows_bottom, self.w, rows_bottom, "lt", name="Table lower edge")
        elif reference_spec:
            if first:
                self.line(0, bottom, self.w, bottom, "lt", name="Table lower edge")
            for y in range(int(header) - 9, bottom, -8):
                self.line(0, y, self.w, y, "lt", thick=False, name="Specification row")
            return
        elif self.w > 185:
            self.line(0, bottom, self.w - 185, bottom, "lt", name="Table lower edge")
        step = (header - rows_bottom) / row_count
        for row in range(1, row_count):
            y = header - row * step
            self.line(0, y, self.w, y, "lt", thick=False, name="Specification row")
        if is_register:
            for row in range(row_count):
                y = header - (header - rows_bottom) * (row + 0.5) / row_count
                self.text(str(row + 1), "Register row number", 3.5, y, 6, 7, anchor="lt")

    def change_record(self):
        # GOST R 2.503-2023 Appendix B, form 3. The developer may specify column widths.
        bottom, header = 15, self.h - 25
        self.text("Лист регистрации изменений", "Change record title", self.w / 2, self.h - 4, self.w - 2, 7)
        columns = ((10, "Изм."), (16, "Изменённых"), (16, "Заменённых"), (14, "Новых"),
                   (17, "Аннулированных"), (22, "Всего листов"), (24, "Номер документа"),
                   (36, "Номер сопр. документа и дата"), (15, "Подпись"), (15, "Дата"))
        self.text("Номера листов (страниц)", "Change record group", 41.5, self.h - 11, 61, 6)
        self.line(0, self.h - 8, self.w, self.h - 8, "lt")
        self.line(10, self.h - 15, 73, self.h - 15, "lt", thick=False)
        cursor = 0
        for index, (width, label) in enumerate(columns):
            grouped = 1 <= index <= 4
            self.text(label, "Change record heading", cursor + width / 2,
                      (header + self.h - (15 if grouped else 8)) / 2, width - 0.8, 9)
            cursor += width
            if cursor < self.w:
                self.line(cursor, bottom, cursor, self.h - (15 if 1 <= index <= 3 else 8), "lt")
        self.line(0, header, self.w, header, "lt")
        for y in range(bottom + 8, int(header) - 7, 8):
            self.line(0, y, self.w, y, "lt", thick=False)

    def render(self):
        s = self.s
        if s.cut:
            self.border(-self.left, -5, self.w + self.right, self.h + self.top, False, "Outer sheet outline")
        if s.ink == "paper" and s.inner_frame:
            self.border(0, 0, self.w, self.h, True, "Frame")

        forms = {
            "drawing": [("1", "page1only"), ("2a", "notonpage1")],
            "drawing-all": [("1", "page1only"), ("1", "notonpage1")],
            "drawing-first": [("1", "")], "drawing-next": [("2a", "")],
            "text": [("2", "page1only"), ("2a", "notonpage1")],
            "text-first": [("2", "")], "text-next": [("2a", "")],
            "duplex-odd": [("2bo", "")], "duplex-even": [("2be", "")], "frame": [],
        }.get(s.profile, [])
        for form, option in forms:
            self.visible = option
            self.stamp(form, later=option == "notonpage1", detached=not s.inner_frame)
            if s.document_table == "change-record":
                self.change_record()
            elif s.specification:
                self.specification_table(first=form == "2")
        self.visible = ""
        if s.spds:
            self.spds_stamp()
            if s.inventory_lower or s.spds_approval:
                self.spds_side()
            if s.footer != "none":
                paper = s.paper.replace("A", "А").replace("x", "×")
                self.label("H32", self.w - 54, -2.5, 14, 4.4, left=True)
                self.value("SPDS_FORMAT", self.w - 40, -2.5, 20, 4.4, default=paper, left=True)
        elif s.ink == "paper" and s.reference_layout:
            self.inventory(first=False)
            self.top_designation(first=False)
            if s.profile not in {"drawing-next", "text-next", "duplex-odd", "duplex-even"}:
                if s.profile in {"drawing", "text"}:
                    self.visible = "page1only"
                self.inventory(first=True, lower=False)
                self.top_designation(first=True, base=False)
                self.visible = ""
            self.footer()
        elif s.ink == "paper":
            if not (s.standard_layout and s.even):
                self.inventory(first=not s.standard_layout)
            self.top_designation(first=not s.standard_layout)
            if s.standard_layout and s.profile not in {"drawing-next", "text-next", "duplex-even", "duplex-odd"}:
                if s.profile in {"drawing", "drawing-all", "text"}:
                    self.visible = "page1only"
                self.inventory(first=True, lower=False)
                self.top_designation(first=True, base=False)
                self.visible = ""
            self.footer()
        if s.zones:
            self.zone_marks()
        self.custom_boxes()
        header = ("(kicad_wks (version 20231118) (generator eskd_sheet)\n"
                  "  (setup (textsize 2.5 2.5) (linewidth 0.25) (textlinewidth 0.25)\n"
                  f"    (left_margin {number(self.left + s.bleed)}) (right_margin {number(self.right + s.bleed)}) "
                  f"(top_margin {number(self.top + s.bleed)}) (bottom_margin {number(5 + s.bleed)}))\n")
        return header + "\n".join(self.contents) + "\n)\n"
