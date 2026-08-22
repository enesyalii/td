# Tkinter GUI Builder

A visual drag-and-drop editor for building Tkinter desktop applications. Design windows, add widgets, configure right-click menus, attach images, and export runnable Python code.

## Features

- **Visual canvas** with drag, resize, and layer ordering
- **Toolbox** with 16 widget types (Button, Label, Entry, Text, Frame, Menubutton, ImageLabel, and more)
- **Right-click context menus** on the canvas for add, copy, paste, duplicate, delete, and image selection
- **Action toolbar** for New, Open, Save, Preview, and Export
- **Property editor** for widget and window settings
- **Menu builder** for Menubutton dropdown items and separators
- **Image support** via ImageLabel widgets (PNG, GIF, PPM)
- **Python export** and live preview of generated GUIs
- **Project files** saved as `.tgbuild` JSON

## Run from source

```bash
python main.py
```

## Build Windows executable and NSIS installer

### On Windows

```bat
build.bat
```

### Cross-platform helper

```bash
python build.py
```

This produces:

- `dist/TkinterGuiBuilder.exe` (standalone app via PyInstaller)
- `dist/TkinterGuiBuilder-Setup.exe` (NSIS installer, when `makensis` is available)

### Requirements

- Python 3.10+
- [PyInstaller](https://pyinstaller.org/)
- [NSIS](https://nsis.sourceforge.io/) for the setup executable

## Usage

1. Add widgets from the toolbox or right-click the canvas.
2. Drag widgets to position them; drag the blue handle to resize.
3. Right-click widgets for edit actions, menu items, or image selection.
4. Edit properties in the right panel (Widget, Window, and Menu tabs).
5. Click **Preview** to run the generated GUI.
6. Click **Export** to save a `.py` file you can run anywhere with Python and Tkinter.

## Project structure

```
gui_builder/
  app.py              Main window and menus
  canvas_editor.py    Design surface
  properties_panel.py Property editor
  code_generator.py   Python code export
  models.py           Project data models
  widgets.py          Widget definitions
main.py               Entry point
installer.nsi         NSIS installer script
gui_builder.spec      PyInstaller spec
build.bat             Windows build script
```
