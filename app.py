"""Two-language desktop interface for the KiCad worksheet generator."""

from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk

from worksheet import PAPER, TABLE_FORMS, TABLE_PAPER, build_sheet, save_output, standard_fields


VERSION = "0.0.3-alpha.1"
CHOICES = (
    ("rules", ("Layout mode", "Режим компоновки"), {
        "free": ("Free layout", "Свободная компоновка"), "standard": ("Standard forms", "Формы по ГОСТ"),
    }),
    ("paper", ("Page format", "Формат листа"), {**{name: (name, name) for name in PAPER},
                                                           "custom": ("Custom", "Спецформат")}),
    ("orientation", ("Sheet orientation", "Ориентация листа"),
     {"portrait": ("Portrait", "Книжная"), "landscape": ("Landscape", "Альбомная")}),
    ("form", ("Main title block", "Основная надпись"), {
        "frame": ("None", "Без штампа"),
        "drawing": ("1 / 2a — drawing sheets", "1 / 2а — листы чертежа"),
        "drawing-pcb": ("ESKD — printed circuit board", "ЕСКД — печатная плата"),
        "drawing-enclosure": ("ESKD — enclosure assembly", "ЕСКД — корпус и сборка блока"),
        "drawing-first": ("1 — first drawing sheet", "1 — первый лист чертежа"),
        "drawing-all": ("1 — all drawing sheets", "1 — все листы чертежа"),
        "drawing-next": ("2a — later drawing sheets", "2а — последующие листы чертежа"),
        "text": ("2 / 2a — text sheets", "2 / 2а — листы текста"),
        "text-first": ("2 — first text sheet", "2 — первый лист текста"),
        "text-next": ("2a — later text sheets", "2а — последующие листы текста"),
        "duplex-odd": ("2b — odd page", "2б — нечётная страница"),
        "duplex-even": ("2b — even page", "2б — чётная страница"),
        "spec-auto": ("ESKD specification — forms 1 / 1a", "Спецификация ЕСКД — 1 / 1а"),
        "spec-first": ("ESKD specification — first sheet", "Спецификация ЕСКД — первый лист"),
        "spec-next": ("ESKD specification — later sheets", "Спецификация ЕСКД — следующие листы"),
        "parts-auto": ("List of elements — first and later sheets", "Перечень элементов — первый и последующие"),
        "parts-first": ("List of elements — first sheet", "Перечень элементов — первый лист"),
        "parts-next": ("List of elements — later sheets", "Перечень элементов — последующие листы"),
        "parts-zones": ("List of elements — with zones", "Перечень элементов — с зонами"),
        "change-record": ("Change record — final sheet", "Лист регистрации изменений — последний лист"),
        "register-specifications": ("Register of specifications — 3 / 3a", "Ведомость спецификаций — 3 / 3а"),
        "register-references": ("List of referenced documents — 4 / 4a", "Ведомость ссылочных документов — 4 / 4а"),
        "register-approvals": ("Purchased-part approvals — 6 / 6a", "Ведомость разрешения применения — 6 / 6а"),
        "text-note": ("Explanatory note — 9 / 9a", "Пояснительная записка — 9 / 9а"),
        "text-test": ("Test program and procedure — 9 / 9a", "Программа и методика испытаний — 9 / 9а"),
        "text-calculation": ("Calculation — 9 / 9a", "Расчёт — 9 / 9а"),
        "text-instructions": ("Instructions — 9 / 9a", "Инструкция — 9 / 9а"),
        "text-table": ("Table — 9 / 9a", "Таблица — 9 / 9а"),
        "spds-3": ("SPDS 3 — project / working drawings", "СПДС 3 — проектные и рабочие чертежи"),
        "spds-4": ("SPDS 4 — products, with mass", "СПДС 4 — изделия, с массой"),
        "spds-5": ("SPDS 5 — sketches / text, first sheet", "СПДС 5 — эскизы и текст, первый лист"),
        "spds-6": ("SPDS 6 — later sheets", "СПДС 6 — последующие листы"),
    }),
    ("edition", ("Title block edition", "Редакция основной надписи"),
     {year: (year, year) for year in ("2023", "2006", "1968")}),
    ("top_position", ("Upper designation and fields", "Обозначение и графы вверху"), {
        "auto": ("By sheet format and orientation", "По формату и ориентации листа"),
        "top": ("Top edge, left corner", "Верхний край, левый угол"),
        "right": ("Right edge, top corner", "Правый край, верхний угол"),
        "left": ("Left edge, top corner", "Левый край, верхний угол"),
    }),
    ("export", ("Generate", "Что сохранить"), {
        "sheet": ("Worksheet for an existing KiCad drawing", "Форматка для существующего чертежа"),
        "project": ("KiCad project with the selected page size", "Проект KiCad с выбранным размером листа"),
    }),
)
CHECKBOXES = (
    ("inner", ("Inner frame", "Внутренняя рамка")), ("outer", ("Outer format outline", "Внешний контур")),
    ("inventory", ("Lower side fields 19–23", "Боковые нижние графы 19–23")),
    ("24", ("Reference number (24)", "Справочный номер (24)")),
    ("25", ("First application (25)", "Первичное применение (25)")),
    ("top", ("Repeated designation (26)", "Обозначение вверху (26)")),
    ("27", ("Customer mark (27)", "Знак госзаказчика (27)")), ("28", ("Approval of status letter (28)", "Утверждение литеры (28)")),
    ("29", ("Document approval (29)", "Утверждение КД заказчиком (29)")), ("34", ("Upper field 34", "Верхняя графа 34")),
    ("30", ("Customer index 30", "Индекс заказчика 30")), ("35", ("Revision 35", "Версия 35")),
    ("footer", ("Footer fields 31–32", "Нижние графы 31–32")),
    ("zones", ("Coordinate zones", "Координатные зоны")),
    ("33", ("Field 33 in revision table", "Графа 33 в таблице изменений")),
    ("footer_inside", ("Fields 31–32 inside the frame", "Графы 31–32 внутри рамки")),
    ("spds27", ("SPDS additional field 27", "Дополнительная графа СПДС 27")),
    ("approval", ("SPDS side approval table", "Боковая таблица СПДС «Согласовано»")),
)
ERRORS = {
    "Enter width and height in millimetres.": "Укажите ширину и высоту числами в миллиметрах.",
    "Enter page dimensions greater than 0 and at most 3048 mm.": "Укажите размеры больше 0 и до 3048 мм включительно.",
    "Choose at least one frame, title block or field.": "Выберите хотя бы рамку, штамп или одну графу.",
    "Page is smaller than the 20/5/5/5 mm margins.": "Лист меньше полей рамки 20/5/5/5 мм.",
    "The 185 mm title block needs a page at least 210 mm wide.": "Для штампа нужна ширина листа от 210 мм.",
    "The title block is too tall for the page.": "По высоте листа штамп не помещается.",
    "Side fields 19–23 require 145 mm of height inside the frame.": "Для граф 19–23 нужно 145 мм высоты внутри рамки.",
    "Side field 24 requires 227 mm of height inside the frame.": "Для графы 24 нужно 227 мм высоты внутри рамки.",
    "Side field 25 requires 287 mm of height inside the frame.": "Для графы 25 нужно 287 мм высоты внутри рамки.",
    "The selected upper fields do not fit the page.": "Выбранные верхние графы не помещаются на листе.",
    "The main title block overlaps the upper fields. Enlarge the page or move the upper fields.":
        "Основной штамп перекрывает верхние графы. Увеличьте лист или измените положение граф.",
    "The page is too narrow for footer fields 31–32.": "Для граф 31–32 недостаточно ширины листа.",
    "These specification forms require portrait A4.": "Для этих форм спецификации нужен книжный А4.",
    "The specification table requires the inner frame and a clear upper drawing area.":
        "Для таблицы спецификации нужна внутренняя рамка и свободное поле сверху.",
    "Field 33 needs a page at least 230 mm wide.": "Для графы 33 нужна ширина листа от 230 мм.",
    "The inner fields 31–32 do not fit the page.": "Графы 31–32 внутри рамки не помещаются.",
    "The selected SPDS side fields are too tall for the page.": "Боковые графы СПДС не помещаются по высоте.",
    "Choose a listed paper format in Standard forms mode.": "В режиме «Формы по ГОСТ» выберите формат из списка.",
}


