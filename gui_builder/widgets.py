"""Widget definitions and default properties for the GUI builder."""

from __future__ import annotations

from copy import deepcopy

from gui_builder.models import MenuItem, WidgetNode, new_id

WIDGET_TYPES: list[str] = [
    "Label",
    "Button",
    "Entry",
    "Text",
    "Checkbutton",
    "Radiobutton",
    "Scale",
    "Listbox",
    "Combobox",
    "Frame",
    "LabelFrame",
    "Canvas",
    "Menubutton",
    "ImageLabel",
    "Separator",
    "Spinbox",
]

DEFAULT_PROPERTIES: dict[str, dict] = {
    "Label": {"text": "Label", "bg": "#ffffff", "fg": "#000000", "font": "TkDefaultFont"},
    "Button": {"text": "Button", "bg": "#e0e0e0", "fg": "#000000", "font": "TkDefaultFont", "command": "on_button_click"},
    "Entry": {"textvariable": "entry_var", "bg": "#ffffff", "fg": "#000000", "font": "TkDefaultFont"},
    "Text": {"bg": "#ffffff", "fg": "#000000", "font": "TkDefaultFont", "wrap": "word"},
    "Checkbutton": {"text": "Check me", "variable": "check_var", "font": "TkDefaultFont"},
    "Radiobutton": {"text": "Option", "variable": "radio_var", "value": "option1", "font": "TkDefaultFont"},
    "Scale": {"from_": 0, "to": 100, "orient": "horizontal", "variable": "scale_var"},
    "Listbox": {"bg": "#ffffff", "fg": "#000000", "font": "TkDefaultFont"},
    "Combobox": {"values": "Option 1,Option 2,Option 3", "textvariable": "combo_var", "font": "TkDefaultFont"},
    "Frame": {"bg": "#dddddd", "borderwidth": 2, "relief": "groove"},
    "LabelFrame": {"text": "Group", "bg": "#dddddd", "borderwidth": 2, "relief": "groove"},
    "Canvas": {"bg": "#ffffff", "borderwidth": 2, "relief": "sunken"},
    "Menubutton": {"text": "Menu", "bg": "#e0e0e0", "fg": "#000000", "font": "TkDefaultFont"},
    "ImageLabel": {"text": "", "image_path": "", "bg": "#ffffff"},
    "Separator": {"orient": "horizontal"},
    "Spinbox": {"from_": 0, "to": 100, "textvariable": "spin_var", "font": "TkDefaultFont"},
}

DEFAULT_SIZES: dict[str, tuple[int, int]] = {
    "Label": (100, 28),
    "Button": (100, 32),
    "Entry": (160, 28),
    "Text": (200, 100),
    "Checkbutton": (120, 28),
    "Radiobutton": (120, 28),
    "Scale": (200, 30),
    "Listbox": (160, 120),
    "Combobox": (160, 28),
    "Frame": (220, 160),
    "LabelFrame": (220, 160),
    "Canvas": (220, 160),
    "Menubutton": (100, 32),
    "ImageLabel": (120, 120),
    "Separator": (200, 4),
    "Spinbox": (80, 28),
}


def create_widget(widget_type: str, x: int = 40, y: int = 40) -> WidgetNode:
    width, height = DEFAULT_SIZES.get(widget_type, (120, 30))
    properties = deepcopy(DEFAULT_PROPERTIES.get(widget_type, {}))
    menu_items: list[MenuItem] = []
    if widget_type == "Menubutton":
        menu_items = [
            MenuItem(label="Action", command="on_menu_action"),
            MenuItem(separator=True),
            MenuItem(label="Exit", command="on_exit"),
        ]
    return WidgetNode(
        id=new_id(),
        widget_type=widget_type,
        x=x,
        y=y,
        width=width,
        height=height,
        properties=properties,
        menu_items=menu_items,
    )


PROPERTY_FIELDS: dict[str, list[tuple[str, str]]] = {
    "common": [
        ("x", "number"),
        ("y", "number"),
        ("width", "number"),
        ("height", "number"),
    ],
    "Label": [("text", "text"), ("bg", "color"), ("fg", "color"), ("font", "text")],
    "Button": [("text", "text"), ("bg", "color"), ("fg", "color"), ("font", "text"), ("command", "text")],
    "Entry": [("textvariable", "text"), ("bg", "color"), ("fg", "color"), ("font", "text")],
    "Text": [("bg", "color"), ("fg", "color"), ("font", "text"), ("wrap", "choice:word,char,none")],
    "Checkbutton": [("text", "text"), ("variable", "text"), ("font", "text")],
    "Radiobutton": [("text", "text"), ("variable", "text"), ("value", "text"), ("font", "text")],
    "Scale": [("from_", "number"), ("to", "number"), ("orient", "choice:horizontal,vertical"), ("variable", "text")],
    "Listbox": [("bg", "color"), ("fg", "color"), ("font", "text")],
    "Combobox": [("values", "text"), ("textvariable", "text"), ("font", "text")],
    "Frame": [("bg", "color"), ("borderwidth", "number"), ("relief", "choice:flat,raised,sunken,groove,ridge")],
    "LabelFrame": [("text", "text"), ("bg", "color"), ("borderwidth", "number"), ("relief", "choice:flat,raised,sunken,groove,ridge")],
    "Canvas": [("bg", "color"), ("borderwidth", "number"), ("relief", "choice:flat,raised,sunken,groove,ridge")],
    "Menubutton": [("text", "text"), ("bg", "color"), ("fg", "color"), ("font", "text")],
    "ImageLabel": [("image_path", "file"), ("text", "text"), ("bg", "color")],
    "Separator": [("orient", "choice:horizontal,vertical")],
    "Spinbox": [("from_", "number"), ("to", "number"), ("textvariable", "text"), ("font", "text")],
}
