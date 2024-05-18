import math
import os
import re
import struct
import sys
import tkinter as tk
import tkinter.filedialog as fd
import tkinter.messagebox as mb
import tkinter.scrolledtext as st
import tkinter.ttk as ttk
import toml
import traceback
import webbrowser
from concurrent.futures import Future, ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageTk
from semver import Version
from typing import Callable
from zipfile import ZipFile

if sys.version_info >= (3, 11):
    from typing import Self
else:
    from typing_extensions import Self

from . import images
from .enums import *
from .patcher import Patcher
from .sp import init_save, get_player_id, set_player_id, migrate_save, rebuild_cache


class GUI(object):
    _name_regex = re.compile(r"[ !\"#$%&'()*+,\-.\/0-9:;<=>?@A-Z\[\]^_`a-z{|}]{1,12}")

    def __init__(self, title: str, version: str):
        self._title: str = title
        self._version: Version = Version.parse(version)

        self._window_width: int = 500
        self._window_height: int = 550
        self._header_height: int = 75
        self._navi_height: int = 75
        self._entry_width: int = 40
        self._grid_padx: int = 5
        self._grid_pady: int = 5
        self._page_top_height: int = 20
        self._page_bottom_height: int = 5
        self._page_width: int = 400
        self._page_marginx: int = 20
        self._page_marginy: int = 25
        self._info_label_width: int = 9
        self._info_value_width: int = 45
        self._shadow_height: int = 5

        self._window: tk.Tk | None = None
        self._head: tk.Widget | None = None
        self._navi: tk.Widget | None = None
        self._page: tk.Widget | None = None
        self._bg: tk.Widget | None = None

        self._prev_button: tk.Button | None = None
        self._next_button: tk.Button | None = None

        self._progress_bar: ttk.Progressbar | None = None

        self._var_patch_path: tk.StringVar | None = None
        self._var_patch_name: tk.StringVar | None = None
        self._var_patch_game: tk.StringVar | None = None
        self._var_patch_author: tk.StringVar | None = None
        self._var_patch_version: tk.StringVar | None = None
        self._var_patch_url: tk.StringVar | None = None
        self._var_patch_url_display: tk.StringVar | None = None
        self._var_patch_license: tk.StringVar | None = None
        self._var_patch_license_accepted: tk.IntVar | None = None
        self._var_in_jar_path: tk.StringVar | None = None
        self._var_in_sp_path: tk.StringVar | None = None
        self._var_save_migrate_option: tk.IntVar | None = None
        self._var_in_save_path: tk.StringVar | None = None
        self._var_player_id_option: tk.IntVar | None = None
        self._var_player_id_name: tk.StringVar | None = None
        self._var_out_dir_path: tk.StringVar | None = None
        self._var_progress: tk.IntVar | None = None

        self._prev_page: Callable[[Self, tk.Widget], tk.Widget] | None = None
        self._next_page: Callable[[Self, tk.Widget], tk.Widget] | None = None

        self._patch_zip: ZipFile | None = None
        self._patch_manifest: dict | None = None
        self._patch_game: Game | None = None
        self._in_jar: ZipFile | None = None
        self._in_sp: bytes | None = None
        self._in_save: bytes | None = None
        self._save_player_id_name: str | None = None
        self._can_exit: bool = True

        self._patcher_future: Future | None = None
        self._executor: ThreadPoolExecutor = ThreadPoolExecutor()
        self._patcher_error: str = ""

        self._resampling: Image.Resampling = Image.Resampling.BICUBIC
        self._img_icon: ImageTk.PhotoImage | None = None
        self._img_header: ImageTk.PhotoImage | None = None
        self._img_logo: ImageTk.PhotoImage | None = None
        self._img_navi: ImageTk.PhotoImage | None = None
        self._img_bg: ImageTk.PhotoImage | None = None
        self._img_page_top: ImageTk.PhotoImage | None = None
        self._img_page_bottom: ImageTk.PhotoImage | None = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._executor.shutdown()

    @staticmethod
    def _name_valid(name: str | None) -> bool:
        return name and name.strip() and GUI._name_regex.fullmatch(name)

    @staticmethod
    def _make_entry_readonly(entry: tk.Entry):
        def focus_next(event: tk.Event):
            event.widget.tk_focusNext().focus()
            return "break"

        def focus_prev(event: tk.Event):
            event.widget.tk_focusPrev().focus()
            return "break"

        # entry_browse.bind("<1>", lambda e: "break")
        entry.bind("<Control-a>", lambda e: None)
        entry.bind("<Control-c>", lambda e: None)
        entry.bind("<Shift-Tab>", focus_prev)
        entry.bind("<Tab>", focus_next)
        entry.bind("<Key>", lambda e: "break")

    def _header(self, master: tk.Widget) -> tk.Widget:
        header_w = self._window_width
        header_h = self._header_height

        bg_x = header_w // 2
        bg_y = header_h // 2
        bg_h = header_h
        bg_w = round(images.HEADER.width * bg_h / images.HEADER.height)

        logo_x = header_h // 2
        logo_y = self._grid_pady
        logo_h = header_h - self._grid_pady * 2
        logo_w = round(images.LOGO.width * logo_h / images.LOGO.height)

        version_x = header_w - header_h // 2
        version_y = header_h // 2

        if not self._img_header:
            img = images.HEADER
            img = img.resize((bg_w, bg_h), self._resampling)
            self._img_header = ImageTk.PhotoImage(img)
        if not self._img_logo:
            img = images.LOGO
            img = img.resize((logo_w, logo_h), self._resampling)
            self._img_logo = ImageTk.PhotoImage(img)

        head = ttk.Frame(
            master=master,
            width=header_w,
            height=header_h,
            style="Head.TFrame",
        )
        canvas = tk.Canvas(
            master=head,
            width=header_w,
            height=header_h,
            highlightthickness=0,
        )

        canvas.create_image(
            (bg_x, bg_y),
            anchor=tk.CENTER,
            image=self._img_header,
        )
        canvas.create_image(
            (logo_x, logo_y),
            anchor=tk.NW,
            image=self._img_logo,
        )
        canvas.create_text(
            (version_x, version_y),
            anchor=tk.E,
            text=f"Patcher v{self._version}",
            fill="white",
        )
        canvas.grid(column=0, row=0, sticky=tk.NSEW)

        def motion(e):
            if (
                e.x >= logo_x - self._grid_padx
                and e.x < logo_x + logo_w + self._grid_padx
                and e.y >= logo_y - self._grid_pady
                and e.y < logo_y + logo_h + self._grid_pady
            ):
                canvas.configure(cursor="hand2")
                canvas.bind(
                    "<1>", lambda _: self._open_url("https://www.therockmanexezone.com")
                )
            else:
                canvas.configure(cursor="arrow")
                canvas.bind("<1>", lambda _: None)

        canvas.bind("<Motion>", motion)

        return head

    def _navigation(self, master: tk.Widget) -> tk.Widget:
        navi_w = self._window_width
        navi_h = self._navi_height

        bg_x = navi_w // 2
        bg_y = navi_h // 2
        bg_h = navi_h
        bg_w = round(images.HEADER.width * bg_h / images.HEADER.height)

        if not self._img_navi:
            img = images.HEADER
            img = img.resize((bg_w, bg_h), self._resampling)
            self._img_navi = ImageTk.PhotoImage(img)

        navi = tk.Frame(
            master=master,
            width=navi_w,
            height=navi_h,
        )
        canvas = tk.Canvas(
            master=navi,
            width=navi_w,
            height=navi_h,
            highlightthickness=0,
        )
        navi.rowconfigure(0, weight=1)
        navi.rowconfigure(1, weight=0)
        navi.rowconfigure(2, weight=1)
        navi.columnconfigure(0, weight=1)
        navi.columnconfigure(1, weight=0)
        navi.columnconfigure(2, weight=1)
        navi.columnconfigure(3, weight=0)
        navi.columnconfigure(4, weight=1)

        canvas.create_image(
            (bg_x, bg_y),
            anchor=tk.CENTER,
            image=self._img_navi,
        )

        self._prev_button = ttk.Button(
            master=navi,
            text="< Back",
            style="Navi.TButton",
            command=lambda: self._open_page(self._prev_page),
        )
        self._prev_button.grid(
            row=1,
            column=1,
            padx=self._grid_padx,
            pady=self._grid_pady,
            sticky=tk.W,
        )

        self._next_button = ttk.Button(
            master=navi,
            text="Next >",
            style="Navi.TButton",
            command=lambda: self._open_page(self._next_page),
        )
        self._next_button.grid(
            row=1,
            column=3,
            padx=self._grid_padx,
            pady=self._grid_pady,
            sticky=tk.E,
        )

        canvas.place(relx=0, rely=0, anchor=tk.NW)

        return navi

    def _patch_has_license(self):
        if self._patch_zip:
            return "license.txt" in self._patch_zip.namelist()

    def _sp_is_valid(self, sp: bytes, show_message: bool = False) -> bool:
        # Do some basic checks on the save
        (sp_size,) = struct.unpack_from("<I", sp, 0)
        if not (
            (self._patch_game == Game.PON and sp_size == 511900)
            or (self._patch_game == Game.LON and sp_size == 512000)
        ):
            if show_message:
                mb.showerror(
                    title=self._title,
                    message=f"This .SP file is not for {self._patch_game.value}!",
                    parent=self._window,
                )
            return False
        return True

    def _open_page(self, page: Callable[[Self, tk.Widget], tk.Widget] | None = None):
        if self._page:
            self._page.destroy()
        print(f"open page: {page}")
        self._page = page(self._window)
        self._page.configure(style="Page.TFrame")
        self._page.grid(column=1, row=3, sticky=tk.NSEW)
        self._page.focus()

    def _open_url(self, url: str):
        if url.lower().startswith("http://") or url.lower().startswith("https://"):
            webbrowser.open(url)

    def _open_file(
        self,
        entry: tk.Entry | None = None,
        var_entry: tk.StringVar | None = None,
        filetypes: list[tuple[str, str]] = [],
        callback: Callable[[Path, bytes], bool] = None,
    ):
        filetypes.append(("All files (*.*)", "*.*"))
        file = fd.askopenfile(filetypes=filetypes)
        if not file:
            return

        path = Path(file.name)
        path.resolve()
        if not path.is_file():
            return

        if callback:
            try:
                file_bytes = path.read_bytes()
            except:
                mb.showerror(
                    title=self._title,
                    message="Cannot open file!",
                    parent=self._window,
                )
                return
            if not callback(path, file_bytes):
                return
        if var_entry:
            var_entry.set(path)
        if entry:
            entry.xview("end")

    def _open_dir(
        self,
        entry: tk.Entry | None = None,
        var_entry: tk.StringVar | None = None,
        callback: Callable[[Path], bool] = None,
    ):
        dir = fd.askdirectory()
        if not dir:
            return

        path = Path(dir)
        path.resolve()
        if not path.is_dir():
            return

        if callback:
            if not callback(path):
                return
        if var_entry:
            var_entry.set(path)
        if entry:
            entry.xview("end")

    def _browse_dir(
        self,
        master: tk.Widget,
        var: tk.StringVar | None = None,
        callback: Callable[[Path], bool] | None = None,
    ) -> tk.Widget:
        return self._browse(
            master=master,
            var=var,
            command=lambda entry, var: self._open_dir(
                entry=entry,
                var_entry=var,
                callback=callback,
            ),
        )

    def _browse_file(
        self,
        master: tk.Widget,
        var: tk.StringVar | None = None,
        filetypes: list[tuple[str, str]] = [],
        callback: Callable[[Path, bytes], bool] | None = None,
    ) -> tk.Widget:
        return self._browse(
            master=master,
            var=var,
            command=lambda entry, var: self._open_file(
                entry=entry,
                var_entry=var,
                filetypes=filetypes,
                callback=callback,
            ),
        )

    def _browse(
        self,
        master: tk.Widget,
        var: tk.StringVar | None = None,
        command: Callable[[], None] | None = None,
    ) -> tk.Widget:
        grid = ttk.Frame(
            master=master,
            style="Page.TFrame",
        )
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=0)

        var_path = var if var else tk.StringVar()

        entry_browse = ttk.Entry(
            master=grid,
            style="File.TEntry",
            width=self._entry_width,
            textvariable=var_path,
            cursor="arrow",
        )
        GUI._make_entry_readonly(entry_browse)
        entry_browse.grid(
            column=0,
            row=0,
            padx=self._grid_padx,
            pady=self._grid_pady,
        )
        entry_browse.xview("end")

        button_browse = ttk.Button(
            master=grid,
            text="Browse...",
            style="Browse.TButton",
        )
        button_browse.grid(
            column=1,
            row=0,
            padx=self._grid_padx,
            pady=self._grid_pady,
        )
        button_browse.configure(
            command=lambda: command(entry_browse, var_path),
        )

        return grid

    def _page_select_patch(self, master: tk.Widget) -> tk.Widget:
        def update_navigation():
            self._prev_page = None
            self._prev_button.configure(text="< Back")
            self._prev_button.configure(state=tk.DISABLED)
            if self._patch_zip:
                if self._patch_has_license():
                    self._next_page = self._page_license
                else:
                    self._next_page = self._page_in_files
                self._next_button.configure(state=tk.NORMAL)
            else:
                self._next_button.configure(state=tk.DISABLED)

        def load_patch(patch_path: Path, patch_bytes: bytes) -> bool:
            try:
                patch_io = BytesIO(patch_bytes)
                patch_zip = ZipFile(patch_io)
                manifest_bytes = patch_zip.read("manifest.toml")
                manifest_str = manifest_bytes.decode()
                manifest = toml.loads(manifest_str)

                patcher_version = Version.parse(manifest["patcher_version"])
                if patcher_version > self._version:
                    mb.showerror(
                        title=self._title,
                        message=f"This patch requires patcher version {patcher_version} or newer.",
                        parent=self._window,
                    )
                    return False

                for x in Game:
                    if x.value == manifest["game"]:
                        patch_game = x
                        break
                else:
                    mb.showerror(
                        title=self._title,
                        message=f"Patch for game \"{manifest['game']}\" is not supported.",
                        parent=self._window,
                    )
                    return False

                patch_name = manifest["name"]
                patch_author = manifest["author"]
                patch_version = manifest["version"]
                patch_url = manifest["url"]
            except Exception as ex:
                mb.showerror(
                    title=self._title,
                    message="Selected file is not a valid patch!",
                    detail=f"Exception: {ex}",
                    parent=self._window,
                )
                return False
            self._var_patch_name.set(patch_name)
            self._var_patch_game.set(patch_game.value)
            self._var_patch_author.set(patch_author)
            self._var_patch_version.set(patch_version)
            self._var_patch_url.set(patch_url)
            self._var_patch_url_display.set("Click to open")
            self._patch_zip = patch_zip
            self._patch_manifest = manifest
            self._patch_game = patch_game

            # Rebuild info grid
            nonlocal info_grid
            info_grid.destroy()
            info_grid = self._patch_info_grid(master=grid)
            info_grid.grid(column=0, row=2, padx=self._grid_padx, pady=self._grid_pady)

            # Reset next pages
            self._var_patch_license_accepted.set(0)
            self._var_in_jar_path.set("")
            self._var_in_sp_path.set("")
            self._var_save_migrate_option.set(value=SaveMigrateOptions.INVALID.value)
            self._var_player_id_option.set(value=PlayerIdOptions.INVALID.value)
            self._var_player_id_name.set("")
            self._var_in_save_path.set("")
            self._var_out_dir_path.set("")
            self._in_jar = None
            self._in_sp = None
            self._in_save = None
            self._save_player_id_name = None
            print(f"loaded patch: {patch_path.name}")
            update_navigation()
            return True

        update_navigation()

        page = ttk.Frame(
            master=master,
            style="Page.TFrame",
        )

        page.columnconfigure(0, weight=1)
        page.columnconfigure(1, weight=0)
        page.columnconfigure(2, weight=1)

        page.rowconfigure(0, weight=1)
        page.rowconfigure(1, weight=0)
        page.rowconfigure(2, weight=1)

        grid = ttk.Frame(
            master=page,
            style="Page.TFrame",
        )

        step_label = ttk.Label(
            master=grid,
            text='Click "Browse" and select the patch file, then click "Next".',
            justify=tk.CENTER,
            style="Page.TLabel",
        )
        step_label.grid(
            column=0,
            row=0,
            padx=self._grid_padx,
            pady=self._grid_pady,
        )

        browse = self._browse_file(
            master=grid,
            var=self._var_patch_path,
            filetypes=[("Rockman EXE i-appli Patch Zip (*.rpz)", "*.rpz")],
            callback=load_patch,
        )
        browse.grid(
            column=0,
            row=1,
            padx=self._grid_padx,
            pady=self._grid_pady,
        )

        info_grid = self._patch_info_grid(master=grid)
        info_grid.grid(column=0, row=2, padx=self._grid_padx, pady=self._grid_pady)

        grid.grid(column=1, row=1, sticky=tk.NSEW)

        return page

    def _game_info_grid(self, master: tk.Widget) -> tk.Widget:
        info_grid_label = ttk.Label(
            master,
            text="Game info",
            style="Page.TLabel",
        )
        info_grid = ttk.Labelframe(
            master=master,
            labelwidget=info_grid_label,
            style="Page.TLabelframe",
        )
        info_grid.columnconfigure(0, weight=0)
        info_grid.columnconfigure(1, weight=1)

        label_game = ttk.Label(
            master=info_grid,
            text="Game: ",
            width=self._info_label_width,
            style="Page.TLabel",
        )
        label_game.grid(
            column=0, row=0, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.E
        )

        label_patch = ttk.Label(
            master=info_grid,
            text="Patch: ",
            width=self._info_label_width,
            style="Page.TLabel",
        )
        label_patch.grid(
            column=0, row=1, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.E
        )

        label_game2 = ttk.Label(
            master=info_grid,
            text=self._patch_game.value,
            width=self._info_value_width,
            style="Page.TLabel",
        )
        label_game2.grid(
            column=1, row=0, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.W
        )

        label_patch2 = ttk.Label(
            master=info_grid,
            text=f"{self._var_patch_name.get()} v{self._var_patch_version.get()}",
            width=self._info_value_width,
            style="Page.TLabel",
        )
        label_patch2.grid(
            column=1, row=1, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.W
        )

        label_game.configure(state=tk.DISABLED)
        label_patch.configure(state=tk.DISABLED)

        return info_grid

    def _save_info_grid(self, master: tk.Widget) -> tk.Widget:
        info_grid_label = ttk.Label(
            master=master,
            text="Save info",
            style="Page.TLabel",
        )
        info_grid = ttk.Labelframe(
            master=master,
            labelwidget=info_grid_label,
            style="Page.TLabelframe",
        )
        info_grid.columnconfigure(0, weight=0)
        info_grid.columnconfigure(1, weight=1)

        val_location = "Start of Chapter 1"
        val_stats = "100 HP  \u2013  0 Zennys  \u2013  0 BugFrags"

        game_specific_label = ""
        game_specific_info = ""

        # Parse save data
        sp = self._get_active_save()
        match self._patch_game:
            case Game.PON:
                if sp:
                    (menu,) = struct.unpack_from(">i", sp, 0x40 + 300 + 16 * 4)
                    (max_hp,) = struct.unpack_from(">i", sp, 0x40 + 300 + 3 * 4)
                    (zenny, bugfrag) = struct.unpack_from(">ii", sp, 0x40 + 300 + 5 * 4)
                    (cyberworld_no,) = struct.unpack_from(">i", sp, 0x40 + 300 + 0 * 4)
                    (real_world_no,) = struct.unpack_from(
                        ">i", sp, 0x40 + 300 + 354 * 4
                    )
                    (chapter_no, chapter_flag) = struct.unpack_from(
                        ">ii", sp, 0x40 + 300 + 355 * 4
                    )
                    val_location = f"Chapter {chapter_no}"
                    if chapter_flag >= 0:
                        if menu == 3:
                            # Cyberworld
                            map_name = (
                                PON_CYBERWORLD_MAPS[cyberworld_no]
                                if cyberworld_no < len(PON_CYBERWORLD_MAPS)
                                else "???"
                            )
                            val_location += f"  \u2013  {map_name}"
                        else:
                            # Real world
                            map_name = (
                                PON_REAL_WORLD_MAPS[real_world_no]
                                if real_world_no < len(PON_REAL_WORLD_MAPS)
                                else "???"
                            )
                            val_location += f"  \u2013  {map_name}"
                    else:
                        val_location = f"Start of Chapter {chapter_no}"
                    val_stats = f"{max_hp} HP  \u2013  {zenny} Zennys  \u2013  {bugfrag} BugFrags"
                game_specific_label = "Player ID: "
                if self._var_player_id_name:
                    game_specific_info = self._var_player_id_name.get()
            case Game.LON:
                play_time = 0
                if sp:
                    (menu,) = struct.unpack_from(">i", sp, 0x40 + 400 + 16 * 4)
                    (max_hp,) = struct.unpack_from(">i", sp, 0x40 + 400 + 3 * 4)
                    (zenny, bugfrag) = struct.unpack_from(">ii", sp, 0x40 + 400 + 5 * 4)
                    (cyberworld_no,) = struct.unpack_from(">i", sp, 0x40 + 400 + 0 * 4)
                    (real_world_no,) = struct.unpack_from(
                        ">i", sp, 0x40 + 400 + 443 * 4
                    )
                    (chapter_no, chapter_flag) = struct.unpack_from(
                        ">ii", sp, 0x40 + 400 + 444 * 4
                    )
                    (play_time,) = struct.unpack_from(">i", sp, 0x40 + 400 + 536 * 4)
                    if play_time > 359999:
                        play_time = 359999
                    if chapter_no == 9:
                        val_location = f"Chapter 8+"
                    else:
                        val_location = f"Chapter {chapter_no}"
                    if chapter_flag >= 0:
                        if menu == 3:
                            # Cyberworld
                            map_name = (
                                LON_CYBERWORLD_MAPS[cyberworld_no]
                                if cyberworld_no < len(LON_CYBERWORLD_MAPS)
                                else "???"
                            )
                            val_location += f"  \u2013  {map_name}"
                        else:
                            # Real world
                            map_name = (
                                LON_REAL_WORLD_MAPS[real_world_no]
                                if real_world_no < len(LON_REAL_WORLD_MAPS)
                                else "???"
                            )
                            val_location += f"  \u2013  {map_name}"
                    val_stats = f"{max_hp} HP  \u2013  {zenny} Zennys  \u2013  {bugfrag} BugFrags"
                game_specific_label = "Play Time: "
                game_specific_info = f"{play_time//3600:02}:{play_time%3600//60:02}:{play_time%3600%60:02}"
            case _:
                assert False

        label_location = ttk.Label(
            master=info_grid,
            text="Saved at: ",
            width=self._info_label_width,
            style="Page.TLabel",
        )
        label_location.grid(
            column=0, row=0, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.E
        )
        label_location.configure(state=tk.DISABLED)

        label_stats = ttk.Label(
            master=info_grid,
            text="Stats: ",
            width=self._info_label_width,
            style="Page.TLabel",
        )
        label_stats.grid(
            column=0, row=1, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.E
        )
        label_stats.configure(state=tk.DISABLED)

        if game_specific_label:
            label_game_specific = ttk.Label(
                master=info_grid,
                text=game_specific_label,
                width=self._info_label_width,
                style="Page.TLabel",
            )
            label_game_specific.grid(
                column=0, row=2, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.E
            )
            label_game_specific.configure(state=tk.DISABLED)

        label_location2 = ttk.Label(
            master=info_grid,
            text=val_location,
            width=self._info_value_width,
            style="Page.TLabel",
        )
        label_location2.grid(
            column=1, row=0, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.W
        )

        label_stats2 = ttk.Label(
            master=info_grid,
            text=val_stats,
            width=self._info_value_width,
            style="Page.TLabel",
        )
        label_stats2.grid(
            column=1, row=1, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.W
        )

        if game_specific_label:
            label_game_specific2 = ttk.Label(
                master=info_grid,
                text=game_specific_info,
                width=self._info_value_width,
                style="Page.TLabel",
            )
            label_game_specific2.grid(
                column=1, row=2, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.W
            )

        return info_grid

    def _get_active_save(self) -> bytes | None:
        sp = None
        match self._var_save_migrate_option.get():
            case SaveMigrateOptions.MIGRATE_ORIGINAL.value:
                sp = self._in_sp
            case SaveMigrateOptions.MIGRATE_EXISTING.value:
                sp = self._in_save
        return sp

    def _patch_info_grid(self, master: tk.Widget, full: bool = True) -> tk.Widget:
        info_grid_label = ttk.Label(
            master,
            text="Patch info",
            style="Page.TLabel",
        )
        info_grid = ttk.Labelframe(
            master=master,
            labelwidget=info_grid_label,
            style="Page.TLabelframe",
        )
        # trick to avoid URL hitbox being too wide
        info_grid.columnconfigure(0, weight=0)
        info_grid.columnconfigure(1, weight=0)
        info_grid.columnconfigure(2, weight=1)

        label_name = ttk.Label(
            master=info_grid,
            text="Name: ",
            width=self._info_label_width,
            style="Page.TLabel",
        )
        label_name.grid(
            column=0, row=0, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.E
        )

        label_game = ttk.Label(
            master=info_grid,
            text="Game: ",
            width=self._info_label_width,
            style="Page.TLabel",
        )
        label_game.grid(
            column=0, row=1, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.E
        )

        if full:
            label_author = ttk.Label(
                master=info_grid,
                text="Author: ",
                width=self._info_label_width,
                style="Page.TLabel",
            )
            label_author.grid(
                column=0, row=2, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.E
            )

        label_version = ttk.Label(
            master=info_grid,
            text="Version: ",
            width=self._info_label_width,
            style="Page.TLabel",
        )
        label_version.grid(
            column=0, row=3, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.E
        )

        if full:
            label_url = ttk.Label(
                master=info_grid,
                text="Website: ",
                width=self._info_label_width,
                style="Page.TLabel",
            )
            label_url.grid(
                column=0, row=4, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.E
            )

        label_name2 = ttk.Label(
            master=info_grid,
            textvariable=self._var_patch_name,
            width=self._info_value_width,
            style="Page.TLabel",
        )
        label_name2.grid(
            column=1,
            row=0,
            padx=self._grid_padx,
            pady=self._grid_pady,
            sticky=tk.W,
            columnspan=2,
        )

        label_game2 = ttk.Label(
            master=info_grid,
            textvariable=self._var_patch_game,
            width=self._info_value_width,
            style="Page.TLabel",
        )
        label_game2.grid(
            column=1,
            row=1,
            padx=self._grid_padx,
            pady=self._grid_pady,
            sticky=tk.W,
            columnspan=2,
        )

        if full:
            label_author2 = ttk.Label(
                master=info_grid,
                textvariable=self._var_patch_author,
                width=self._info_value_width,
                style="Page.TLabel",
            )
            label_author2.grid(
                column=1,
                row=2,
                padx=self._grid_padx,
                pady=self._grid_pady,
                sticky=tk.W,
                columnspan=2,
            )

        label_version2 = ttk.Label(
            master=info_grid,
            textvariable=self._var_patch_version,
            width=self._info_value_width,
            style="Page.TLabel",
        )
        label_version2.grid(
            column=1,
            row=3,
            padx=self._grid_padx,
            pady=self._grid_pady,
            sticky=tk.W,
            columnspan=2,
        )

        if full:
            label_url2 = ttk.Label(
                master=info_grid,
                textvariable=self._var_patch_url_display,
                width=self._info_value_width,
                style="Url.TLabel",
            )
            label_url2.grid(
                column=1,
                row=4,
                padx=self._grid_padx,
                pady=self._grid_pady,
                sticky=tk.NSEW,
            )
            label_url2.bind("<1>", lambda e: self._open_url(self._var_patch_url.get()))

        if not self._patch_zip:
            label_name.configure(state=tk.DISABLED)
            label_game.configure(state=tk.DISABLED)
            if full:
                label_author.configure(state=tk.DISABLED)
            label_version.configure(state=tk.DISABLED)
            if full:
                label_url.configure(state=tk.DISABLED)
        else:
            if full:
                label_url2.configure(cursor="hand2")

        # Remove these lines to have labels show up black
        label_name.configure(state=tk.DISABLED)
        label_game.configure(state=tk.DISABLED)
        if full:
            label_author.configure(state=tk.DISABLED)
        label_version.configure(state=tk.DISABLED)
        if full:
            label_url.configure(state=tk.DISABLED)

        return info_grid

    def _page_license(self, master: tk.Widget) -> tk.Widget:
        def update_navigation():
            self._prev_page = self._page_select_patch
            self._prev_button.configure(text="< Back")
            self._prev_button.configure(state=tk.NORMAL)

            accepted = (
                self._var_patch_license_accepted
                and self._var_patch_license_accepted.get()
            )
            print(f"accepted license: {accepted}")
            if accepted:
                self._next_page = self._page_in_files
                self._next_button.configure(state=tk.NORMAL)
            else:
                self._next_page = None
                self._next_button.configure(state=tk.DISABLED)

        update_navigation()

        page = ttk.Frame(
            master=master,
            style="Page.TFrame",
        )

        page.columnconfigure(0, weight=1)
        page.columnconfigure(1, weight=0)
        page.columnconfigure(2, weight=1)

        page.rowconfigure(0, weight=1)
        page.rowconfigure(1, weight=0)
        page.rowconfigure(2, weight=1)

        grid = ttk.Frame(
            master=page,
            style="Page.TFrame",
        )

        step_label = ttk.Label(
            master=grid,
            text="This patch has a license or terms of use.\nYou must agree before continuing.",
            justify=tk.CENTER,
            style="Page.TLabel",
        )
        step_label.grid(column=0, row=0, padx=self._grid_padx, pady=self._grid_pady)

        license_text = st.ScrolledText(master=grid, width=50, height=14, wrap="word")
        license_text.configure(cursor="arrow", font=("helvetica 9"))
        GUI._make_entry_readonly(license_text)
        license_text.grid(column=0, row=1, padx=self._grid_padx, pady=self._grid_pady)

        # Workaround for incorrect scrollbar size
        def insert_text(e):
            license_text.insert(tk.INSERT, self._patch_zip.read("license.txt").decode())
            license_text.unbind("<Expose>")

        license_text.bind("<Expose>", insert_text)

        agree_checkbox = ttk.Checkbutton(
            master=grid,
            text="I understand and agree to these terms",
            variable=self._var_patch_license_accepted,
            command=update_navigation,
            style="Page.TCheckbutton",
        )
        agree_checkbox.grid(column=0, row=2, padx=self._grid_padx, pady=self._grid_pady)

        grid.grid(column=1, row=1)

        return page

    def _page_in_files(self, master: tk.Widget) -> tk.Widget:
        def update_navigation():
            if self._patch_has_license():
                self._prev_page = self._page_license
            else:
                self._prev_page = self._page_select_patch
            self._prev_button.configure(text="< Back")
            self._prev_button.configure(state=tk.NORMAL)

            if self._in_jar and self._in_sp:
                self._next_page = self._page_save_options
                self._next_button.configure(state=tk.NORMAL)
            else:
                self._next_page = None
                self._next_button.configure(state=tk.DISABLED)

        def check_matching_jar_sp():
            if (
                self._var_in_jar_path
                and self._var_in_jar_path.get()
                and self._var_in_sp_path
                and self._var_in_sp_path.get()
            ):
                try:
                    jar_path = Path(self._var_in_jar_path.get())
                    sp_path = Path(self._var_in_sp_path.get())
                    if (
                        jar_path.parent.stem == "bin"
                        and sp_path.parent.stem == "sp"
                        and jar_path.parent.parent == sp_path.parent.parent
                    ):
                        # Correct DoJa folder structure, should be OK
                        return
                    if jar_path.parent.name == sp_path.parent.name:
                        # Same folder, maybe OK
                        return
                    if jar_path.stem == sp_path.stem:
                        # Same filename without extension, probably ok???
                        return
                except:
                    pass
                mb.showwarning(
                    title=self._title,
                    message="Warning: .JAR and .SP may not be matching.",
                    parent=self._window,
                )

        def validate_jar(
            jar_path: Path, jar_bytes: bytes, show_message: bool = False
        ) -> bool:
            try:
                jar_io = BytesIO(jar_bytes)
                jar_zip = ZipFile(jar_io)
            except Exception as ex:
                if show_message:
                    mb.showerror(
                        title=self._title,
                        message="Selected file is not a valid .JAR file!",
                        detail=f"Exception: {ex}",
                        parent=self._window,
                    )
                return False
            self._in_jar = jar_zip
            self._var_in_jar_path.set(str(jar_path))
            entry_jar.xview("end")
            print(f"loaded jar: {jar_path.name}")
            return True

        def validate_sp(
            sp_path: Path, sp_bytes: bytes, show_message: bool = False
        ) -> bool:
            try:
                if not self._sp_is_valid(sp_bytes, show_message=show_message):
                    return False
            except Exception as ex:
                if show_message:
                    mb.showerror(
                        title=self._title,
                        message="Selected file is not a valid .SP file!",
                        detail=f"Exception: {ex}",
                        parent=self._window,
                    )
                return False
            self._in_sp = sp_bytes
            self._var_in_sp_path.set(str(sp_path))
            entry_sp.xview("end")
            print(f"loaded sp: {sp_path.name}")
            return True

        def load_jar(jar_path: Path, jar_bytes: bytes) -> bool:
            if not validate_jar(jar_path, jar_bytes, show_message=True):
                return False
            if not self._var_in_sp_path.get():
                for sp_path in [
                    jar_path.parent.parent / "sp" / f"{jar_path.stem}.sp",
                    jar_path.parent / f"{jar_path.stem}.sp",
                ]:
                    try:
                        sp_path.resolve()
                        sp_bytes = sp_path.read_bytes()
                        print("auto loading sp")
                        if validate_sp(sp_path, sp_bytes):
                            mb.showinfo(
                                title=self._title,
                                message="Automatically found matching .SP file!",
                                parent=self._window,
                            )
                        else:
                            mb.showwarning(
                                title=self._title,
                                message=f"Found a matching .SP file, but it is not for {self._patch_game.value}!\nYou may have selected the wrong .JAR file.",
                                parent=self._window,
                            )
                    except:
                        pass
            update_navigation()
            check_matching_jar_sp()
            return True

        def load_sp(sp_path: Path, sp_bytes: bytes) -> bool:
            if not validate_sp(sp_path, sp_bytes, show_message=True):
                return False
            if not self._var_in_jar_path.get():
                for jar_path in [
                    sp_path.parent.parent / "bin" / f"{sp_path.stem}.jar",
                    sp_path.parent / f"{sp_path.stem}.jar",
                ]:
                    try:
                        jar_path.resolve()
                        jar_bytes = jar_path.read_bytes()
                        print("auto loading jar")
                        if validate_jar(jar_path, jar_bytes):
                            mb.showinfo(
                                title=self._title,
                                message="Automatically found matching .JAR file!",
                                parent=self._window,
                            )
                    except:
                        pass
            update_navigation()
            check_matching_jar_sp()
            return True

        update_navigation()

        page = ttk.Frame(
            master=master,
            style="Page.TFrame",
        )

        page.columnconfigure(0, weight=1)
        page.columnconfigure(1, weight=0)
        page.columnconfigure(2, weight=1)

        page.rowconfigure(0, weight=1)
        page.rowconfigure(1, weight=0)
        page.rowconfigure(2, weight=1)

        grid = ttk.Frame(
            master=page,
            style="Page.TFrame",
        )

        step_label = ttk.Label(
            master=grid,
            text='Click "Browse" and select the ORIGINAL Japanese game files\nprovided by SciLab Secrets.',
            justify=tk.CENTER,
            style="Page.TLabel",
        )
        step_label.grid(column=0, row=0, padx=self._grid_padx, pady=self._grid_pady)

        padding = ttk.Frame(
            master=grid,
            height=10,
            style="Page.TFrame",
        )
        padding.grid(column=0, row=1, padx=self._grid_padx, pady=self._grid_pady)

        jar_label = ttk.Label(
            master=grid,
            text="Original .JAR file:",
            style="Page.TLabel",
        )
        jar_label.grid(column=0, row=2, padx=self._grid_padx, pady=0, sticky=tk.NSEW)

        browse_jar = self._browse_file(
            master=grid,
            var=self._var_in_jar_path,
            filetypes=[("Java archive (*.jar)", "*.jar")],
            callback=load_jar,
        )
        browse_jar.grid(column=0, row=3, padx=self._grid_padx, pady=self._grid_pady)

        sp_label = ttk.Label(
            master=grid,
            text="Original .SP file:",
            style="Page.TLabel",
        )
        sp_label.grid(column=0, row=4, padx=self._grid_padx, pady=0, sticky=tk.NSEW)

        browse_sp = self._browse_file(
            master=grid,
            var=self._var_in_sp_path,
            filetypes=[("Scratchpad file (*.sp)", "*.sp")],
            callback=load_sp,
        )
        browse_sp.grid(column=0, row=5, padx=self._grid_padx, pady=self._grid_pady)

        entry_jar: tk.Entry = browse_jar.children["!entry"]
        entry_sp: tk.Entry = browse_sp.children["!entry"]

        grid.grid(column=1, row=1)

        return page

    def _page_save_options(self, master: tk.Widget) -> tk.Widget:
        def update_navigation():
            self._prev_page = self._page_in_files
            self._prev_button.configure(state=tk.NORMAL)

            if (
                not self._var_save_migrate_option
                or self._var_save_migrate_option.get()
                == SaveMigrateOptions.INVALID.value
                or (
                    self._var_save_migrate_option.get()
                    == SaveMigrateOptions.MIGRATE_EXISTING.value
                    and not self._in_save
                )
            ):
                self._next_page = None
                self._next_button.configure(state=tk.DISABLED)
            else:
                match self._patch_game:
                    case Game.PON:
                        self._next_page = self._page_player_id
                    case _:
                        self._next_page = self._page_save_info
                self._next_button.configure(state=tk.NORMAL)

        def update_player_id():
            if (
                self._var_save_migrate_option
                and self._var_save_migrate_option.get()
                == SaveMigrateOptions.MIGRATE_EXISTING.value
                and self._in_save
            ):
                player_id = get_player_id(self._in_save, self._patch_game)
                if not GUI._name_valid(player_id):
                    player_id = None
                self._save_player_id_name = player_id
                if GUI._name_valid(self._save_player_id_name):
                    self._var_player_id_name.set(self._save_player_id_name)
                    self._var_player_id_option.set(PlayerIdOptions.COPY_FROM_SAVE.value)
                    return

            self._save_player_id_name = None
            if (
                self._var_player_id_option
                and self._var_player_id_option.get()
                == PlayerIdOptions.COPY_FROM_SAVE.value
            ):
                self._var_player_id_name.set("")
            self._var_player_id_option.set(PlayerIdOptions.CREATE_NEW.value)

        def update_browse(initial: bool = False):
            if (
                self._var_save_migrate_option
                and self._var_save_migrate_option.get()
                == SaveMigrateOptions.MIGRATE_EXISTING.value
            ):
                save_browse.children["!entry"].configure(state=tk.NORMAL)
                save_browse.children["!button"].configure(state=tk.NORMAL)
            else:
                save_browse.children["!entry"].configure(state=tk.DISABLED)
                save_browse.children["!button"].configure(state=tk.DISABLED)
            if not initial:
                update_player_id()
            update_navigation()

        def load_save(save_path: Path, save_bytes: bytes) -> bool:
            if not self._sp_is_valid(save_bytes, show_message=True):
                return False
            player_id = get_player_id(save_bytes, self._patch_game)
            if not GUI._name_valid(player_id):
                player_id = None
            self._in_save = save_bytes
            self._save_player_id_name = player_id
            print(f"loaded save: {save_path.name}")
            if player_id:
                print(f"Player ID: {player_id}")
            update_player_id()
            update_navigation()
            return True

        update_navigation()

        page = ttk.Frame(
            master=master,
            style="Page.TFrame",
        )

        page.columnconfigure(0, weight=1)
        page.columnconfigure(1, weight=0)
        page.columnconfigure(2, weight=1)

        page.rowconfigure(0, weight=1)
        page.rowconfigure(1, weight=0)
        page.rowconfigure(2, weight=1)

        grid = ttk.Frame(
            master=page,
            style="Page.TFrame",
        )

        step_label = ttk.Label(
            master=grid,
            text="Choose whether to start a new game or to migrate save data.",
            justify=tk.CENTER,
            style="Page.TLabel",
        )
        step_label.grid(column=0, row=0, padx=self._grid_padx, pady=self._grid_pady)

        save_group_label = ttk.Label(
            master,
            text="Save data options",
            style="Page.TLabel",
        )
        save_group = ttk.Labelframe(
            master=grid,
            labelwidget=save_group_label,
            style="Page.TLabelframe",
        )

        radio_group = ttk.Frame(
            master=save_group,
            style="Page.TFrame",
        )

        radio_new = ttk.Radiobutton(
            master=radio_group,
            text="Start a new game",
            variable=self._var_save_migrate_option,
            value=SaveMigrateOptions.NEW_GAME.value,
            command=update_browse,
            style="Page.TRadiobutton",
        )
        radio_new.grid(
            column=0, row=0, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.W
        )
        radio_orig = ttk.Radiobutton(
            master=radio_group,
            text="Migrate from Japanese version",
            variable=self._var_save_migrate_option,
            value=SaveMigrateOptions.MIGRATE_ORIGINAL.value,
            command=update_browse,
            style="Page.TRadiobutton",
        )
        radio_orig.grid(
            column=0, row=1, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.W
        )
        radio_prev = ttk.Radiobutton(
            master=radio_group,
            text="Migrate from existing save data:",
            variable=self._var_save_migrate_option,
            value=SaveMigrateOptions.MIGRATE_EXISTING.value,
            command=update_browse,
            style="Page.TRadiobutton",
        )
        radio_prev.grid(
            column=0, row=2, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.W
        )

        radio_group.grid(column=0, row=0)

        save_browse = self._browse_file(
            master=save_group,
            var=self._var_in_save_path,
            filetypes=[("Scratchpad file (*.sp)", "*.sp")],
            callback=load_save,
        )
        save_browse.grid(column=0, row=1, padx=self._grid_padx, pady=self._grid_pady)

        save_group.grid(column=0, row=1, padx=self._grid_padx, pady=self._grid_pady)

        grid.grid(column=1, row=1)

        update_browse(initial=True)

        return page

    def _page_player_id(self, master: tk.Widget) -> tk.Widget:
        def update_navigation(name: str | None = None):
            self._prev_page = self._page_save_options
            self._prev_button.configure(state=tk.NORMAL)

            if name is None and self._var_player_id_name is not None:
                name = self._var_player_id_name.get()

            if (
                not self._var_player_id_option
                or self._var_player_id_option.get() == PlayerIdOptions.INVALID.value
                or (
                    self._var_player_id_option.get() == PlayerIdOptions.CREATE_NEW.value
                    and not GUI._name_valid(name)
                )
            ):
                self._next_page = None
                self._next_button.configure(state=tk.DISABLED)
            else:
                self._next_page = self._page_save_info
                self._next_button.configure(state=tk.NORMAL)

        def update_name(initial: bool = False):
            if (
                self._var_player_id_option
                and self._var_player_id_option.get() == PlayerIdOptions.CREATE_NEW.value
            ):
                if not initial:
                    self._var_player_id_name.set("")
                id_name.configure(state=tk.NORMAL)
                id_name.configure(cursor="ibeam")
            else:
                if (
                    self._var_player_id_option
                    and self._var_player_id_option.get()
                    == PlayerIdOptions.COPY_FROM_SAVE.value
                ):
                    self._var_player_id_name.set(self._save_player_id_name)
                else:
                    self._var_player_id_name.set("")
                id_name.configure(state=tk.DISABLED)
                id_name.configure(cursor="arrow")
            update_navigation()

        def name_char(new_str: str, type: str):
            char_ok = True
            name_ok = True if GUI._name_regex.fullmatch(new_str) else False
            # Match type insert
            if type == "1" and not name_ok:
                char_ok = False
            if char_ok:
                update_navigation(new_str)
            return char_ok

        def focus_next(event: tk.Event):
            event.widget.tk_focusNext().focus()
            return "break"

        def focus_prev(event: tk.Event):
            event.widget.tk_focusPrev().focus()
            return "break"

        update_navigation()

        page = ttk.Frame(
            master=master,
            style="Page.TFrame",
        )

        page.columnconfigure(0, weight=1)
        page.columnconfigure(1, weight=0)
        page.columnconfigure(2, weight=1)

        page.rowconfigure(0, weight=1)
        page.rowconfigure(1, weight=0)
        page.rowconfigure(2, weight=1)

        grid = ttk.Frame(
            master=page,
            style="Page.TFrame",
        )

        step_label = ttk.Label(
            master=grid,
            text="Create or migrate a Player ID for use in multiplayer features.",
            justify=tk.CENTER,
            style="Page.TLabel",
        )
        step_label.grid(column=0, row=0, padx=self._grid_padx, pady=self._grid_pady)

        id_group_label = ttk.Label(
            master,
            text="Player ID",
            style="Page.TLabel",
        )
        id_group = ttk.Labelframe(
            master=grid,
            labelwidget=id_group_label,
            style="Page.TLabelframe",
        )

        radio_group = ttk.Frame(
            master=id_group,
            style="Page.TFrame",
        )

        radio_skip = ttk.Radiobutton(
            master=radio_group,
            text="Do not create a Player ID\nMultiplayer features will be unavailable!",
            variable=self._var_player_id_option,
            value=PlayerIdOptions.DO_NOT_CREATE.value,
            command=update_name,
            style="Page.TRadiobutton",
        )
        radio_skip.grid(
            column=0, row=0, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.W
        )
        radio_copy = ttk.Radiobutton(
            master=radio_group,
            text="Use Player ID from save file",
            variable=self._var_player_id_option,
            value=PlayerIdOptions.COPY_FROM_SAVE.value,
            command=update_name,
            style="Page.TRadiobutton",
        )
        radio_copy.grid(
            column=0, row=2, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.W
        )
        radio_create = ttk.Radiobutton(
            master=radio_group,
            text="Create a new Player ID",
            variable=self._var_player_id_option,
            value=PlayerIdOptions.CREATE_NEW.value,
            command=update_name,
            style="Page.TRadiobutton",
        )
        radio_create.grid(
            column=0, row=3, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.W
        )

        radio_group.grid(column=0, row=0)

        cmd_name_char = (id_group.register(name_char), "%P", "%d")
        id_name = ttk.Entry(
            master=id_group,
            width=self._entry_width,
            textvariable=self._var_player_id_name,
            validate=tk.ALL,
            validatecommand=cmd_name_char,
            style="Page.TEntry",
        )
        id_name.grid(column=0, row=1, padx=self._grid_padx, pady=self._grid_pady)

        label_notes = ttk.Label(
            master=id_group,
            text="Max 12 characters. Allowed characters:\n"
            + "    A-Z, a-z, 0-9\n"
            + "    ! \" # $ % & ' ( ) * + , - / : ; < = > ? @ [ ] ^ _ ` { | }\n"
            + "    Spaces",
            style="Page.TLabel",
        )
        label_notes.grid(column=0, row=2, padx=self._grid_padx, pady=self._grid_pady)

        # id_name.bind("<1>", lambda e: "break")
        id_name.bind("<Control-a>", lambda e: None)
        id_name.bind("<Control-c>", lambda e: None)
        id_name.bind("<Shift-Tab>", focus_prev)
        id_name.bind("<Tab>", focus_next)
        # id_name.bind("<Key>", lambda e: None)

        id_group.grid(column=0, row=1, padx=self._grid_padx, pady=self._grid_pady)

        grid.grid(column=1, row=1)

        if not GUI._name_valid(self._save_player_id_name):
            if (self._var_player_id_option and self._var_player_id_option.get() == PlayerIdOptions.COPY_FROM_SAVE.value):
                self._var_player_id_option.set(PlayerIdOptions.INVALID.value)
            radio_copy.configure(state=tk.DISABLED)
            id_name.configure(cursor="ibeam")
        if (
            self._var_player_id_option
            and self._var_player_id_option.get() == PlayerIdOptions.INVALID.value
        ):
            self._var_player_id_option.set(PlayerIdOptions.CREATE_NEW.value)

        update_name(initial=True)

        return page

    def _page_save_info(self, master: tk.Widget) -> tk.Widget:
        def update_navigation():
            match self._patch_game:
                case Game.PON:
                    self._prev_page = self._page_player_id
                case _:
                    self._prev_page = self._page_save_options
            self._prev_button.configure(state=tk.NORMAL)

            self._next_page = self._page_out_files
            self._next_button.configure(text="Next >")
            self._next_button.configure(state=tk.NORMAL)

        update_navigation()

        page = ttk.Frame(
            master=master,
            style="Page.TFrame",
        )

        page.columnconfigure(0, weight=1)
        page.columnconfigure(1, weight=0)
        page.columnconfigure(2, weight=1)

        page.rowconfigure(0, weight=1)
        page.rowconfigure(1, weight=0)
        page.rowconfigure(2, weight=1)

        grid = ttk.Frame(
            master=page,
            style="Page.TFrame",
        )

        step_label = ttk.Label(
            master=grid,
            text="Proceeding to patch with the following settings.\nIs this correct?",
            justify=tk.CENTER,
            style="Page.TLabel",
        )
        step_label.grid(column=0, row=0, padx=self._grid_padx, pady=self._grid_pady)

        game_info = self._game_info_grid(master=grid)
        game_info.grid(
            column=0, row=1, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.EW
        )

        save_info = self._save_info_grid(master=grid)
        save_info.grid(
            column=0, row=2, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.EW
        )

        grid.grid(column=1, row=1)

        return page

    def _page_out_files(self, master: tk.Widget) -> tk.Widget:
        def update_navigation():
            self._prev_page = self._page_save_info
            self._prev_button.configure(state=tk.NORMAL)

            self._next_button.configure(text="Next >")
            if self._var_out_dir_path and self._var_out_dir_path.get():
                self._next_page = self._page_apply_patch
                self._next_button.configure(state=tk.NORMAL)
            else:
                self._next_page = None
                self._next_button.configure(state=tk.DISABLED)

        def open_dir(path_dir: Path) -> bool:
            print(f"output folder: {path_dir}")
            self._var_out_dir_path.set(str(path_dir))
            update_navigation()
            return True

        update_navigation()

        page = ttk.Frame(
            master=master,
            style="Page.TFrame",
        )

        page.columnconfigure(0, weight=1)
        page.columnconfigure(1, weight=0)
        page.columnconfigure(2, weight=1)

        page.rowconfigure(0, weight=1)
        page.rowconfigure(1, weight=0)
        page.rowconfigure(2, weight=1)

        grid = ttk.Frame(
            master=page,
            style="Page.TFrame",
        )

        step_label = ttk.Label(
            master=grid,
            text='Choose where to save the output files.\n\nThen, click "Next" to apply the patch.',
            justify=tk.CENTER,
            style="Page.TLabel",
        )
        step_label.grid(column=0, row=0, padx=self._grid_padx, pady=self._grid_pady)

        padding = ttk.Frame(
            master=grid,
            height=10,
            style="Page.TFrame",
        )
        padding.grid(column=0, row=1, padx=self._grid_padx, pady=self._grid_pady)

        jar_label = ttk.Label(
            master=grid,
            text="Output folder:",
            style="Page.TLabel",
        )
        jar_label.grid(column=0, row=2, padx=self._grid_padx, pady=0, sticky=tk.NSEW)

        browse_dir = self._browse_dir(
            master=grid, var=self._var_out_dir_path, callback=open_dir
        )
        browse_dir.grid(column=0, row=3, padx=self._grid_padx, pady=self._grid_pady)

        grid.grid(column=1, row=1)

        return page

    def _page_apply_patch(self, master: tk.Widget) -> tk.Widget:
        def update_navigation():
            self._prev_button.configure(text="< Back")
            self._prev_button.configure(state=tk.DISABLED)

            self._next_button.configure(text="Next >")
            self._next_button.configure(state=tk.DISABLED)

            self._can_exit = False

        update_navigation()

        self._var_progress.set(0)

        page = ttk.Frame(
            master=master,
            style="Page.TFrame",
        )

        page.columnconfigure(0, weight=1)
        page.columnconfigure(1, weight=0)
        page.columnconfigure(2, weight=1)

        page.rowconfigure(0, weight=1)
        page.rowconfigure(1, weight=0)
        page.rowconfigure(2, weight=1)

        grid = ttk.Frame(
            master=page,
            style="Page.TFrame",
        )

        step_label = ttk.Label(
            master=grid,
            text="Applying patch...",
            justify=tk.CENTER,
            style="Page.TLabel",
        )
        step_label.grid(column=0, row=0, padx=self._grid_padx, pady=self._grid_pady)

        self._progress_bar = ttk.Progressbar(
            master=grid,
            length=300,
            variable=self._var_progress,
            style="Page.Horizontal.TProgressbar",
        )
        self._progress_bar.grid(
            column=0, row=1, padx=self._grid_padx, pady=self._grid_pady, sticky=tk.EW
        )
        # self._progress_bar.start(10)

        grid.grid(column=1, row=1)

        self._patcher_future = self._executor.submit(self._run_patcher)
        self._wait_patcher()

        return page

    def _page_success(self, master: tk.Widget) -> tk.Widget:
        def exit():
            # Try to open output directory in File Explorer
            if os.name == "nt":
                try:
                    os.startfile(Path(self._var_out_dir_path.get()))
                except:
                    # oh well
                    pass
            sys.exit()

        def update_navigation():
            self._prev_button.configure(text="< Back")
            self._prev_button.configure(state=tk.DISABLED)

            self._next_button.configure(text="Exit")
            self._next_button.configure(state=tk.NORMAL)
            self._next_button.configure(command=exit)

            self._can_exit = True

        update_navigation()

        page = ttk.Frame(
            master=master,
            style="Page.TFrame",
        )

        page.columnconfigure(0, weight=1)
        page.columnconfigure(1, weight=0)
        page.columnconfigure(2, weight=1)

        page.rowconfigure(0, weight=1)
        page.rowconfigure(1, weight=0)
        page.rowconfigure(2, weight=1)

        grid = ttk.Frame(
            master=page,
            style="Page.TFrame",
        )

        step_label = ttk.Label(
            master=grid,
            text='Patch applied successfully!\n\nClick "Exit" to close this window.',
            justify=tk.CENTER,
            style="Page.TLabel",
        )
        step_label.grid(column=0, row=0, padx=self._grid_padx, pady=self._grid_pady)

        grid.grid(column=1, row=1)

        return page

    def _page_failed(self, master: tk.Widget) -> tk.Widget:
        def update_navigation():
            self._prev_button.configure(text="< Back")
            self._prev_button.configure(state=tk.DISABLED)

            self._next_button.configure(text="Exit")
            self._next_button.configure(state=tk.NORMAL)
            self._next_button.configure(command=lambda: sys.exit())

            self._can_exit = True

        def copy_error():
            nonlocal copy_button_id
            if copy_button_id is not None:
                copy_button.after_cancel(copy_button_id)
                copy_button_id = None

            self._window.clipboard_clear()
            self._window.clipboard_append(self._patcher_error)

            copy_button.configure(text="Copied!")
            copy_button_id = copy_button.after(1000, copy_error_done)

        def copy_error_done():
            copy_button.configure(text="Copy error")

        update_navigation()

        print(self._patcher_error)

        page = ttk.Frame(
            master=master,
            style="Page.TFrame",
        )

        page.columnconfigure(0, weight=1)
        page.columnconfigure(1, weight=0)
        page.columnconfigure(2, weight=1)

        page.rowconfigure(0, weight=1)
        page.rowconfigure(1, weight=0)
        page.rowconfigure(2, weight=1)

        grid = ttk.Frame(
            master=page,
            style="Page.TFrame",
        )

        step_label = ttk.Label(
            master=grid,
            text='Failed to apply patch!\n\nClick "Exit" to close this window.',
            justify=tk.CENTER,
            style="Page.TLabel",
        )
        step_label.grid(column=0, row=0, padx=self._grid_padx, pady=self._grid_pady)

        error_text = st.ScrolledText(master=grid, width=50, height=14, wrap="word")
        error_text.configure(cursor="arrow", font=("courier 8"))
        GUI._make_entry_readonly(error_text)
        error_text.grid(column=0, row=1, padx=self._grid_padx, pady=self._grid_pady)

        # Workaround for incorrect scrollbar size
        def insert_text(e):
            error_text.insert(tk.INSERT, self._patcher_error)
            error_text.yview("end")
            error_text.unbind("<Expose>")

        error_text.bind("<Expose>", insert_text)

        copy_button = ttk.Button(
            master=grid, text="Copy error", style="Copy.TButton", command=copy_error
        )
        copy_button.grid(column=0, row=2, padx=self._grid_padx, pady=self._grid_pady)
        copy_button_id: str | None = None

        grid.grid(column=1, row=1)

        return page

    def _run_patcher(self):
        match self._patch_game:
            case Game.PON:
                app_name = "PoN"
            case Game.LON:
                app_name = "LoN"

        def on_progress(progress: int, max: int, status: str):
            if self._progress_bar:
                self._progress_bar.configure(maximum=max)
                self._var_progress.set(progress)

        patcher = Patcher(patch_zip=self._patch_zip)
        results = patcher.patch(
            in_jar=self._in_jar,
            in_sp=self._in_sp,
            on_progress=on_progress,
        )
        jar = results.jar
        jam = results.jam
        sp = results.sp

        match self._var_save_migrate_option.get():
            case SaveMigrateOptions.NEW_GAME.value:
                sp = init_save(sp, self._patch_game)
            case SaveMigrateOptions.MIGRATE_ORIGINAL.value:
                sp = sp
            case SaveMigrateOptions.MIGRATE_EXISTING.value:
                sp = migrate_save(sp, self._in_save, self._patch_game)

        sp = set_player_id(
            sp,
            self._patch_game,
            self._var_player_id_name.get(),
            self._var_player_id_option.get() == PlayerIdOptions.CREATE_NEW.value,
        )
        sp = rebuild_cache(jar, sp, self._patch_game)

        out_dir = Path(self._var_out_dir_path.get())
        (out_dir / "bin").mkdir(exist_ok=True)
        (out_dir / "sp").mkdir(exist_ok=True)
        (out_dir / "bin" / f"{app_name}.jar").write_bytes(jar)
        (out_dir / "bin" / f"{app_name}.jam").write_bytes(jam)
        (out_dir / "sp" / f"{app_name}.sp").write_bytes(sp)

    def _wait_patcher(self, interval=100):
        if self._patcher_future and not self._patcher_future.done():
            self._window.after(interval, self._wait_patcher)
        else:
            try:
                self._patcher_future.result()
                self._open_page(self._page_success)
            except Exception as ex:
                self._patcher_error = "".join(
                    [
                        re.sub(
                            r'^\s*File "([^"]*)"',
                            lambda m: f'File "{os.path.basename(m.group(1))}"',
                            l,
                        )
                        for l in traceback.format_exception(ex)
                    ]
                )
                self._open_page(self._page_failed)

    def show(self):
        # Set baseName as workaround for https://github.com/indygreg/PyOxidizer/issues/307
        self._window: tk.Tk = tk.Tk(baseName="__main__")
        self._window.geometry(f"{self._window_width}x{self._window_height}")
        self._window.title(self._title)
        self._window.resizable(False, False)
        style = ttk.Style(self._window)
        style.configure(
            "File.TEntry",
            padding=(5, 5),
            background="white",
        )
        style.configure(
            "Browse.TButton",
            padding=(5, 5),
            background="white",
        )
        style.configure(
            "Copy.TButton",
            padding=(5, 5),
        )
        style.configure(
            "Page.TFrame",
            background="white",
        )
        style.configure(
            "Page.TLabel",
            background="white",
        )
        style.configure(
            "Page.TLabelframe",
            padding=(5, 5),
            background="white",
        )
        style.configure(
            "Page.TCheckbutton",
            background="white",
        )
        style.configure(
            "Page.TRadiobutton",
            background="white",
        )
        style.configure(
            "Page.TEntry",
            padding=(5, 5),
            background="white",
        )
        style.configure(
            "Page.Horizontal.TProgressbar",
            background="white",
        )
        style.configure(
            "Navi.TButton",
            padding=(10, 10),
            background="#282937",
        )
        style.configure(
            "Window.TFrame",
        )
        style.configure(
            "Head.TFrame",
            background="gray",
            padding=(20, 20),
        )
        style.configure(
            "Navi.TFrame",
            background="gray",
            padding=(20, 20),
        )
        style.configure(
            "Url.TLabel",
            background="white",
            foreground="blue",
        )
        style.configure(
            "Green.TFrame",
            background="green",
        )

        bg_tw = math.ceil(self._window_width / images.BACKGROUND.width)
        bg_th = math.ceil(self._window_height / images.BACKGROUND.height)
        bg_w = bg_tw * images.BACKGROUND.width
        bg_h = bg_th * images.BACKGROUND.height

        page_top_w = self._page_width
        page_top_h = self._page_top_height
        page_bottom_w = self._page_width
        page_bottom_h = self._page_bottom_height

        if not self._img_icon:
            img = images.ICON
            img = img.resize((32, 32), self._resampling)
            self._img_icon = ImageTk.PhotoImage(img)
        if not self._img_bg:
            # Create tiled background
            img = Image.new("RGB", (bg_w, bg_h))
            for j in range(bg_th):
                for i in range(bg_tw):
                    img.paste(
                        images.BACKGROUND,
                        (i * images.BACKGROUND.width, j * images.BACKGROUND.height),
                    )
            draw = ImageDraw.Draw(img, "RGBA")
            # Draw drop shadow for header and navigation
            draw.rectangle(
                (
                    0,
                    0,
                    bg_w,
                    self._header_height + self._shadow_height,
                ),
                fill=(0, 0, 0, 64),
            )
            draw.rectangle(
                (
                    0,
                    self._window_height - self._navi_height - self._shadow_height,
                    bg_w,
                    self._window_height,
                ),
                fill=(0, 0, 0, 64),
            )
            self._img_bg = ImageTk.PhotoImage(img)
        if not self._img_page_top:
            img = images.PAGE_TOP
            img.resize((page_top_w, page_top_h), self._resampling)
            self._img_page_top = ImageTk.PhotoImage(img)
        if not self._img_page_bottom:
            img = Image.new("RGB", (page_top_w, page_top_h), color="#e0e0e0")
            self._img_page_bottom = ImageTk.PhotoImage(img)

        self._window.wm_iconphoto(True, self._img_icon)

        self._bg = tk.Canvas(
            master=self._window,
            width=self._window_width,
            height=self._window_height,
            highlightthickness=0,
        )
        self._bg.create_image(
            (0, 0),
            anchor=tk.NW,
            image=self._img_bg,
        )

        self._var_patch_path: tk.StringVar = tk.StringVar()
        self._var_patch_name: tk.StringVar = tk.StringVar()
        self._var_patch_game: tk.StringVar = tk.StringVar()
        self._var_patch_author: tk.StringVar = tk.StringVar()
        self._var_patch_version: tk.StringVar = tk.StringVar()
        self._var_patch_url: tk.StringVar = tk.StringVar()
        self._var_patch_url_display: tk.StringVar = tk.StringVar()
        self._var_patch_license: tk.StringVar = tk.StringVar()
        self._var_patch_license_accepted: tk.IntVar = tk.IntVar()
        self._var_in_jar_path: tk.StringVar = tk.StringVar()
        self._var_in_sp_path: tk.StringVar = tk.StringVar()
        self._var_save_migrate_option: tk.IntVar = tk.IntVar(
            value=SaveMigrateOptions.INVALID.value
        )
        self._var_in_save_path: tk.StringVar = tk.StringVar()
        self._var_player_id_option: tk.IntVar = tk.IntVar(
            value=PlayerIdOptions.INVALID.value
        )
        self._var_player_id_name: tk.StringVar = tk.StringVar()
        self._var_out_dir_path: tk.StringVar = tk.StringVar()
        self._var_progress: tk.IntVar = tk.IntVar()

        self._window.rowconfigure(0, weight=0)
        self._window.rowconfigure(1, weight=0, minsize=self._page_marginy)
        self._window.rowconfigure(2, weight=0)
        self._window.rowconfigure(3, weight=1)
        self._window.rowconfigure(4, weight=0)
        self._window.rowconfigure(5, weight=0, minsize=self._page_marginy)
        self._window.rowconfigure(6, weight=0)
        self._window.columnconfigure(0, weight=1, minsize=self._page_marginx)
        self._window.columnconfigure(1, weight=0, minsize=self._page_width)
        self._window.columnconfigure(2, weight=1, minsize=self._page_marginx)

        self._head: tk.Widget = self._header(self._window)
        self._navi: tk.Widget = self._navigation(self._window)

        page_top = tk.Canvas(
            master=self._window,
            width=page_top_w,
            height=page_top_h,
            highlightthickness=0,
        )
        page_top.create_image((0, 0), anchor=tk.NW, image=self._img_page_top)
        page_top.grid(column=1, row=2, sticky=tk.NSEW)
        page_bottom = tk.Canvas(
            master=self._window,
            width=page_bottom_w,
            height=page_bottom_h,
            highlightthickness=0,
        )
        page_bottom.create_image((0, 0), anchor=tk.NW, image=self._img_page_bottom)
        page_bottom.grid(column=1, row=4, sticky=tk.NSEW)

        self._bg.place(relx=0, rely=0, anchor=tk.NW)

        self._head.grid(column=0, row=0, columnspan=3, sticky=tk.NSEW)
        self._head.grid_propagate(False)
        self._navi.grid(column=0, row=6, columnspan=3, sticky=tk.NSEW)
        self._navi.grid_propagate(False)

        self._open_page(self._page_select_patch)

        def on_close():
            if self._can_exit or mb.askyesno(
                title=self._title,
                message="Patching in progress.\nAre you sure you want to abort?",
            ):
                sys.exit()

        self._window.protocol("WM_DELETE_WINDOW", on_close)

        self._window.mainloop()
