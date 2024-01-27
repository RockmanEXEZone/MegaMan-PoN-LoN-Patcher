import struct
import tkinter as tk
import tkinter.ttk as ttk
import tkinter.filedialog as fd
import tkinter.messagebox as mb
from pathlib import Path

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
            "File.TEntry",
            padding=(5, 5),
        )
        style.configure(
            "File.TButton",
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

        jar_in_text = tk.StringVar()
        sp_in_text = tk.StringVar()
        save_text = tk.StringVar()
        save_info_text = tk.StringVar()
        dir_out_text = tk.StringVar()
        save_radio_var = tk.IntVar(value=0)

        main = ttk.Frame(
            master=root,
            padding=(20, 20),
            style="Window.TFrame",
        )

        paths_grid = ttk.Frame(
            master=main,
        )

        label_input = ttk.Label(
            master=paths_grid,
            text="1. Select the ORIGINAL Japanese game files provided by SciLab Secrets.",
        )
        label_input.grid(row=0, column=0, columnspan=3, padx=grid_padx, pady=grid_pady)

        # Input JAR
        label_jar_in = ttk.Label(
            master=paths_grid,
            text="Original .JAR file",
        )
        label_jar_in.grid(row=1, column=0, padx=grid_padx, pady=grid_pady, sticky=tk.W)
        entry_jar_in = ttk.Entry(
            master=paths_grid,
            textvariable=jar_in_text,
            width=entry_width,
            style="File.TEntry",
        )
        entry_jar_in.grid(row=1, column=1, padx=grid_padx, pady=grid_pady)
        button_jar_in = ttk.Button(
            master=paths_grid,
            text="Browse",
            style="File.TButton",
        )
        button_jar_in.grid(row=1, column=2, padx=grid_padx, pady=grid_pady)

        # Input SP
        label_sp_in = ttk.Label(
            master=paths_grid,
            text="Original .SP file",
        )
        label_sp_in.grid(row=2, column=0, padx=grid_padx, pady=grid_pady, sticky=tk.W)
        entry_sp_in = ttk.Entry(
            master=paths_grid,
            textvariable=sp_in_text,
            width=entry_width,
            style="File.TEntry",
        )
        entry_sp_in.grid(row=2, column=1, padx=grid_padx, pady=grid_pady)
        button_sp_in = ttk.Button(
            master=paths_grid,
            text="Browse",
            style="File.TButton",
        )
        button_sp_in.grid(row=2, column=2, padx=grid_padx, pady=grid_pady)

        label_sp_prev = ttk.Label(
            master=paths_grid,
            text="2. Choose whether to start a new game or migrate existing save data.",
        )
        label_sp_prev.grid(
            row=3, column=0, columnspan=3, padx=grid_padx, pady=grid_pady
        )

        save_frame = ttk.Labelframe(
            master=paths_grid,
            text="Save data options",
        )
        save_frame.grid(
            row=4, column=0, columnspan=3, padx=grid_padx, pady=grid_pady, sticky="nsew"
        )

        save_grid = ttk.Frame(master=save_frame)

        save_opts_grid = ttk.Frame(master=save_grid)

        # Save migration options
        save_radio_new = ttk.Radiobutton(
            master=save_opts_grid,
            text="Start a new game",
            variable=save_radio_var,
            value=0,
        )
        save_radio_new.grid(
            row=0, column=0, padx=grid_padx + 10, pady=grid_pady, sticky=tk.W
        )
        save_radio_prev = ttk.Radiobutton(
            master=save_opts_grid,
            text="Migrate save data",
            variable=save_radio_var,
            value=1,
        )
        save_radio_prev.grid(
            row=0, column=1, padx=grid_padx + 10, pady=grid_pady, sticky=tk.W
        )

        save_opts_grid.pack()

        save_file_grid = ttk.Frame(master=save_grid)

        label_save = ttk.Label(
            master=save_file_grid,
            text="Existing .SP file",
        )
        label_save.grid(row=0, column=0, padx=grid_padx, pady=grid_pady, sticky=tk.W)
        entry_save = ttk.Entry(
            master=save_file_grid,
            textvariable=save_text,
            width=entry_width,
            style="File.TEntry",
        )
        entry_save.grid(row=0, column=1, padx=grid_padx, pady=grid_pady)
        button_save = ttk.Button(
            master=save_file_grid,
            text="Browse",
            style="File.TButton",
        )
        button_save.grid(row=0, column=2, padx=grid_padx, pady=grid_pady)

        save_info_label = ttk.Label(master=save_file_grid, text="Save file info")
        save_info_label.grid(
            row=1, column=0, padx=grid_padx, pady=grid_pady, sticky=tk.W
        )

        save_info = ttk.Label(master=save_file_grid, textvariable=save_info_text)
        save_info.grid(
            row=1, column=1, columnspan=2, padx=grid_padx, pady=grid_pady, sticky=tk.W
        )

        save_file_grid.pack()

        self._change_save_opt(save_radio_var, save_file_grid)

        save_grid.pack()

        label_out = ttk.Label(
            master=paths_grid,
            text="3. Select where to place output game files.",
        )
        label_out.grid(
            row=5, column=0, columnspan=3, padx=grid_padx, pady=grid_pady
        )

        # Output folder
        label_dir_out = ttk.Label(
            master=paths_grid,
            text="Output folder",
        )
        label_dir_out.grid(
            row=6, column=0, padx=grid_padx, pady=grid_pady, sticky=tk.W
        )
        entry_dir_out = ttk.Entry(
            master=paths_grid,
            textvariable=dir_out_text,
            width=entry_width,
            style="File.TEntry",
        )
        entry_dir_out.grid(row=6, column=1, padx=grid_padx, pady=grid_pady)
        button_dir_out = ttk.Button(
            master=paths_grid,
            text="Browse",
            style="File.TButton",
        )
        button_dir_out.grid(row=6, column=2, padx=grid_padx, pady=grid_pady)


        label_patch = ttk.Label(
            master=paths_grid,
            text="4. Start patching!",
        )
        label_patch.grid(
            row=7, column=0, columnspan=3, padx=grid_padx, pady=grid_pady
        )
        button_patch = ttk.Button(
            master=paths_grid,
            text="Patch",
            style="Patch.TButton",
        )
        button_patch.grid(
            row=8, column=0, columnspan=3, padx=grid_padx, pady=grid_pady
        )

        button_jar_in.configure(
            command=lambda: self._browse_jar_in(
                jar_entry=entry_jar_in,
                jar_string_var=jar_in_text,
                sp_entry=entry_sp_in,
                sp_string_var=sp_in_text,
            )
        )
        button_sp_in.configure(
            command=lambda: self._browse_sp_in(
                jar_entry=entry_jar_in,
                jar_string_var=jar_in_text,
                sp_entry=entry_sp_in,
                sp_string_var=sp_in_text,
            )
        )
        save_radio_new.configure(
            command=lambda: self._change_save_opt(save_radio_var, save_file_grid)
        )
        save_radio_prev.configure(
            command=lambda: self._change_save_opt(save_radio_var, save_file_grid)
        )
        button_save.configure(
            command=lambda: self._browse_save(
                save_entry=entry_save,
                save_string_var=save_text,
                save_info_string_var=save_info_text,
            )
        )
        button_dir_out.configure(
            command=lambda: self._browse_dir(
                dir_entry=entry_dir_out,
                dir_string_var=dir_out_text,
            )
        )

        button_patch.config(
            command=lambda: self._patch(
                path_in=jar_in_text.get(),
                path_out=dir_out_text.get(),
            )
        )

        paths_grid.pack()
        main.pack()

        root.mainloop()

    def _change_save_opt(
        self,
        save_var: tk.IntVar,
        save_file_grid: tk.Frame,
    ):
        for child in save_file_grid.children.values():
            child.configure(state="enabled" if save_var.get() else "disabled")

    def _browse_jar_in(
        self,
        jar_entry: tk.Entry,
        jar_string_var: tk.StringVar,
        sp_entry: tk.Entry,
        sp_string_var: tk.StringVar,
    ):
        file = fd.askopenfile(filetypes=[("Java archive (*.jar)", "*.jar")])
        if not file:
            return

        path_jar = Path(file.name)
        path_jar.resolve()
        if not path_jar.is_file():
            return

        jar_string_var.set(path_jar)
        jar_entry.xview("end")

        if not sp_string_var.get():
            path_sp = path_jar.parent.parent / "sp" / f"{path_jar.stem}.sp"
            path_sp.resolve()
            if not path_sp.is_file():
                return

            sp_string_var.set(path_sp)
            sp_entry.xview("end")

    def _browse_sp_in(
        self,
        jar_entry: tk.Entry,
        jar_string_var: tk.StringVar,
        sp_entry: tk.Entry,
        sp_string_var: tk.StringVar,
    ):
        file = fd.askopenfile(filetypes=[("Scratchpad (*.sp)", "*.sp")])
        if not file:
            return

        path_sp = Path(file.name)
        path_sp.resolve()
        if not path_sp.is_file():
            return

        sp_string_var.set(path_sp)
        sp_entry.xview("end")

        if not jar_string_var.get():
            path_jar = path_sp.parent.parent / "bin" / f"{path_sp.stem}.jar"
            path_jar.resolve()
            if not path_jar.is_file():
                return

            jar_string_var.set(path_jar)
            jar_entry.xview("end")

    def _browse_save(
        self,
        save_entry: tk.Entry,
        save_string_var: tk.StringVar,
        save_info_string_var: tk.StringVar,
    ):
        file = fd.askopenfile(filetypes=[("Scratchpad (*.sp)", "*.sp")])
        if not file:
            return

        file_path = Path(file.name)
        file_path.resolve()
        if not file_path.is_file():
            return

        # Do some basic checks on the save
        sp = file_path.read_bytes()
        (sp_size,) = struct.unpack_from("<I", sp, 0)
        if sp_size == 511900:
            (chapter_no,) = struct.unpack_from(">I", sp, 0x40 + 300 + 355 * 4)
            save_info_string_var.set(f"Phantom of Network, Chapter {chapter_no}")
        elif sp_size == 512000:
            (chapter_no,) = struct.unpack_from(">I", sp, 0x40 + 400 + 444 * 4)
            save_info_string_var.set(f"Legend of Network, Chapter {chapter_no}")
        else:
            save_info_string_var.set(f"INVALID SAVE DATA")

        save_string_var.set(file_path)
        save_entry.xview("end")

    def _browse_dir(
        self,
        dir_entry: tk.Entry,
        dir_string_var: tk.StringVar,
    ):
        dir = fd.askdirectory()
        if not dir:
            return

        dir_path = Path(dir)
        dir_path.resolve()
        if not dir_path.is_dir():
            return

        dir_string_var.set(dir_path)
        dir_entry.xview("end")

    def _patch(self, path_in: str, path_out: str):
        try:
            Patcher(path_in=path_in, path_out=path_out).patch()
        except Exception as ex:
            mb.showerror(title="Error", message=f"{ex}")
        else:
            mb.showinfo(title="Info", message="Patched successfully!")
            self._window.destroy()
