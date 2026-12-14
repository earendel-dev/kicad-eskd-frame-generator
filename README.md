# KiCad ESKD Frame Generator

A small Python and Tkinter desktop application for creating KiCad drawing sheets. Version **0.0.3-alpha.7**.

## Generate a frame

1. Choose a paper format and orientation, or enter a custom width and height from 25.4 to 3048 mm.
2. Choose a main title block or select **None**. Use the checkboxes to select the inner frame, outer outline, side fields, upper fields, footer or coordinate zones. You can generate an outer outline alone for a drawing that already has a frame drawn on it.
3. Choose an output and click **Generate** or press `F5`. Standalone worksheets and new projects go beside the executable, or beside `app.py` when running from source. **Copy path** copies the worksheet path. Repeated exports receive a numeric suffix.

| Output | Use in KiCad |
| --- | --- |
| **Attach editable worksheet** | Close the document in KiCad and select its `.kicad_sch` or `.kicad_pcb`. The generator saves the worksheet next to it, connects it through the matching `.kicad_pro`, and adds any missing field variables. Reopen the document and check the page size in **File → Page Settings**. |
| **Standalone worksheet** | In **File → Page Settings**, set the reported paper size and choose the generated `.kicad_wks`. Edit additional fields by item name in the Drawing Sheet Editor. |
| **New KiCad project** | Open the generated `.kicad_pro`. The schematic has the requested size and loads the worksheet from the same folder. The project also includes an empty board when the page fits the KiCad 10 PCB Editor's 1219.2 mm maximum side length. Keep the project files together when copying them. |

The worksheet uses corner-relative coordinates so its contents stay aligned with the page in KiCad. The program checks whether the selected blocks fit the current page. The selected edition controls the main title block layout. The user controls which optional fields to include and where to put the upper fields.

## ESKD field guide

![ESKD form 1 with fields 1–35 and their KiCad data sources](docs/eskd-fields.svg)

The diagram uses English labels. The generated title blocks use Russian labels in both interface languages.

### Title wrapping

Enter the title in **File → Page Settings → Title** in KiCad 10. For example, `Example module assembly with two indicator lights` wraps onto three lines as shown above. The worksheet updates when you edit the title. For an existing project, attach a newly generated worksheet first.

**Wrap title by words (1)** is on by default for forms 1 and 2. Titles of four or more words use up to four lines. A three-word Russian schematic type at the end of the title gets two lines of its own. The worksheet counts words, so KiCad may still compress long words. To control the line breaks yourself, type a literal `\n` between lines, as in `Sample module\nAssembly drawing`. If a title contains a straight apostrophe (`'`), turn off wrapping before generating the worksheet.

### Where to enter field values

In an attached or generated project, open **Schematic Setup → Text Variables** or **Board Setup → Text Variables** for the fields shown in green. For a standalone worksheet, use the Drawing Sheet Editor to edit those fields by item name.

| Fields | How to fill them in |
| --- | --- |
| 1, 2, 9, 26, 35 | In **File → Page Settings**, enter the title (1), designation in **Comment 1** (2 and 26), company (9) and revision (35). |
| 3–6 | Set material in `ESKD_G3`, status letters from left to right in `ESKD_G4_1` through `ESKD_G4_3`, mass in `ESKD_G5` and scale in `ESKD_G6`. |
| 7, 8 | Leave `ESKD_G7` and `ESKD_G8` set to `auto` for sheet number and sheet count. GOST mode leaves the sheet number blank on single-sheet documents. Enter a fixed number to override it or clear the variable to leave the field blank. |
| 10–13 | Enter role, name, signature and date. Rows run from `_1` at the top to `_6` at the bottom. Form 2 skips `_3`. For example, `ESKD_G11_1` holds the designer’s name and `ESKD_G13_2` holds the review date. |
| 14–18, 33 | Enter change number, sheet, document number, signature, date and zone. Row `_1` is directly above the column headings. Subsequent rows run upward. Use `ESKD_G16_1` for the first change document number. |
| 19–25, 27–32, 34 | Use the field number after `ESKD_G`. For example, `ESKD_G19` holds the original inventory number and `ESKD_G25` identifies the document of first use. The generator fills in the paper format in `ESKD_G32`. |

### Fonts and text size

Select GOST drawing type A or B, upright or inclined, and choose heights for small fields, names and larger fields, and designations. GOST mode defaults to inclined type B and heights 2.5, 3.5 and 5 mm. KiCad reduces text as needed to fit each field. Install the OpenGost Type A TT and Type B TT fonts before opening the worksheets in KiCad 10. [OpenGost distribution](https://packagehub.suse.com/packages/opengost-fonts/)

## Replace the built-in KiCad frame

1. In the Schematic Editor or PCB Editor, open **File → Page Settings**. Set the paper size and select your generated `.kicad_wks` file under **Drawing Sheet**. The custom worksheet replaces the built-in worksheet.
2. If the drawing already contains its own frame as graphics, select **Outer sheet outline only** and choose the paper size. This worksheet contributes just one border at the paper edge.
3. To print only the graphics in your design, clear **Print drawing sheet** in **File → Print**. For plot exports, clear **Plot drawing sheet**. Leave the option enabled when the selected worksheet supplies your frame or outer outline.

See the KiCad manuals for the [Schematic Editor](https://docs.kicad.org/10.0/en/eeschema/eeschema.html#sheet-title-block) and [PCB Editor](https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html#sheet-title-block).

## Layout modes

- **GOST** starts with the 2006 edition. It includes paired fields 19–25 in the binding margin, repeated designation (26), and fields above the main title block. Select **1 — electrical schematic (E3)** and A1 for the corresponding schematic layout. The 2023 edition is also available. [GOST 2.104-2006, forms 1, 2 and 2a](https://zctc.ru/files/GOST_2.104-2006_ESKD._Osnovnye_nadpisi.pdf#page=11)
- **Non-GOST** exposes independent frame and field controls where the selected form supports them. Placement and size checks still apply.

The release catalog covers ESKD title blocks 1, 2, 2a and 2b in both editions, including the A1 electrical schematic and drawing in form 1 under GOST 2.104-2006. The generator also offers blank specification sheets and SPDS title block layouts. SPDS form 4 includes mass and scale. Forms 3, 5 and 6 have their own layouts. SPDS side fields 20–22 and the approval table are separate from the similarly numbered ESKD fields. This catalog does not cover every engineering schedule, customer form or sector-specific standard.

The PCB drawing and enclosure assembly presets use the ESKD forms 1 and 2a and set a starting document title in a generated KiCad project. Select an SPDS form for construction documentation.

The alpha adds stand-alone lists of elements with optional zones (GOST 2.701-2008), a change record based on form 3 (GOST R 2.503-2023), and blank registers and text-document presets (GOST R 2.106-2019). The app produces page layouts and empty tables. Enter document and component data in KiCad. Organization-specific approval sheets, additional schedules, and the landscape specification table require separate layouts.

## Template catalog and feedback

The catalog archive has two directories. `drawing-sheets` contains `.kicad_wks` files for **File → Page Settings**. `project-templates` contains projects for **File → New Project from Template**. Each catalog README lists the page sizes. Drawing sheets use Russian labels in both interface languages. Project templates leave document names, designations, organization names, signatures, and inventory values blank.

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
