"""Data models for the Tkinter GUI Builder."""

from __future__ import annotations

import uuid
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any


def new_id() -> str:
    return uuid.uuid4().hex[:12]


@dataclass
class MenuItem:
    label: str = "Item"
    command: str = ""
    separator: bool = False
    submenu: list[MenuItem] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "command": self.command,
            "separator": self.separator,
            "submenu": [item.to_dict() for item in self.submenu],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MenuItem:
        return cls(
            label=str(data.get("label", "Item")),
            command=str(data.get("command", "")),
            separator=bool(data.get("separator", False)),
            submenu=[cls.from_dict(item) for item in data.get("submenu", [])],
        )


@dataclass
class WidgetNode:
    id: str
    widget_type: str
    x: int = 20
    y: int = 20
    width: int = 120
    height: int = 30
    properties: dict[str, Any] = field(default_factory=dict)
    menu_items: list[MenuItem] = field(default_factory=list)
    parent_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "widget_type": self.widget_type,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "properties": deepcopy(self.properties),
            "menu_items": [item.to_dict() for item in self.menu_items],
            "parent_id": self.parent_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WidgetNode:
        return cls(
            id=str(data.get("id", new_id())),
            widget_type=str(data.get("widget_type", "Label")),
            x=int(data.get("x", 20)),
            y=int(data.get("y", 20)),
            width=int(data.get("width", 120)),
            height=int(data.get("height", 30)),
            properties=dict(data.get("properties", {})),
            menu_items=[MenuItem.from_dict(item) for item in data.get("menu_items", [])],
            parent_id=data.get("parent_id"),
        )


@dataclass
class Project:
    name: str = "Untitled"
    window_title: str = "My Application"
    window_width: int = 800
    window_height: int = 600
    background: str = "#f0f0f0"
    widgets: list[WidgetNode] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "window_title": self.window_title,
            "window_width": self.window_width,
            "window_height": self.window_height,
            "background": self.background,
            "widgets": [widget.to_dict() for widget in self.widgets],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Project:
        return cls(
            name=str(data.get("name", "Untitled")),
            window_title=str(data.get("window_title", "My Application")),
            window_width=int(data.get("window_width", 800)),
            window_height=int(data.get("window_height", 600)),
            background=str(data.get("background", "#f0f0f0")),
            widgets=[WidgetNode.from_dict(widget) for widget in data.get("widgets", [])],
        )

    def find_widget(self, widget_id: str) -> WidgetNode | None:
        for widget in self.widgets:
            if widget.id == widget_id:
                return widget
        return None
