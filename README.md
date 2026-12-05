# KiCad ESKD Frame Generator

A small Python and Tkinter desktop application for creating KiCad drawing sheets. Version **0.0.3-alpha.1**.

## Generate a frame

1. Choose a paper format and orientation, or enter a custom width and height in millimetres.
2. Choose a main title block or select **None**. Use the checkboxes to select the inner frame, outer outline, side fields, upper fields, footer or coordinate zones. You can generate an outer outline alone for a drawing that already has a frame drawn on it.
3. Choose an output and click **Generate** or press `F5`. Files are saved beside the executable, or beside `app.py` when running from source. **Copy path** copies the path for the KiCad file dialog. Repeated exports receive a numeric suffix.

| Output | Use in KiCad |
| --- | --- |
| **Worksheet for an existing KiCad drawing** | Open the Schematic Editor or PCB Editor. In **File → Page Settings**, set the reported paper dimensions and choose the generated `.kicad_wks` file. |
| **KiCad project with the selected page size** | Open the generated `.kicad_pro`. The schematic has the requested size and loads the worksheet from the same folder. The project also includes an empty board when the page fits the KiCad 10 PCB Editor's 1219.2 mm maximum side length. Keep the project files together when copying them. |

The worksheet uses corner-relative coordinates so its contents stay aligned with the page in KiCad. The program checks whether the selected blocks fit the current page. The selected edition controls the main title block layout. The user controls which optional fields to include and where to put the upper fields.

In a generated project, additional `ESKD_*` values can be edited as KiCad project text variables. Standalone worksheets use standard KiCad title-block metadata and keep other values editable in the Drawing Sheet Editor.

## Replace the built-in KiCad frame

1. In the Schematic Editor or PCB Editor, open **File → Page Settings**. Set the paper size and select your generated `.kicad_wks` file under **Drawing Sheet**. The custom worksheet replaces the built-in worksheet.
2. If your frame is already drawn as graphics in the design and you just need the outer paper outline, choose `a4-outline-only.kicad_wks` from the catalog or generate an outline-only worksheet for the required size.
3. To print only the graphics in your design, clear **Print drawing sheet** in **File → Print**. For plot exports, clear **Plot drawing sheet**. Leave the option enabled when the selected worksheet supplies your frame or outer outline.

See the KiCad manuals for the [Schematic Editor](https://docs.kicad.org/10.0/en/eeschema/eeschema.html#sheet-title-block) and [PCB Editor](https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html#sheet-title-block).

## Layout modes

- **Free layout** exposes independent frame and field controls where the selected form supports them. Placement and size checks still apply.
- **Standard forms** uses fixed presets for the implemented forms. Select the document form and sheet role. The available controls only cover supported variations. A preset does not check the content of a finished drawing or a customer's internal rules.

The catalog includes ESKD title blocks 1, 2, 2a and 2b, portrait A4 specification forms 1 and 1a (GOST R 2.106-2019), and SPDS title blocks 3–6 (GOST R 21.101-2026, Appendix E). SPDS form 4 includes mass and scale. Forms 3, 5 and 6 have their own layouts. SPDS side fields 20–22 and the approval table are separate from the similarly numbered ESKD fields. This catalog does not cover every engineering schedule, customer form or sector-specific standard.

The PCB drawing and enclosure assembly presets use the ESKD forms 1 and 2a and set a starting document title in a generated KiCad project. Select an SPDS form for construction documentation.

The alpha adds stand-alone lists of elements with optional zones (GOST 2.701-2008), a change record based on form 3 (GOST R 2.503-2023), and blank registers and text-document presets (GOST R 2.106-2019). The app produces page layouts and empty tables. Enter document and component data in KiCad. Organization-specific approval sheets, additional schedules, and the landscape specification table require separate layouts.

## Template catalog and feedback

The catalog archive has two directories. `drawing-sheets` contains `.kicad_wks` files for **File → Page Settings**. `project-templates` contains projects for **File → New Project from Template**. Each catalog README lists the page sizes. Drawing sheets use Russian labels in both interface languages. Coordinate-zone letters follow GOST R 2.104-2023.

To regenerate the catalog, run `python catalog.py <new-folder>`.

[Report a bug](https://github.com/earendel-dev/bug-reports/issues/new?template=bug.yml) and select `kicad-eskd-frame-generator`.

Field 25 records the designation of the document in which the component's documentation was first used. Set `ESKD_G25` in a generated project when the first application is an assembly. Field 26 repeats the current document's own designation. Use fields 27–30 for government customer information when the approval process requires them. Organization-defined fields 36–41 are outside this catalog.

## Run and build

- **Windows 10/11 x64:** run `dist/windows/kicad-eskd-frame-generator.exe`.
- **Linux x86-64:** run `dist/linux/kicad-eskd-frame-generator`. The bundled build targets Ubuntu 24.04 or a compatible system. A graphical desktop display is required.
- **From source:** run `python app.py` using Python 3.10 or newer with Tkinter. On Debian and Ubuntu, Tkinter is provided by `python3-tk`.

Build on the target operating system with a Python environment that includes Tkinter:

```sh
python -m pip install -r requirements-build.txt
python build.py
```

The worksheet geometry is based on the existing KiCad10 ESKD generator included under the MIT license.
