"""Design canvas for placing and editing widgets."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Callable

from gui_builder.models import MenuItem, Project, WidgetNode
from gui_builder.widgets import create_widget


class CanvasEditor(tk.Frame):
  def __init__(
    self,
    master: tk.Misc,
    project: Project,
    on_selection_changed: Callable[[WidgetNode | None], None],
    on_project_changed: Callable[[], None],
  ) -> None:
    super().__init__(master)
    self.project = project
    self.on_selection_changed = on_selection_changed
    self.on_project_changed = on_project_changed
    self.selected_id: str | None = None
    self.drag_start: tuple[int, int] | None = None
    self.resize_mode: str | None = None
    self.clipboard: WidgetNode | None = None
    self._photo_cache: dict[str, tk.PhotoImage] = {}

    self.canvas = tk.Canvas(self, bg="#e8e8e8", highlightthickness=0)
    h_scroll = tk.Scrollbar(self, orient=tk.HORIZONTAL, command=self.canvas.xview)
    v_scroll = tk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
    self.canvas.configure(xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set)

    self.canvas.grid(row=0, column=0, sticky="nsew")
    v_scroll.grid(row=0, column=1, sticky="ns")
    h_scroll.grid(row=1, column=0, sticky="ew")
    self.grid_rowconfigure(0, weight=1)
    self.grid_columnconfigure(0, weight=1)

    self.canvas.bind("<ButtonPress-1>", self._on_press)
    self.canvas.bind("<B1-Motion>", self._on_drag)
    self.canvas.bind("<ButtonRelease-1>", self._on_release)
    self.canvas.bind("<Button-3>", self._on_right_click)
    self.canvas.bind("<Double-Button-1>", self._on_double_click)

    self.redraw()

  def set_project(self, project: Project) -> None:
    self.project = project
    self.selected_id = None
    self._photo_cache.clear()
    self.redraw()
    self.on_selection_changed(None)

  def get_selected(self) -> WidgetNode | None:
    if not self.selected_id:
      return None
    return self.project.find_widget(self.selected_id)

  def add_widget(self, widget_type: str) -> None:
    widget = create_widget(widget_type, x=40, y=40 + len(self.project.widgets) * 12)
    self.project.widgets.append(widget)
    self.selected_id = widget.id
    self.redraw()
    self.on_selection_changed(widget)
    self.on_project_changed()

  def delete_selected(self) -> None:
    widget = self.get_selected()
    if not widget:
      return
    self.project.widgets = [item for item in self.project.widgets if item.id != widget.id]
    self.selected_id = None
    self.redraw()
    self.on_selection_changed(None)
    self.on_project_changed()

  def duplicate_selected(self) -> None:
    widget = self.get_selected()
    if not widget:
      return
    from copy import deepcopy

    clone = deepcopy(widget)
    clone.id = create_widget(widget.widget_type).id
    clone.x += 20
    clone.y += 20
    self.project.widgets.append(clone)
    self.selected_id = clone.id
    self.redraw()
    self.on_selection_changed(clone)
    self.on_project_changed()

  def copy_selected(self) -> None:
    widget = self.get_selected()
    if widget:
      from copy import deepcopy

      self.clipboard = deepcopy(widget)

  def paste_clipboard(self) -> None:
    if not self.clipboard:
      return
    from copy import deepcopy

    clone = deepcopy(self.clipboard)
    clone.id = create_widget(clone.widget_type).id
    clone.x += 20
    clone.y += 20
    self.project.widgets.append(clone)
    self.selected_id = clone.id
    self.redraw()
    self.on_selection_changed(clone)
    self.on_project_changed()

  def bring_forward(self) -> None:
    widget = self.get_selected()
    if not widget:
      return
    widgets = self.project.widgets
    index = next(i for i, item in enumerate(widgets) if item.id == widget.id)
    if index < len(widgets) - 1:
      widgets[index], widgets[index + 1] = widgets[index + 1], widgets[index]
      self.redraw()
      self.on_project_changed()

  def send_backward(self) -> None:
    widget = self.get_selected()
    if not widget:
      return
    widgets = self.project.widgets
    index = next(i for i, item in enumerate(widgets) if item.id == widget.id)
    if index > 0:
      widgets[index], widgets[index - 1] = widgets[index - 1], widgets[index]
      self.redraw()
      self.on_project_changed()

  def add_menu_item(self, separator: bool = False) -> None:
    widget = self.get_selected()
    if not widget or widget.widget_type != "Menubutton":
      return
    if separator:
      widget.menu_items.append(MenuItem(separator=True))
    else:
      widget.menu_items.append(MenuItem(label="New Item", command="on_menu_action"))
    self.redraw()
    self.on_project_changed()
    self.on_selection_changed(widget)

  def update_widget(self, widget: WidgetNode) -> None:
    self.redraw()
    self.on_project_changed()

  def redraw(self) -> None:
    self.canvas.delete("all")
    width = max(self.project.window_width + 200, 1000)
    height = max(self.project.window_height + 200, 700)
    self.canvas.configure(scrollregion=(0, 0, width, height))

    self.canvas.create_rectangle(
      20,
      20,
      20 + self.project.window_width,
      20 + self.project.window_height,
      fill=self.project.background,
      outline="#666666",
      width=2,
      tags=("window_frame",),
    )
    self.canvas.create_text(
      24,
      12,
      text=f"Window: {self.project.window_title}",
      anchor="w",
      fill="#333333",
      font=("Segoe UI", 9, "bold"),
    )

    for widget in self.project.widgets:
      self._draw_widget(widget)

  def _draw_widget(self, widget: WidgetNode) -> None:
    x1 = 20 + widget.x
    y1 = 20 + widget.y
    x2 = x1 + widget.width
    y2 = y1 + widget.height
    tag = f"widget:{widget.id}"
    selected = widget.id == self.selected_id
    outline = "#2563eb" if selected else "#888888"
    width = 2 if selected else 1

    props = widget.properties
    if widget.widget_type in {"Frame", "LabelFrame", "Canvas"}:
      fill = props.get("bg", "#dddddd")
      self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline=outline, width=width, tags=(tag,))
      label = props.get("text", widget.widget_type)
      if widget.widget_type == "LabelFrame":
        self.canvas.create_text(x1 + 8, y1 + 8, text=label, anchor="nw", tags=(tag,))
      return

    if widget.widget_type == "Separator":
      if props.get("orient", "horizontal") == "horizontal":
        self.canvas.create_line(x1, y1 + widget.height // 2, x2, y1 + widget.height // 2, fill="#666666", width=2, tags=(tag,))
      else:
        self.canvas.create_line(x1 + widget.width // 2, y1, x1 + widget.width // 2, y2, fill="#666666", width=2, tags=(tag,))
      if selected:
        self.canvas.create_rectangle(x1, y1, x2, y2, outline=outline, width=width, tags=(tag,))
      return

    if widget.widget_type == "ImageLabel":
      image_path = props.get("image_path", "")
      if image_path:
        try:
          photo = self._photo_cache.get(image_path)
          if photo is None:
            photo = tk.PhotoImage(file=image_path)
            self._photo_cache[image_path] = photo
          self.canvas.create_image(x1 + widget.width // 2, y1 + widget.height // 2, image=photo, tags=(tag,))
        except tk.TclError:
          self.canvas.create_text(
            x1 + widget.width // 2,
            y1 + widget.height // 2,
            text="Invalid image",
            fill="red",
            tags=(tag,),
          )
      else:
        self.canvas.create_text(
          x1 + widget.width // 2,
          y1 + widget.height // 2,
          text="Image",
          fill="#666666",
          tags=(tag,),
        )
      self.canvas.create_rectangle(x1, y1, x2, y2, outline=outline, width=width, tags=(tag,))
      return

    fill = props.get("bg", "#ffffff")
    fg = props.get("fg", "#000000")
    text = props.get("text", widget.widget_type)
    if widget.widget_type == "Menubutton":
      text = f"{text} ▾"
    if widget.widget_type in {"Entry", "Text", "Listbox", "Combobox", "Spinbox"}:
      text = widget.widget_type
    if widget.widget_type == "Scale":
      text = f"Scale {props.get('from_', 0)}-{props.get('to', 100)}"
    if widget.widget_type in {"Checkbutton", "Radiobutton"}:
      text = f"({ 'o' if widget.widget_type == 'Radiobutton' else 'x' }) {text}"

    self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline=outline, width=width, tags=(tag,))
    self.canvas.create_text(
      x1 + widget.width // 2,
      y1 + widget.height // 2,
      text=text,
      fill=fg,
      width=max(widget.width - 8, 20),
      tags=(tag,),
    )

    if selected:
      handle = 6
      self.canvas.create_rectangle(
        x2 - handle,
        y2 - handle,
        x2,
        y2,
        fill="#2563eb",
        outline="",
        tags=(f"resize:{widget.id}",),
      )

  def _widget_at(self, x: int, y: int) -> WidgetNode | None:
    for widget in reversed(self.project.widgets):
      x1 = 20 + widget.x
      y1 = 20 + widget.y
      x2 = x1 + widget.width
      y2 = y1 + widget.height
      if x1 <= x <= x2 and y1 <= y <= y2:
        return widget
    return None

  def _on_press(self, event: tk.Event) -> None:
    x = self.canvas.canvasx(event.x)
    y = self.canvas.canvasy(event.y)
    items = self.canvas.find_overlapping(x, y, x, y)
    for item in reversed(items):
      tags = self.canvas.gettags(item)
      for tag in tags:
        if tag.startswith("resize:"):
          self.resize_mode = tag.split(":", 1)[1]
          self.drag_start = (x, y)
          return
        if tag.startswith("widget:"):
          widget_id = tag.split(":", 1)[1]
          self.selected_id = widget_id
          self.drag_start = (x, y)
          self.redraw()
          self.on_selection_changed(self.project.find_widget(widget_id))
          return
    self.selected_id = None
    self.drag_start = None
    self.redraw()
    self.on_selection_changed(None)

  def _on_drag(self, event: tk.Event) -> None:
    if not self.selected_id or not self.drag_start:
      return
    widget = self.project.find_widget(self.selected_id)
    if not widget:
      return
    x = self.canvas.canvasx(event.x)
    y = self.canvas.canvasy(event.y)
    dx = int(x - self.drag_start[0])
    dy = int(y - self.drag_start[1])
    self.drag_start = (x, y)

    if self.resize_mode == widget.id:
      widget.width = max(20, widget.width + dx)
      widget.height = max(16, widget.height + dy)
    else:
      widget.x = max(0, min(self.project.window_width - 20, widget.x + dx))
      widget.y = max(0, min(self.project.window_height - 20, widget.y + dy))
    self.redraw()
    self.on_selection_changed(widget)

  def _on_release(self, _event: tk.Event) -> None:
    if self.drag_start:
      self.on_project_changed()
    self.drag_start = None
    self.resize_mode = None

  def _on_double_click(self, event: tk.Event) -> None:
    x = self.canvas.canvasx(event.x)
    y = self.canvas.canvasy(event.y)
    widget = self._widget_at(x, y)
    if widget and widget.widget_type == "ImageLabel":
      from tkinter import filedialog

      path = filedialog.askopenfilename(
        title="Select Image",
        filetypes=[("Image files", "*.png *.gif *.ppm *.pgm"), ("All files", "*.*")],
      )
      if path:
        widget.properties["image_path"] = path
        self._photo_cache.pop(path, None)
        self.redraw()
        self.on_project_changed()
        self.on_selection_changed(widget)

  def _on_right_click(self, event: tk.Event) -> None:
    x = self.canvas.canvasx(event.x)
    y = self.canvas.canvasy(event.y)
    widget = self._widget_at(x, y)
    if widget:
      self.selected_id = widget.id
      self.redraw()
      self.on_selection_changed(widget)

    menu = tk.Menu(self, tearoff=0)
    if widget:
      menu.add_command(label="Properties", command=lambda: self.on_selection_changed(widget))
      menu.add_separator()
      menu.add_command(label="Duplicate", command=self.duplicate_selected)
      menu.add_command(label="Copy", command=self.copy_selected)
      menu.add_command(label="Paste", command=self.paste_clipboard)
      menu.add_separator()
      menu.add_command(label="Bring Forward", command=self.bring_forward)
      menu.add_command(label="Send Backward", command=self.send_backward)
      menu.add_separator()
      if widget.widget_type == "Menubutton":
        menu.add_command(label="Add Menu Item", command=self.add_menu_item)
        menu.add_command(label="Add Separator", command=lambda: self.add_menu_item(separator=True))
        menu.add_separator()
      if widget.widget_type == "ImageLabel":
        menu.add_command(label="Choose Image...", command=lambda: self._on_double_click(event))
        menu.add_separator()
      menu.add_command(label="Delete", command=self.delete_selected)
    else:
      menu.add_command(label="Paste", command=self.paste_clipboard)
      menu.add_separator()
      add_menu = tk.Menu(menu, tearoff=0)
      from gui_builder.widgets import WIDGET_TYPES

      for widget_type in WIDGET_TYPES:
        add_menu.add_command(
          label=widget_type,
          command=lambda wt=widget_type: self.add_widget(wt),
        )
      menu.add_cascade(label="Add Widget", menu=add_menu)

    try:
      menu.tk_popup(event.x_root, event.y_root)
    finally:
      menu.grab_release()
