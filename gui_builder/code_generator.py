"""Generate runnable Tkinter Python code from a project."""

from __future__ import annotations

import textwrap
from pathlib import Path

from gui_builder.models import MenuItem, Project, WidgetNode


def _indent(lines: list[str], level: int = 1) -> list[str]:
    prefix = "    " * level
    return [f"{prefix}{line}" if line else line for line in lines]


def _format_menu_items(items: list[MenuItem], menu_var: str, level: int = 2) -> list[str]:
    lines: list[str] = []
    for index, item in enumerate(items):
        if item.separator:
            lines.append(f"{menu_var}.add_separator()")
            continue
        if item.submenu:
            submenu_var = f"submenu_{menu_var}_{index}"
            lines.append(f"{submenu_var} = tk.Menu({menu_var}, tearoff=0)")
            lines.extend(_format_menu_items(item.submenu, submenu_var, level))
            cmd = f", command={item.command}" if item.command else ""
            lines.append(
                f'{menu_var}.add_cascade(label={item.label!r}, menu={submenu_var}{cmd})'
            )
        else:
            cmd = f", command={item.command}" if item.command else ""
            lines.append(f'{menu_var}.add_command(label={item.label!r}{cmd})')
    return _indent(lines, level)


def _widget_lines(widget: WidgetNode) -> list[str]:
    var_name = f"widget_{widget.id}"
    props = widget.properties
    widget_type = widget.widget_type
    common = f".place(x={widget.x}, y={widget.y}, width={widget.width}, height={widget.height})"

    if widget_type == "Label":
        return [
            f'{var_name} = tk.Label(root, text={props.get("text", "")!r}, '
            f'bg={props.get("bg", "#ffffff")!r}, fg={props.get("fg", "#000000")!r}, '
            f'font={props.get("font", "TkDefaultFont")!r})',
            f"{var_name}{common}",
        ]

    if widget_type == "Button":
        cmd = props.get("command", "")
        cmd_part = f", command={cmd}" if cmd else ""
        return [
            f'{var_name} = tk.Button(root, text={props.get("text", "")!r}, '
            f'bg={props.get("bg", "#e0e0e0")!r}, fg={props.get("fg", "#000000")!r}, '
            f'font={props.get("font", "TkDefaultFont")!r}{cmd_part})',
            f"{var_name}{common}",
        ]

    if widget_type == "Entry":
        return [
            f'{props.get("textvariable", "entry_var")} = tk.StringVar()',
            f'{var_name} = tk.Entry(root, textvariable={props.get("textvariable", "entry_var")}, '
            f'bg={props.get("bg", "#ffffff")!r}, fg={props.get("fg", "#000000")!r}, '
            f'font={props.get("font", "TkDefaultFont")!r})',
            f"{var_name}{common}",
        ]

    if widget_type == "Text":
        return [
            f'{var_name} = tk.Text(root, bg={props.get("bg", "#ffffff")!r}, '
            f'fg={props.get("fg", "#000000")!r}, font={props.get("font", "TkDefaultFont")!r}, '
            f'wrap={props.get("wrap", "word")!r})',
            f"{var_name}{common}",
        ]

    if widget_type == "Checkbutton":
        var = props.get("variable", "check_var")
        return [
            f"{var} = tk.BooleanVar()",
            f'{var_name} = tk.Checkbutton(root, text={props.get("text", "")!r}, '
            f'variable={var}, font={props.get("font", "TkDefaultFont")!r})',
            f"{var_name}{common}",
        ]

    if widget_type == "Radiobutton":
        var = props.get("variable", "radio_var")
        return [
            f"{var} = tk.StringVar(value={props.get('value', 'option1')!r})",
            f'{var_name} = tk.Radiobutton(root, text={props.get("text", "")!r}, '
            f'variable={var}, value={props.get("value", "option1")!r}, '
            f'font={props.get("font", "TkDefaultFont")!r})',
            f"{var_name}{common}",
        ]

    if widget_type == "Scale":
        var = props.get("variable", "scale_var")
        return [
            f"{var} = tk.IntVar()",
            f'{var_name} = tk.Scale(root, from_={props.get("from_", 0)}, to={props.get("to", 100)}, '
            f'orient={props.get("orient", "horizontal")!r}, variable={var})',
            f"{var_name}{common}",
        ]

    if widget_type == "Listbox":
        return [
            f'{var_name} = tk.Listbox(root, bg={props.get("bg", "#ffffff")!r}, '
            f'fg={props.get("fg", "#000000")!r}, font={props.get("font", "TkDefaultFont")!r})',
            f"{var_name}{common}",
        ]

    if widget_type == "Combobox":
        values = [value.strip() for value in props.get("values", "").split(",") if value.strip()]
        var = props.get("textvariable", "combo_var")
        return [
            f"{var} = tk.StringVar()",
            f'{var_name} = ttk.Combobox(root, values={values!r}, textvariable={var}, '
            f'font={props.get("font", "TkDefaultFont")!r})',
            f"{var_name}{common}",
        ]

    if widget_type == "Frame":
        return [
            f'{var_name} = tk.Frame(root, bg={props.get("bg", "#dddddd")!r}, '
            f'borderwidth={props.get("borderwidth", 2)}, relief={props.get("relief", "groove")!r})',
            f"{var_name}{common}",
        ]

    if widget_type == "LabelFrame":
        return [
            f'{var_name} = tk.LabelFrame(root, text={props.get("text", "Group")!r}, '
            f'bg={props.get("bg", "#dddddd")!r}, borderwidth={props.get("borderwidth", 2)}, '
            f'relief={props.get("relief", "groove")!r})',
            f"{var_name}{common}",
        ]

    if widget_type == "Canvas":
        return [
            f'{var_name} = tk.Canvas(root, bg={props.get("bg", "#ffffff")!r}, '
            f'borderwidth={props.get("borderwidth", 2)}, relief={props.get("relief", "sunken")!r})',
            f"{var_name}{common}",
        ]

    if widget_type == "Menubutton":
        menu_var = f"menu_{widget.id}"
        lines = [
            f"{menu_var} = tk.Menu(root, tearoff=0)",
            *_format_menu_items(widget.menu_items, menu_var),
            f'{var_name} = tk.Menubutton(root, text={props.get("text", "Menu")!r}, '
            f'bg={props.get("bg", "#e0e0e0")!r}, fg={props.get("fg", "#000000")!r}, '
            f'font={props.get("font", "TkDefaultFont")!r}, menu={menu_var})',
            f"{var_name}{common}",
        ]
        return lines

    if widget_type == "ImageLabel":
        image_path = props.get("image_path", "")
        lines = []
        if image_path:
            lines.extend([
                f'image_{widget.id} = tk.PhotoImage(file={image_path!r})',
                f'{var_name} = tk.Label(root, image=image_{widget.id}, '
                f'text={props.get("text", "")!r}, compound=tk.TOP, bg={props.get("bg", "#ffffff")!r})',
                f"{var_name}.image = image_{widget.id}  # keep reference",
            ])
        else:
            lines.append(
                f'{var_name} = tk.Label(root, text="No image", bg={props.get("bg", "#ffffff")!r})'
            )
        lines.append(f"{var_name}{common}")
        return lines

    if widget_type == "Separator":
        return [
            f'{var_name} = ttk.Separator(root, orient={props.get("orient", "horizontal")!r})',
            f"{var_name}{common}",
        ]

    if widget_type == "Spinbox":
        var = props.get("textvariable", "spin_var")
        return [
            f"{var} = tk.StringVar()",
            f'{var_name} = tk.Spinbox(root, from_={props.get("from_", 0)}, to={props.get("to", 100)}, '
            f'textvariable={var}, font={props.get("font", "TkDefaultFont")!r})',
            f"{var_name}{common}",
        ]

    return [f"# Unsupported widget type: {widget_type}"]


def generate_code(project: Project) -> str:
    header = textwrap.dedent(
        f'''\
        """Generated by Tkinter GUI Builder."""

        import tkinter as tk
        from tkinter import ttk, messagebox


        def on_button_click():
            messagebox.showinfo("Action", "Button clicked!")


        def on_menu_action():
            messagebox.showinfo("Action", "Menu item selected!")


        def on_exit():
            root.destroy()


        def main():
            root = tk.Tk()
            root.title({project.window_title!r})
            root.geometry("{project.window_width}x{project.window_height}")
            root.configure(bg={project.background!r})

        '''
    )

    body_lines: list[str] = []
    for widget in project.widgets:
        body_lines.extend(_widget_lines(widget))
        body_lines.append("")

    footer = textwrap.dedent(
        '''
            root.mainloop()


        if __name__ == "__main__":
            main()
        '''
    )

    indented_body = "\n".join(_indent(body_lines, 1))
    return header + indented_body + footer


def export_project(project: Project, path: Path) -> None:
    path.write_text(generate_code(project), encoding="utf-8")