def output_directory():
    # A frozen one-file app extracts its Python modules to a temporary directory.
    return Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent


class FrameGenerator:
    def __init__(self, root, destination):
        self.root = root
        self.destination = destination
        self.language = tk.StringVar(value="English")
        self.selection = {key: next(iter(values)) for key, _, values in CHOICES}
        self.selection.update(paper="A4", form="drawing")
        self.width = tk.StringVar(value="650")
        self.height = tk.StringVar(value="300")
        self.flags = {key: tk.BooleanVar(value=key in {"inner", "outer", "inventory", "top", "footer"})
                      for key, _ in CHECKBOXES}
        self.generated = None
        self.status = tk.StringVar()
        self.panel = None
        self.root.resizable(False, False)
        style = ttk.Style(root)
        for widget in ("TFrame", "TLabel", "TLabelframe", "TLabelframe.Label", "TCheckbutton"):
            style.configure(widget, background="#e9e9e9")
        root.configure(background="#e9e9e9")
        self.root.bind("<F5>", lambda _event: self.generate())
        self.draw()

    def translate(self, english, russian):
        return russian if self.language.get() == "Русский" else english

    def draw(self, *_):
        if self.panel is not None:
            self.panel.destroy()
        self.root.title(f"{self.translate('KiCad ESKD Frame Generator', 'Рамки ЕСКД для KiCad')} · {VERSION}")
        panel = self.panel = ttk.Frame(self.root, padding=16)
        panel.grid(sticky="nsew")
        panel.columnconfigure(1, weight=1)
        ttk.Label(panel, text="Language / Язык").grid(row=0, column=0, sticky="w")
        language = ttk.Combobox(panel, values=("Русский", "English"), textvariable=self.language, state="readonly", width=38)
        language.grid(row=0, column=1, sticky="ew")
        language.bind("<<ComboboxSelected>>", self.draw)
        self.pickers = {}
        for row, (key, label, values) in enumerate(CHOICES, 1):
            ttk.Label(panel, text=self.translate(*label)).grid(row=row, column=0, pady=3, padx=(0, 16), sticky="w")
            picker = ttk.Combobox(panel, values=[self.translate(*pair) for pair in values.values()], state="readonly", width=38)
            picker.current(list(values).index(self.selection[key]))
            picker.grid(row=row, column=1, sticky="ew")
            picker.bind("<<ComboboxSelected>>", lambda event, k=key, v=tuple(values): self.select(k, v[event.widget.current()]))
            self.pickers[key] = picker

        ttk.Label(panel, text=self.translate("Custom width × height (mm)", "Спецформат, Ш × В (мм)")).grid(row=8, column=0, sticky="w")
        sizes = ttk.Frame(panel)
        sizes.grid(row=8, column=1, sticky="w", pady=4)
        self.size_entries = []
        for value in (self.width, self.height):
            entry = ttk.Entry(sizes, textvariable=value, width=10)
            entry.pack(side="left", padx=(0, 6))
            self.size_entries.append(entry)

        fields = ttk.LabelFrame(panel, text=self.translate("Frame elements", "Элементы рамки"), padding=8)
        fields.grid(row=9, columnspan=2, sticky="ew", pady=(9, 0))
        self.field_widgets = {}
        for index, (key, label) in enumerate(CHECKBOXES):
            check = ttk.Checkbutton(fields, text=self.translate(*label), variable=self.flags[key])
            check.grid(row=index // 2, column=index % 2, padx=(0, 18), pady=1, sticky="w")
            self.field_widgets[key] = check

        actions = ttk.Frame(panel)
        actions.grid(row=10, columnspan=2, sticky="w", pady=(12, 6))
        self.generate_button = ttk.Button(actions, text=self.translate("Generate", "Сгенерировать"), command=self.generate)
        self.generate_button.pack(side="left", padx=(0, 8))
        self.copy_button = ttk.Button(actions, text=self.translate("Copy path", "Копировать путь"), command=self.copy_path,
                                      state="normal" if self.generated else "disabled")
        self.copy_button.pack(side="left")
        self.status_label = ttk.Label(panel, textvariable=self.status, wraplength=490)
        self.status_label.grid(row=11, columnspan=2, sticky="w")
        self.status.set(self.translate("Files are saved beside the application.", "Файлы сохраняются рядом с программой."))
        self.sync_options()

    def select(self, key, value):
        self.selection[key] = value
        if key == "form" and value in TABLE_FORMS:
            paper, orientation = TABLE_PAPER[value]
            self.selection.update(paper=paper, orientation=orientation)
            self.pickers["paper"].current(list(PAPER).index(paper))
            self.pickers["orientation"].current(int(orientation == "landscape"))
            self.flags["inner"].set(True)
            for flag in ("top", "27", "28", "29", "34", "footer_inside"):
                self.flags[flag].set(False)
        self.sync_options()

    def sync_options(self):
        standard = self.selection["rules"] == "standard"
        papers = tuple(PAPER) if standard else (*PAPER, self.translate("Custom", "Спецформат"))
        self.pickers["paper"].configure(values=papers)
        if standard and self.selection["paper"] == "custom":
            self.selection["paper"] = "A4"
            self.pickers["paper"].current(list(PAPER).index("A4"))
        if standard:
            self.selection["edition"] = "2023"
            self.pickers["edition"].current(0)
        custom = self.selection["paper"] == "custom"
        self.pickers["orientation"].configure(state="disabled" if custom else "readonly")
        for entry in self.size_entries:
            entry.configure(state="normal" if custom else "disabled")
        form = self.selection["form"]
        spds = form.startswith("spds-")
        specification = form in TABLE_FORMS
        self.pickers["paper"].configure(state="disabled" if specification else "readonly")
        if specification:
            self.pickers["orientation"].configure(state="disabled")
        if standard and not spds and self.selection["paper"] == "A4":
            self.selection["orientation"] = "portrait"
            self.pickers["orientation"].current(0)
            self.pickers["orientation"].configure(state="disabled")
        self.pickers["edition"].configure(state="disabled" if spds or standard else "readonly")
        self.pickers["top_position"].configure(state="disabled" if spds or specification or standard else "readonly")
        available_fields = {key: not spds for key in self.flags}
        available_fields.update(inner=True, inventory=True, footer=True, outer=True,
                                spds27=spds and form != "spds-6", approval=form in {"spds-3", "spds-5"})
        if specification:
            for key in ("inner", "top", "27", "28", "29", "30", "33", "34", "footer_inside", "zones"):
                available_fields[key] = False
        available_fields["30"] = (form.startswith("drawing") and form != "drawing-next"
                                  or form.startswith("text") and form != "text-next")
        available_fields["33"] = form.startswith("drawing")
        available_fields["35"] = not spds and form != "frame" and self.selection["edition"] == "2023"
        available_fields["footer_inside"] &= self.selection["edition"] == "2023"
        if standard:
            allowed = standard_fields(form)
            if self.selection["paper"] in {"A4", "A5"}:
                allowed -= {"zones", "33"}
            available_fields = {key: value and key in allowed for key, value in available_fields.items()}
        for key, available in available_fields.items():
            self.field_widgets[key].configure(state="normal" if available else "disabled")

    def generate(self):
        choices = {**self.selection, "width": self.width.get(), "height": self.height.get(),
                   **{key: flag.get() and "disabled" not in self.field_widgets[key].state()
                      for key, flag in self.flags.items()}}
        if self.selection["form"] in TABLE_FORMS:
            choices["inner"] = True
        choices["english"] = self.language.get() == "English"
        try:
            name, sheet, dimensions, variables = build_sheet(choices)
            self.generated = save_output(self.destination, name, sheet, dimensions, variables, choices["export"] == "project")
        except (OSError, ValueError) as error:
            self.generated = None
            self.copy_button.configure(state="disabled")
            if isinstance(error, OSError):
                message = self.translate("Check that the application folder is writable.", "Проверьте права записи в папку программы.")
            else:
                message = self.translate(str(error), ERRORS.get(str(error), str(error)))
            self.status.set(message)
            self.status_label.configure(foreground="#a80000")
            return
        self.copy_button.configure(state="normal")
        self.status_label.configure(foreground="")
        width, height = dimensions
        name = self.generated.name
        self.status.set(self.translate(f"Saved {name}\nKiCad page size {width:g} × {height:g} mm",
                                       f"Сохранено {name}\nРазмер листа в KiCad {width:g} × {height:g} мм"))

    def copy_path(self):
        if self.generated is not None:
            self.root.clipboard_clear()
            self.root.clipboard_append(str(self.generated))
            self.status.set(self.translate("Path copied.", "Путь скопирован."))


def main():
    window = tk.Tk()
    FrameGenerator(window, output_directory())
    window.mainloop()


if __name__ == "__main__":
    main()
