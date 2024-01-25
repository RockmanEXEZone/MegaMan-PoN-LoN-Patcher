import tkinter as tk
import tkinter.ttk as ttk
import tkinter.filedialog as fd
import tkinter.messagebox as mb

from .patcher import Patcher


class GUI:
    def __init__(self, title: str):
        self.title: str = title
        self._window: tk.Tk | None = None

    def show(self):
        root = tk.Tk()
        self._window = root
        root.title(self.title)
        root.resizable(False, False)
        style = ttk.Style(root)
        style.configure(
            "Dir.TEntry",
            padding=(5, 5),
        )
        style.configure(
            "Dir.TButton",
            padding=(5, 5),
        )
        style.configure(
            "Patch.TButton",
            padding=(10, 10),
        )
        style.configure(
            "Window.TFrame",
        )

        entry_width = 40
        grid_padx = 5
        grid_pady = 5

        entry_in_text = tk.StringVar()
        entry_out_text = tk.StringVar()

        main = ttk.Frame(
            master=root,
            padding=(20, 20),
            style="Window.TFrame",
        )

        paths_grid = ttk.Frame(
            master=main,
        )

        label_in = ttk.Label(
            master=paths_grid,
            text="Input folder",
        )
        label_in.grid(row=0, column=0, padx=grid_padx, pady=grid_pady, sticky=tk.W)
        entry_in = ttk.Entry(
            master=paths_grid,
            textvariable=entry_in_text,
            width=entry_width,
            style="Dir.TEntry",
        )
        entry_in.grid(row=0, column=1, padx=grid_padx, pady=grid_pady)
        button_in = ttk.Button(
            master=paths_grid,
            text="Browse",
            command=lambda: self._browse_dir(entry_in_text),
            style="Dir.TButton",
        )
        button_in.grid(row=0, column=2, padx=grid_padx, pady=grid_pady)

        label_out = ttk.Label(
            master=paths_grid,
            text="Output folder",
        )
        label_out.grid(row=1, column=0, padx=grid_padx, pady=grid_pady, sticky=tk.W)
        entry_out = ttk.Entry(
            master=paths_grid,
            textvariable=entry_out_text,
            width=entry_width,
            style="Dir.TEntry",
        )
        entry_out.grid(row=1, column=1, padx=grid_padx, pady=grid_pady)
        button_out = ttk.Button(
            master=paths_grid,
            text="Browse",
            command=lambda: self._browse_dir(entry_out_text),
            style="Dir.TButton",
        )
        button_out.grid(row=1, column=2, padx=grid_padx, pady=grid_pady)

        button_patch = ttk.Button(
            master=paths_grid,
            text="Patch",
            command=lambda: self._patch(
                path_in=entry_in_text.get(),
                path_out=entry_out_text.get(),
            ),
            style="Patch.TButton",
        )
        button_patch.grid(row=2, column=0, columnspan=3, padx=grid_padx, pady=grid_pady)

        paths_grid.pack()
        main.pack()

        root.mainloop()

    def _browse_dir(self, string_var: tk.StringVar):
        dir = fd.askdirectory()
        if dir:
            string_var.set(dir)

    def _patch(self, path_in: str, path_out: str):
        try:
            Patcher(path_in=path_in, path_out=path_out).patch()
        except Exception as ex:
            mb.showerror(title="Error", message=f"{ex}")
        else:
            mb.showinfo(title="Info", message="Patched successfully!")
            self._window.destroy()
