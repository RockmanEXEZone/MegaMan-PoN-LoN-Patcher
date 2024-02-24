import bsdiff4
import crc
import struct
import sys
import toml
import zipfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Any, Callable
from zipfile import ZipFile, ZipInfo

from .enums import Game


@dataclass
class PatchResults:
    jar: bytes
    jam: bytes
    sp: bytes


class Patcher:
    _SP_HDR_SIZE = 0x40
    _CRC32 = crc.Calculator(crc.Crc32.CRC32, optimized=True)

    def __init__(self, patch_zip: ZipFile):
        self._patch_zip: ZipFile = patch_zip
        self._manifest: dict = toml.loads(
            self._patch_zip.read("manifest.toml").decode()
        )
        game_name = self._manifest["game"]
        match game_name:
            case Game.PON.value:
                self._sp_file_count: int = 37
                self._sp_file_offset: int = 0xD44
            case Game.LON.value:
                self._sp_file_count: int = 42
                self._sp_file_offset: int = 0xDA8
            case _:
                raise Exception(f"Game {game_name} not supported")

    def patch(
        self,
        in_jar: ZipFile,
        in_sp: bytes,
        on_progress: Callable[[int, int, str], None] | None = None,
    ) -> tuple[bytes, bytes, bytes]:
        out_jar_io = BytesIO()
        patch_count = len(self._manifest["patch"])

        if on_progress:
            on_progress(0, patch_count, "Applying patch...")

        # Get jam file
        jam_names = [
            f for f in self._patch_zip.namelist() if f.lower().endswith(".jam")
        ]
        assert len(jam_names) == 1
        jam_file = self._patch_zip.read(jam_names[0])
        jam_file = jam_file.decode("cp932")
        jam_lines = jam_file.splitlines()
        jam = {}
        for line in jam_lines:
            k, v = line.split("=", maxsplit=1)
            k = k.strip()
            v = v.strip()
            jam[k] = v

        sp_files = self._unpack_sp(in_sp)
        dirs: set[str] = set()

        with ZipFile(
            out_jar_io,
            "w",
            compression=zipfile.ZIP_DEFLATED,
            allowZip64=False,
            compresslevel=9,
        ) as out_jar:
            patch: dict[str, Any]
            progress = 0
            for patch in self._manifest["patch"]:
                if on_progress:
                    progress += 1
                    on_progress(progress, patch_count, f"Patching {patch['file']}...")
                print(patch)

                # Get action (or "none")
                action = str(patch.get("action", None)).lower()

                # Read input file
                file_in = None
                if action != "add":
                    file_full: str = patch["file"]
                    file_protocol, file_name = file_full.split("://", maxsplit=1)
                    file_path = Path(file_name)
                    match file_protocol.lower():
                        case "jar":
                            file_in = in_jar.read(file_name)
                        case "sp":
                            file_in = sp_files[int(file_path.stem)]
                    if file_path.suffix.lower() == ".jar":
                        file_in = Patcher._unpack_file(file_in)

                # Check CRC
                if "crc_in" in patch:
                    if Patcher._CRC32.verify(file_in, int(patch["crc_in"])):
                        print("crc_in ok")
                    else:
                        print("crc_in fail")
                        raise Exception(f"crc_in fail for {file_full}")

                # Perform action
                file_out = None
                match action:
                    case "remove" | "none":
                        file_out = None
                    case "add" | "replace":
                        file_out = self._patch_zip.read(patch["patch"])
                    case "copy":
                        file_out = file_in
                    case "bsdiff":
                        file_out = bsdiff4.patch(
                            file_in, self._patch_zip.read(patch["patch"])
                        )
                    case _:
                        raise Exception(f"Unknown patch action {action}")

                # Check output CRC
                if "crc_out" in patch:
                    if Patcher._CRC32.verify(file_out, int(patch["crc_out"])):
                        print("crc_out ok")
                    else:
                        print("crc_out fail")
                        raise Exception(f"crc_out fail for {file_full}")

                # Write output file
                if file_path.suffix.lower() == ".jar":
                    file_out = Patcher._pack_file(file_out)
                match file_protocol.lower():
                    case "jar":
                        # Create directory entries
                        parts = file_name.replace("\\", "/").split("/")
                        for i in range(1, len(parts)):
                            dir = "/".join(parts[:i])
                            if dir not in dirs:
                                if sys.version_info >= (3, 11):
                                    out_jar.mkdir(dir)
                                else:
                                    out_jar.writestr(dir + "/", b"")
                                dirs.add(dir)
                        out_jar.writestr(file_name, file_out)
                    case "sp":
                        sp_files[int(file_path.stem)] = file_out

        out_sp = self._pack_sp(in_sp, sp_files)
        out_jar = out_jar_io.getvalue()
        jam["AppSize"] = len(out_jar)
        out_jam = "".join([f"{k} = {v}\n" for k, v in jam.items()])

        return PatchResults(
            jar=out_jar,
            jam=out_jam.encode("cp932"),
            sp=out_sp,
        )

    def _pack_sp(self, sp: bytes, files: list[bytes]) -> bytes:
        io = BytesIO(sp)
        io.seek(Patcher._SP_HDR_SIZE + self._sp_file_offset)
        for file in files:
            assert io.write(struct.pack(">I", len(file))) == 4
        for file in files:
            assert io.write(file) == len(file)
        return io.getvalue()

    def _unpack_sp(self, sp: bytes) -> list[bytes]:
        return Patcher._unpack_multi_file(
            sp[Patcher._SP_HDR_SIZE + self._sp_file_offset :], self._sp_file_count
        )

    @staticmethod
    def _pack_file(file: bytes) -> bytes:
        io = BytesIO()
        with ZipFile(
            io,
            "w",
            compression=zipfile.ZIP_DEFLATED,
            allowZip64=False,
            compresslevel=9,
        ) as zip:
            zip.writestr("data.dat", file)
        return io.getvalue()

    @staticmethod
    def _unpack_file(file: bytes) -> bytes:
        if file[:4] == b"PK\x03\x04":
            return ZipFile(BytesIO(file)).read("data.dat")
        else:
            raise Exception("cannot unpack file")

    @staticmethod
    def _unpack_multi_file(file: bytes, count: int) -> list[bytes]:
        file_io = BytesIO(file)
        sizes = list(struct.iter_unpack(">I", file_io.read(count * 4)))
        sizes = [s[0] for s in sizes]
        return [file_io.read(size) for size in sizes]
