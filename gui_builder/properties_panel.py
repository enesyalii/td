"""Property editor panel for selected widgets."""

from __future__ import annotations

import tkinter as tk
from tkinter import colorchooser, filedialog, ttk
from typing import Callable

from gui_builder.models import MenuItem, Project, WidgetNode
from gui_builder.widgets import PROPERTY_FIELDS


class PropertiesPanel(ttk.LabelFrame):
  def __init__(
    self,
    master: tk.Misc,
    project: Project,
    on_widget_changed: Callable[[WidgetNode], None],
    on_project_settings_changed: Callable[[], None],
  ) -> None:
    super().__init__(master, text="Properties")
    self.project = project
    self.on_widget_changed = on_widget_changed
    self.on_project_settings_changed = on_project_settings_changed
    self.current_widget: WidgetNode | None = None
    self._fields: dict[str, tk.Variable] = {}

    self.notebook = ttk.Notebook(self)
    self.notebook.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

    self.widget_tab = ttk.Frame(self.notebook)
    self.project_tab = ttk.Frame(self.notebook)
    self.menu_tab = ttk.Frame(self.notebook)
    self.notebook.add(self.widget_tab, text="Widget")
    self.notebook.add(self.project_tab, text="Window")
    self.notebook.add(self.menu_tab, text="Menu")

    self.widget_frame = ttk.Frame(self.widget_tab)
    self.widget_frame.pack(fill=tk.BOTH, expand=True)
    self.menu_listbox = tk.Listbox(self.menu_tab, height=8)
    self.menu_listbox.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
    menu_buttons = ttk.Frame(self.menu_tab)
    menu_buttons.pack(fill=tk.X, padx=6, pady=(0, 6))
    ttk.Button(menu_buttons, text="Add Item", command=self._add_menu_item).pack(side=tk.LEFT, padx=2)
    ttk.Button(menu_buttons, text="Add Separator", command=self._add_menu_separator).pack(side=tk.LEFT, padx=2)
    ttk.Button(menu_buttons, text="Remove", command=self._remove_menu_item).pack(side=tk.LEFT, padx=2)

    self._build_project_tab()
    self.show_widget(None)

  def set_project(self, project: Project) -> None:
    self.project = project
    self._load_project_fields()
    self.show_widget(None)

  def show_widget(self, widget: WidgetNode | None) -> None:
    self.current_widget = widget
    for child in self.widget_frame.winfo_children():
      child.destroy()
    self._fields.clear()

    if not widget:
      ttk.Label(self.widget_frame, text="Select a widget to edit its properties.").pack(
        anchor="w", padx=8, pady=8
      )
      self._refresh_menu_tab()
      return

    ttk.Label(self.widget_frame, text=f"Type: {widget.widget_type}", font=("Segoe UI", 10, "bold")).pack(
      anchor="w", padx=8, pady=(8, 4)
    )

    fields = PROPERTY_FIELDS["common"] + PROPERTY_FIELDS.get(widget.widget_type, [])
    for name, field_type in fields:
      self._add_field(name, field_type, widget)

    self._refresh_menu_tab()

  def _build_project_tab(self) -> None:
    container = ttk.Frame(self.project_tab)
    container.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
    self.project_fields: dict[str, tk.Variable] = {
      "name": tk.StringVar(value=self.project.name),
      "window_title": tk.StringVar(value=self.project.window_title),
      "window_width": tk.IntVar(value=self.project.window_width),
      "window_height": tk.IntVar(value=self.project.window_height),
      "background": tk.StringVar(value=self.project.background),
    }
    for label, key in [
      ("Project Name", "name"),
      ("Window Title", "window_title"),
      ("Width", "window_width"),
      ("Height", "window_height"),
      ("Background", "background"),
    ]:
      row = ttk.Frame(container)
      row.pack(fill=tk.X, pady=3)
      ttk.Label(row, text=label, width=14).pack(side=tk.LEFT)
      entry = ttk.Entry(row, textvariable=self.project_fields[key])
      entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
      entry.bind("<FocusOut>", lambda _e: self._apply_project_settings())
      if key == "background":
        ttk.Button(row, text="Pick", command=self._pick_project_bg).pack(side=tk.LEFT, padx=4)

  def _load_project_fields(self) -> None:
    self.project_fields["name"].set(self.project.name)
    self.project_fields["window_title"].set(self.project.window_title)
    self.project_fields["window_width"].set(self.project.window_width)
    self.project_fields["window_height"].set(self.project.window_height)
    self.project_fields["background"].set(self.project.background)

  def _apply_project_settings(self) -> None:
    self.project.name = self.project_fields["name"].get()
    self.project.window_title = self.project_fields["window_title"].get()
    self.project.window_width = max(200, int(self.project_fields["window_width"].get()))
    self.project.window_height = max(150, int(self.project_fields["window_height"].get()))
    self.project.background = self.project_fields["background"].get()
    self.on_project_settings_changed()

  def _pick_project_bg(self) -> None:
    color = colorchooser.askcolor(initialcolor=self.project.background)
    if color and color[1]:
      self.project_fields["background"].set(color[1])
      self._apply_project_settings()

  def _add_field(self, name: str, field_type: str, widget: WidgetNode) -> None:
    row = ttk.Frame(self.widget_frame)
    row.pack(fill=tk.X, padx=8, pady=3)
    ttk.Label(row, text=name, width=14).pack(side=tk.LEFT)

    if name in {"x", "y", "width", "height"}:
      var: tk.Variable = tk.IntVar(value=getattr(widget, name))
    else:
      var = tk.StringVar(value=str(widget.properties.get(name, "")))

    self._fields[name] = var
    entry = ttk.Entry(row, textvariable=var)
    entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
    entry.bind("<FocusOut>", lambda _e, key=name: self._apply_widget_field(key))
    entry.bind("<Return>", lambda _e, key=name: self._apply_widget_field(key))

    if field_type == "color":
      ttk.Button(row, text="Pick", command=lambda key=name: self._pick_color(key)).pack(side=tk.LEFT, padx=4)
    if field_type == "file":
      ttk.Button(row, text="Browse", command=lambda key=name: self._browse_file(key)).pack(side=tk.LEFT, padx=4)

  def _apply_widget_field(self, name: str) -> None:
    if not self.current_widget:
      return
    widget = self.current_widget
    var = self._fields[name]
    if name in {"x", "y", "width", "height"}:
      value = int(var.get())
      setattr(widget, name, max(0, value))
    else:
      raw = var.get()
      if name in {"from_", "to", "borderwidth"}:
        try:
          widget.properties[name] = int(raw)
        except ValueError:
          widget.properties[name] = raw
      else:
        widget.properties[name] = raw
    self.on_widget_changed(widget)

  def _pick_color(self, name: str) -> None:
    if not self.current_widget:
      return
    initial = self.current_widget.properties.get(name, "#ffffff")
    color = colorchooser.askcolor(initialcolor=initial)
    if color and color[1]:
      self._fields[name].set(color[1])
      self._apply_widget_field(name)

  def _browse_file(self, name: str) -> None:
    path = filedialog.askopenfilename(
      title="Select Image",
      filetypes=[("Image files", "*.png *.gif *.ppm *.pgm"), ("All files", "*.*")],
    )
    if path:
      self._fields[name].set(path)
      self._apply_widget_field(name)

  def _refresh_menu_tab(self) -> None:
    self.menu_listbox.delete(0, tk.END)
    widget = self.current_widget
    if not widget or widget.widget_type != "Menubutton":
      self.menu_listbox.insert(tk.END, "Select a Menubutton to edit menu items.")
      return
    for item in widget.menu_items:
      if item.separator:
        self.menu_listbox.insert(tk.END, "──────── separator ────────")
      else:
        label = item.label
        if item.command:
          label += f"  →  {item.command}"
        self.menu_listbox.insert(tk.END, label)

  def _add_menu_item(self) -> None:
    if self.current_widget and self.current_widget.widget_type == "Menubutton":
      self.current_widget.menu_items.append(MenuItem(label="New Item", command="on_menu_action"))
      self.on_widget_changed(self.current_widget)
      self._refresh_menu_tab()

  def _add_menu_separator(self) -> None:
    if self.current_widget and self.current_widget.widget_type == "Menubutton":
      self.current_widget.menu_items.append(MenuItem(separator=True))
      self.on_widget_changed(self.current_widget)
      self._refresh_menu_tab()

  def _remove_menu_item(self) -> None:
    if not self.current_widget or self.current_widget.widget_type != "Menubutton":
      return
    selection = self.menu_listbox.curselection()
    if not selection:
      return
    index = selection[0]
    if 0 <= index < len(self.current_widget.menu_items):
      del self.current_widget.menu_items[index]
      self.on_widget_changed(self.current_widget)
      self._refresh_menu_tab()
