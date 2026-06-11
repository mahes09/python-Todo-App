from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from models import TodoItem
from storage import load_todos, save_todos


APP_TITLE = "Simple Todo"

BG = "#0f172a"
PANEL = "#f8fafc"
PANEL_ALT = "#eef2ff"
HEADER = "#1d4ed8"
ACCENT = "#ea580c"
SUCCESS = "#15803d"
TEXT = "#0f172a"
MUTED = "#64748b"
LINE = "#cbd5e1"
DONE_BG = "#ecfdf5"
DONE_FG = "#166534"


class TodoApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("760x760")
        self.minsize(620, 640)

        self.todos: list[TodoItem] = []
        self.selected_index: int | None = None
        self.editing_index: int | None = None

        self._build_styles()
        self._build_ui()
        self._load_todos()
        self._refresh_tasks()

    def _build_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("App.TFrame", background=BG)
        style.configure("Card.TFrame", background=PANEL)
        style.configure("PanelAlt.TFrame", background=PANEL_ALT)
        style.configure("Header.TFrame", background=HEADER)
        style.configure("Surface.TFrame", background=PANEL)
        style.configure("Header.TLabel", background=HEADER, foreground="white", font=("Segoe UI", 20, "bold"))
        style.configure("Subtle.TLabel", background=HEADER, foreground="#dbeafe", font=("Segoe UI", 9))
        style.configure("Section.TLabel", background=PANEL, foreground=TEXT, font=("Segoe UI", 12, "bold"))
        style.configure("Metric.TLabel", background=PANEL, foreground=TEXT, font=("Segoe UI", 18, "bold"))
        style.configure("MetricSub.TLabel", background=PANEL, foreground=MUTED, font=("Segoe UI", 9))
        style.configure("Summary.TLabel", background=PANEL, foreground=TEXT, font=("Segoe UI", 10, "bold"))
        style.configure("Primary.TButton", background=ACCENT, foreground="white", font=("Segoe UI", 10, "bold"), padding=(14, 9))
        style.map("Primary.TButton", background=[("active", "#ea580c"), ("pressed", "#c2410c")])
        style.configure("Ghost.TButton", background="#dbeafe", foreground=TEXT, font=("Segoe UI", 10, "bold"), padding=(10, 8))
        style.map("Ghost.TButton", background=[("active", "#bfdbfe"), ("pressed", "#93c5fd")])
        style.configure("Danger.TButton", background="#fee2e2", foreground="#991b1b", font=("Segoe UI", 10, "bold"), padding=(10, 8))
        style.map("Danger.TButton", background=[("active", "#fecaca"), ("pressed", "#fca5a5")])
        style.configure("Chip.TLabel", background="#dbeafe", foreground=TEXT, font=("Segoe UI", 9, "bold"), padding=(10, 4))
        style.configure("DoneChip.TLabel", background=DONE_BG, foreground=DONE_FG, font=("Segoe UI", 9, "bold"), padding=(10, 4))

    def _build_ui(self) -> None:
        self.configure(background=BG)

        root = ttk.Frame(self, style="App.TFrame", padding=16)
        root.pack(fill="both", expand=True)

        header = ttk.Frame(root, style="Header.TFrame", padding=20)
        header.pack(fill="x", pady=(0, 14))

        ttk.Label(header, text="Task Manager", style="Header.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Organize your day with a clean, focused task board built in pure Python.",
            style="Subtle.TLabel",
            wraplength=680,
        ).pack(anchor="w", pady=(6, 0))

        stats = ttk.Frame(root, style="App.TFrame")
        stats.pack(fill="x", pady=(0, 12))

        self.summary_var = tk.StringVar(value="0 tasks • 0 completed")
        self.open_var = tk.StringVar(value="0 open")
        self.done_var = tk.StringVar(value="0 done")

        self._stat_card(stats, self.summary_var, "Overview", 0)
        self._stat_card(stats, self.open_var, "Open", 1)
        self._stat_card(stats, self.done_var, "Completed", 2)

        composer = ttk.Frame(root, style="Card.TFrame", padding=14)
        composer.pack(fill="x", pady=(0, 12))

        top_line = ttk.Frame(composer, style="Card.TFrame")
        top_line.pack(fill="x", pady=(0, 10))
        ttk.Label(top_line, text="Add task", style="Section.TLabel").pack(side="left")
        ttk.Label(top_line, text="Quick capture", style="Chip.TLabel").pack(side="right")

        entry_row = ttk.Frame(composer, style="Card.TFrame")
        entry_row.pack(fill="x")

        self.task_var = tk.StringVar()
        self.task_entry = ttk.Entry(entry_row, textvariable=self.task_var, font=("Segoe UI", 11))
        self.task_entry.pack(side="left", fill="x", expand=True)
        self.task_entry.bind("<Return>", lambda event: self.submit_task())

        self.submit_button_text = tk.StringVar(value="Add")
        ttk.Button(entry_row, textvariable=self.submit_button_text, style="Primary.TButton", command=self.submit_task).pack(side="left", padx=(10, 0))

        self.edit_status_var = tk.StringVar(value="")
        ttk.Label(composer, textvariable=self.edit_status_var, style="MetricSub.TLabel").pack(anchor="w", pady=(8, 0))

        board = ttk.Frame(root, style="Card.TFrame", padding=14)
        board.pack(fill="both", expand=True)

        board_header = ttk.Frame(board, style="Card.TFrame")
        board_header.pack(fill="x", pady=(0, 10))
        ttk.Label(board_header, text="Today\'s Tasks", style="Section.TLabel").pack(side="left")
        ttk.Label(board_header, text="Click a card to select it", style="MetricSub.TLabel").pack(side="right")

        self.task_canvas = tk.Canvas(board, bg=PANEL, highlightthickness=0, borderwidth=0)
        scrollbar = ttk.Scrollbar(board, orient="vertical", command=self.task_canvas.yview)
        self.task_canvas.configure(yscrollcommand=scrollbar.set)

        self.task_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tasks_container = ttk.Frame(self.task_canvas, style="Card.TFrame")
        self.tasks_window = self.task_canvas.create_window((0, 0), window=self.tasks_container, anchor="nw")

        self.tasks_container.bind("<Configure>", self._sync_task_scrollregion)
        self.task_canvas.bind("<Configure>", self._sync_task_canvas_width)
        self.task_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.task_canvas.bind_all("<Button-4>", self._on_mousewheel)
        self.task_canvas.bind_all("<Button-5>", self._on_mousewheel)

        footer = ttk.Label(root, text="Tip: click a task to select it, then use the buttons below it.", background=BG, foreground="#cbd5e1", font=("Segoe UI", 9))
        footer.pack(anchor="w", pady=(12, 0))

    def _stat_card(self, parent: ttk.Frame, value_var: tk.StringVar, title: str, column: int) -> None:
        card = ttk.Frame(parent, style="Card.TFrame", padding=14)
        card.grid(row=0, column=column, padx=(0 if column == 0 else 10, 0), sticky="nsew")
        parent.columnconfigure(column, weight=1)

        ttk.Label(card, text=title, style="MetricSub.TLabel").pack(anchor="w")
        ttk.Label(card, textvariable=value_var, style="Metric.TLabel").pack(anchor="w", pady=(4, 0))

    def _sync_task_scrollregion(self, event: tk.Event) -> None:
        self.task_canvas.configure(scrollregion=self.task_canvas.bbox("all"))

    def _sync_task_canvas_width(self, event: tk.Event) -> None:
        self.task_canvas.itemconfigure(self.tasks_window, width=event.width)

    def _on_mousewheel(self, event: tk.Event) -> None:
        if event.num == 4:
            self.task_canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self.task_canvas.yview_scroll(1, "units")
        else:
            self.task_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def submit_task(self) -> None:
        title = self.task_var.get().strip()
        if not title:
            messagebox.showinfo(APP_TITLE, "Type a task before saving it.")
            return

        if self.editing_index is not None and 0 <= self.editing_index < len(self.todos):
            self.todos[self.editing_index].title = title
            self.selected_index = self.editing_index
        else:
            self.todos.append(TodoItem(title=title))
            self.selected_index = len(self.todos) - 1

        self.task_var.set("")
        self._clear_edit_mode()
        self._save_todos()
        self._refresh_tasks()
        self.task_entry.focus_set()

    def start_edit_task(self, index: int) -> None:
        if not (0 <= index < len(self.todos)):
            return

        self.selected_index = index
        self.editing_index = index
        self.task_var.set(self.todos[index].title)
        self.submit_button_text.set("Save")
        self.edit_status_var.set(f"Editing task #{index + 1}. Update the text and press Save.")
        self.task_entry.focus_set()
        self.task_entry.icursor(tk.END)

    def _clear_edit_mode(self) -> None:
        self.editing_index = None
        self.submit_button_text.set("Add")
        self.edit_status_var.set("")

    def toggle_selected(self) -> None:
        index = self._selected_index()
        if index is None:
            return

        self.todos[index].done = not self.todos[index].done
        self._save_todos()
        self.selected_index = index
        self._refresh_tasks()

    def delete_selected(self) -> None:
        index = self._selected_index()
        if index is None:
            return

        del self.todos[index]
        if self.editing_index == index:
            self._clear_edit_mode()
            self.task_var.set("")
        self._save_todos()
        if self.todos:
            self.selected_index = min(index, len(self.todos) - 1)
        else:
            self.selected_index = None
        self._refresh_tasks()

    def clear_completed(self) -> None:
        before = len(self.todos)
        self.todos = [todo for todo in self.todos if not todo.done]
        if len(self.todos) != before:
            self._save_todos()
            self.selected_index = None if not self.todos else min(self.selected_index or 0, len(self.todos) - 1)
            if self.editing_index is not None and self.editing_index >= len(self.todos):
                self._clear_edit_mode()
            self._refresh_tasks()

    def _selected_index(self) -> int | None:
        if self.selected_index is None or not (0 <= self.selected_index < len(self.todos)):
            messagebox.showinfo(APP_TITLE, "Select a task card first.")
            return None
        return self.selected_index

    def _refresh_tasks(self) -> None:
        for child in self.tasks_container.winfo_children():
            child.destroy()

        if not self.todos:
            empty = ttk.Frame(self.tasks_container, style="Card.TFrame", padding=24)
            empty.pack(fill="x")
            ttk.Label(empty, text="No tasks yet", style="Section.TLabel").pack(anchor="center")
            ttk.Label(empty, text="Add your first task above to start organizing the day.", style="MetricSub.TLabel").pack(anchor="center", pady=(6, 0))
            self._update_summary()
            return

        for index, todo in enumerate(self.todos):
            self._create_task_card(index, todo)

        self._update_summary()

    def _create_task_card(self, index: int, todo: TodoItem) -> None:
        selected = index == self.selected_index
        base_bg = PANEL_ALT if selected else PANEL
        title_bg = DONE_BG if todo.done else base_bg

        card = tk.Frame(
            self.tasks_container,
            bg=base_bg,
            highlightthickness=1,
            highlightbackground=HEADER if selected else LINE,
            bd=0,
            padx=14,
            pady=12,
        )
        card.pack(fill="x", pady=(0, 10))
        card.bind("<Button-1>", lambda event, current=index: self._select_task(current))

        top = tk.Frame(card, bg=base_bg)
        top.pack(fill="x")
        top.bind("<Button-1>", lambda event, current=index: self._select_task(current))

        status_text = "Completed" if todo.done else "In progress"
        status_style = "DoneChip.TLabel" if todo.done else "Chip.TLabel"
        ttk.Label(top, text=status_text, style=status_style).pack(side="left")

        ttk.Label(top, text=f"#{index + 1}", style="MetricSub.TLabel").pack(side="right")

        title_row = tk.Frame(card, bg=title_bg)
        title_row.pack(fill="x", pady=(12, 10))
        title_row.bind("<Button-1>", lambda event, current=index: self._select_task(current))

        check_text = "✓" if todo.done else "○"
        check_fg = SUCCESS if todo.done else HEADER
        tk.Label(title_row, text=check_text, bg=title_bg, fg=check_fg, font=("Segoe UI", 18, "bold"), width=2).pack(side="left")

        title_wrap = tk.Frame(title_row, bg=title_bg)
        title_wrap.pack(side="left", fill="x", expand=True)
        tk.Label(
            title_wrap,
            text=todo.title,
            bg=title_bg,
            fg=TEXT if not todo.done else DONE_FG,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
            justify="left",
            wraplength=560,
        ).pack(anchor="w")
        subtitle = "Tap done when finished" if not todo.done else "Marked as completed"
        tk.Label(title_wrap, text=subtitle, bg=title_bg, fg=MUTED if not todo.done else DONE_FG, font=("Segoe UI", 9), anchor="w").pack(anchor="w", pady=(3, 0))

        actions = tk.Frame(card, bg=base_bg)
        actions.pack(fill="x")
        actions.bind("<Button-1>", lambda event, current=index: self._select_task(current))

        ttk.Button(actions, text="Toggle", style="Ghost.TButton", command=lambda current=index: self._toggle_task(current)).pack(side="left")
        ttk.Button(actions, text="Edit", style="Ghost.TButton", command=lambda current=index: self.start_edit_task(current)).pack(side="left", padx=8)
        ttk.Button(actions, text="Delete", style="Danger.TButton", command=lambda current=index: self._delete_task(current)).pack(side="left", padx=8)

    def _select_task(self, index: int) -> None:
        self.selected_index = index
        self._refresh_tasks()

    def _toggle_task(self, index: int) -> None:
        if not (0 <= index < len(self.todos)):
            return

        self.selected_index = index
        self.todos[index].done = not self.todos[index].done
        self._save_todos()
        self._refresh_tasks()

    def _delete_task(self, index: int) -> None:
        if not (0 <= index < len(self.todos)):
            return

        del self.todos[index]
        if self.editing_index == index:
            self._clear_edit_mode()
            self.task_var.set("")
        if self.todos:
            self.selected_index = min(index, len(self.todos) - 1)
        else:
            self.selected_index = None
        self._save_todos()
        self._refresh_tasks()

    def _load_todos(self) -> None:
        self.todos = load_todos()
        if self.todos:
            self.selected_index = 0

    def _save_todos(self) -> None:
        save_todos(self.todos)

    def _update_summary(self) -> None:
        total = len(self.todos)
        completed = sum(1 for todo in self.todos if todo.done)
        open_tasks = total - completed
        self.summary_var.set(f"{total} task{'s' if total != 1 else ''} • {completed} completed")
        self.open_var.set(f"{open_tasks} open")
        self.done_var.set(f"{completed} done")