"""Main application window for the Tkinter GUI Builder."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from gui_builder.canvas_editor import CanvasEditor
from gui_builder.code_generator import export_project, generate_code
from gui_builder.models import Project
from gui_builder.project_io import load_project, save_project
from gui_builder.properties_panel import PropertiesPanel
from gui_builder.widgets import WIDGET_TYPES


class GuiBuilderApp:
  def __init__(self, root: tk.Tk) -> None:
    self.root = root
    self.root.title("Tkinter GUI Builder")
    self.root.geometry("1280x800")
    self.root.minsize(1000, 650)

    self.project = Project()
    self.project_path: Path | None = None
    self._preview_process: subprocess.Popen | None = None

    self._build_toolbar()
    self._build_layout()
    self._build_menu()
    self._bind_shortcuts()
    self._set_status("Ready")

  def _build_menu(self) -> None:
    menubar = tk.Menu(self.root)
    self.root.config(menu=menubar)

    file_menu = tk.Menu(menubar, tearoff=0)
    menubar.add_cascade(label="File", menu=file_menu)
    file_menu.add_command(label="New Project", accelerator="Ctrl+N", command=self.new_project)
    file_menu.add_command(label="Open Project...", accelerator="Ctrl+O", command=self.open_project)
    file_menu.add_command(label="Save Project", accelerator="Ctrl+S", command=self.save_project)
    file_menu.add_command(label="Save Project As...", command=self.save_project_as)
    file_menu.add_separator()
    file_menu.add_command(label="Export Python...", accelerator="Ctrl+E", command=self.export_code)
    file_menu.add_separator()
    file_menu.add_command(label="Exit", command=self.root.quit)

    edit_menu = tk.Menu(menubar, tearoff=0)
    menubar.add_cascade(label="Edit", menu=edit_menu)
    edit_menu.add_command(label="Duplicate", command=self.canvas.duplicate_selected)
    edit_menu.add_command(label="Copy", command=self.canvas.copy_selected)
    edit_menu.add_command(label="Paste", command=self.canvas.paste_clipboard)
    edit_menu.add_separator()
    edit_menu.add_command(label="Delete", command=self.canvas.delete_selected)

    run_menu = tk.Menu(menubar, tearoff=0)
    menubar.add_cascade(label="Run", menu=run_menu)
    run_menu.add_command(label="Preview GUI", accelerator="F5", command=self.preview_gui)

    help_menu = tk.Menu(menubar, tearoff=0)
    menubar.add_cascade(label="Help", menu=help_menu)
    help_menu.add_command(label="About", command=self.show_about)

  def _build_toolbar(self) -> None:
    toolbar = ttk.Frame(self.root, padding=(6, 4))
    toolbar.pack(fill=tk.X)

    actions = [
      ("New", self.new_project),
      ("Open", self.open_project),
      ("Save", self.save_project),
      ("Preview", self.preview_gui),
      ("Export", self.export_code),
    ]
    for label, command in actions:
      ttk.Button(toolbar, text=label, command=command).pack(side=tk.LEFT, padx=2)

    ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8)

    ttk.Button(toolbar, text="Duplicate", command=lambda: self.canvas.duplicate_selected()).pack(side=tk.LEFT, padx=2)
    ttk.Button(toolbar, text="Delete", command=lambda: self.canvas.delete_selected()).pack(side=tk.LEFT, padx=2)

    self.status_var = tk.StringVar(value="Ready")
    ttk.Label(toolbar, textvariable=self.status_var).pack(side=tk.RIGHT, padx=8)

  def _build_layout(self) -> None:
    paned = ttk.Panedwindow(self.root, orient=tk.HORIZONTAL)
    paned.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

    toolbox = ttk.LabelFrame(paned, text="Toolbox", width=180)
    paned.add(toolbox, weight=0)

    for widget_type in WIDGET_TYPES:
      ttk.Button(
        toolbox,
        text=widget_type,
        command=lambda wt=widget_type: self.canvas.add_widget(wt),
      ).pack(fill=tk.X, padx=8, pady=3)

    center = ttk.Frame(paned)
    paned.add(center, weight=3)
    center.rowconfigure(0, weight=1)
    center.columnconfigure(0, weight=1)

    self.properties = PropertiesPanel(
      paned,
      self.project,
      on_widget_changed=self._on_widget_updated,
      on_project_settings_changed=self._on_project_settings_updated,
    )

    self.canvas = CanvasEditor(
      center,
      self.project,
      on_selection_changed=self.properties.show_widget,
      on_project_changed=self._mark_dirty,
    )
    self.canvas.grid(row=0, column=0, sticky="nsew")

    paned.add(self.properties, weight=1)

  def _bind_shortcuts(self) -> None:
    self.root.bind_all("<Control-n>", lambda _e: self.new_project())
    self.root.bind_all("<Control-o>", lambda _e: self.open_project())
    self.root.bind_all("<Control-s>", lambda _e: self.save_project())
    self.root.bind_all("<Control-e>", lambda _e: self.export_code())
    self.root.bind_all("<F5>", lambda _e: self.preview_gui())
    self.root.bind_all("<Delete>", lambda _e: self.canvas.delete_selected())

  def _set_status(self, message: str) -> None:
    self.status_var.set(message)

  def _mark_dirty(self) -> None:
    title = f"Tkinter GUI Builder - {self.project.name}"
    if self.project_path:
      title += f" ({self.project_path.name})"
    self.root.title(title + " *")

  def _on_widget_updated(self, widget) -> None:
    self.canvas.update_widget(widget)
    self.properties.show_widget(widget)

  def _on_project_settings_updated(self) -> None:
    self.canvas.redraw()
    self._mark_dirty()

  def new_project(self) -> None:
    self.project = Project()
    self.project_path = None
    self.canvas.set_project(self.project)
    self.properties.set_project(self.project)
    self.root.title("Tkinter GUI Builder - Untitled")
    self._set_status("Created new project")

  def open_project(self) -> None:
    path = filedialog.askopenfilename(
      title="Open Project",
      filetypes=[("GUI Builder Project", "*.tgbuild"), ("JSON files", "*.json"), ("All files", "*.*")],
    )
    if not path:
      return
    try:
      self.project = load_project(Path(path))
      self.project_path = Path(path)
      self.canvas.set_project(self.project)
      self.properties.set_project(self.project)
      self.root.title(f"Tkinter GUI Builder - {self.project.name}")
      self._set_status(f"Opened {Path(path).name}")
    except Exception as exc:
      messagebox.showerror("Open Failed", str(exc))

  def save_project(self) -> None:
    if not self.project_path:
      return self.save_project_as()
    save_project(self.project, self.project_path)
    self.root.title(f"Tkinter GUI Builder - {self.project.name} ({self.project_path.name})")
    self._set_status(f"Saved {self.project_path.name}")

  def save_project_as(self) -> None:
    path = filedialog.asksaveasfilename(
      title="Save Project",
      defaultextension=".tgbuild",
      filetypes=[("GUI Builder Project", "*.tgbuild"), ("JSON files", "*.json")],
    )
    if not path:
      return
    self.project_path = Path(path)
    self.project.name = Path(path).stem
    save_project(self.project, self.project_path)
    self.root.title(f"Tkinter GUI Builder - {self.project.name} ({self.project_path.name})")
    self._set_status(f"Saved {self.project_path.name}")

  def export_code(self) -> None:
    path = filedialog.asksaveasfilename(
      title="Export Python Code",
      defaultextension=".py",
      filetypes=[("Python files", "*.py")],
    )
    if not path:
      return
    export_project(self.project, Path(path))
    self._set_status(f"Exported code to {Path(path).name}")
    messagebox.showinfo("Export Complete", f"Python code saved to:\n{path}")

  def preview_gui(self) -> None:
    if self._preview_process and self._preview_process.poll() is None:
      messagebox.showinfo("Preview", "A preview window is already running.")
      return
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as handle:
      handle.write(generate_code(self.project))
      temp_path = handle.name
    try:
      self._preview_process = subprocess.Popen([sys.executable, temp_path])
      self._set_status("Preview launched")
    except OSError as exc:
      messagebox.showerror("Preview Failed", str(exc))

  def show_about(self) -> None:
    messagebox.showinfo(
      "About Tkinter GUI Builder",
      "Tkinter GUI Builder\n\n"
      "Design Tkinter interfaces visually with drag-and-drop widgets,\n"
      "right-click menus, image support, menu builders, and Python export.",
    )


def run_app() -> None:
  root = tk.Tk()
  try:
    style = ttk.Style(root)
    if "clam" in style.theme_names():
      style.theme_use("clam")
  except tk.TclError:
    pass
  GuiBuilderApp(root)
  root.mainloop()
