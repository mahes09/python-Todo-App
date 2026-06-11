from tkinter import messagebox

from ui import TodoApp


if __name__ == "__main__":
    try:
        app = TodoApp()
        app.mainloop()
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        messagebox.showerror("Simple Todo", f"Unable to start the app.\n\n{exc}")