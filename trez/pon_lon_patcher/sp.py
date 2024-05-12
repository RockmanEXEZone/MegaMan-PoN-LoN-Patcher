import struct
import time
from io import BytesIO
from zipfile import ZipFile

from .enums import *


_SP_HDR_SIZE = 0x40


def init_save(sp: bytes, game: Game) -> bytes:
    pon: bool = game == Game.PON
    lon: bool = game == Game.LON
    assert pon or lon

    save_offset = 300 if pon else 400
    save_length = 3096
    user_id_idx = 20 if pon else None
    dat_quest_no_idx = 38 if pon else 64
    dat_register_error_idx = 50 if pon else 50
    dat_rank_dl_year = 51 if pon else None
    dat_rank_dl_month = 52 if pon else None
    dat_audio_volume_idx = 53 if pon else 53
    dat_rank_score = 54 if pon else None
    dat_rank_year = 55 if pon else None
    dat_rank_month = 56 if pon else None
    dat_rank_rank = 57 if pon else None
    dat_star_clear = 58 if pon else 58
    dat_star_standard = 59 if pon else 58
    dat_star_mega = 60 if pon else 60
    dat_star_giga = 61 if pon else 61
    dat_star_pa = 62 if pon else 62
    dat_star_quest = 63 if pon else 63
    dat_bg_off = None if pon else 98
    dat_buster_max = 70 if pon else 99
    dat_player_id = 71 if pon else None
    dat_name1_idx = 72 if pon else None
    dat_name2_idx = 73 if pon else None
    dat_name3_idx = 74 if pon else None

    default_audio_volume = 1 if pon else 2

    sp_io = BytesIO(sp)
    sp_io.seek(_SP_HDR_SIZE + save_offset)
    for _ in range(save_length):
        sp_io.write(b"\x00")

    # Erase cached variables
    for dat_idx in [
        dat_quest_no_idx,
        dat_register_error_idx,
        dat_rank_dl_year,
        dat_rank_dl_month,
        dat_rank_score,
        dat_rank_year,
        dat_rank_month,
        dat_rank_rank,
        dat_star_clear,
        dat_star_standard,
        dat_star_mega,
        dat_star_giga,
        dat_star_pa,
        dat_star_quest,
        dat_bg_off,
        dat_buster_max,
        dat_player_id,
        dat_name1_idx,
        dat_name2_idx,
        dat_name3_idx,
    ]:
        if dat_idx is not None:
            sp_io.seek(_SP_HDR_SIZE + dat_idx * 0x4)
            sp_io.write(bytes(4))

    # Set default audio volume
    sp_io.seek(_SP_HDR_SIZE + dat_audio_volume_idx * 0x4)
    sp_io.write(struct.pack(">i", default_audio_volume))

    # Set user ID
    if user_id_idx is not None:
        # Unix timestamp / 10000
        user_id = time.time_ns() // 1000000 // 10000
        sp_io.seek(_SP_HDR_SIZE + save_offset + user_id_idx * 4)
        sp_io.write(struct.pack(">I", user_id))

    return sp_io.getvalue()


def get_player_id(sp: bytes, game: Game) -> str | None:
    pon: bool = game == Game.PON
    lon: bool = game == Game.LON
    assert pon or lon
    if not pon:
        return None

    dat_name1_idx = 72 if pon else None

    name_bytes = sp[
        _SP_HDR_SIZE + dat_name1_idx * 4 : _SP_HDR_SIZE + dat_name1_idx * 4 + 12
    ]
    try:
        return name_bytes.decode("ascii").rstrip("\0")
    except:
        return None


def set_player_id(sp: bytes, game: Game, name: str, new: bool) -> bytes:
    pon: bool = game == Game.PON
    lon: bool = game == Game.LON
    assert pon or lon
    if not pon:
        return sp

    name_bytes = b"\0" * 12
    try:
        name_bytes = struct.pack("12s", name.encode("ascii"))
    except:
        pass

    dat_player_id = 71 if pon else None
    dat_name1_idx = 72 if pon else None

    sp_io = BytesIO(sp)

    if new:
        sp_io.seek(_SP_HDR_SIZE + dat_player_id * 4)
        sp_io.write(struct.pack(">I", 0))

    sp_io.seek(_SP_HDR_SIZE + dat_name1_idx * 4)
    sp_io.write(name_bytes)

    return sp_io.getvalue()


def migrate_save(sp: bytes, save: bytes, game: Game) -> bytes:
    pon: bool = game == Game.PON
    lon: bool = game == Game.LON
    assert pon or lon

    save_offset = 300 if pon else 400
    save_length = 3096
    dat_quest_no_idx = 38 if pon else 64
    dat_register_error_idx = 50 if pon else 50
    dat_audio_volume_idx = 53 if pon else 53
    dat_rank_score = 54 if pon else None
    dat_rank_rank = 57 if pon else None
    dat_star_clear = 58 if pon else 58
    dat_star_standard = 59 if pon else 58
    dat_star_mega = 60 if pon else 60
    dat_star_giga = 61 if pon else 61
    dat_star_pa = 62 if pon else 62
    dat_star_quest = 63 if pon else 63
    dat_bg_off = None if pon else 98
    dat_buster_max = 70 if pon else 99
    dat_player_id = 71 if pon else None
    dat_name1_idx = 72 if pon else None
    dat_name2_idx = 73 if pon else None
    dat_name3_idx = 74 if pon else None
    save_scenario_num_idx = 355 if pon else 444
    save_qflag_idx = 423 if pon else 515

    sp_io = BytesIO(sp)
    save_io = BytesIO(save)

    # Migrate base save
    save_io.seek(_SP_HDR_SIZE + save_offset)
    sp_io.seek(_SP_HDR_SIZE + save_offset)
    sp_io.write(save_io.read(save_length))

    # Migrate cached variables
    for dat_idx in [
        dat_quest_no_idx,
        dat_register_error_idx,
        dat_audio_volume_idx,
        dat_rank_score,
        dat_rank_rank,
        dat_star_clear,
        dat_star_standard,
        dat_star_mega,
        dat_star_giga,
        dat_star_pa,
        dat_star_quest,
        dat_bg_off,
        dat_buster_max,
        dat_player_id,
        dat_name1_idx,
        dat_name2_idx,
        dat_name3_idx,
    ]:
        if dat_idx is not None:
            save_io.seek(_SP_HDR_SIZE + dat_idx * 4)
            sp_io.seek(_SP_HDR_SIZE + dat_idx * 4)
            sp_io.write(save_io.read(4))

    sp_io.seek(_SP_HDR_SIZE + save_offset + save_scenario_num_idx * 4)
    (scenario_num,) = struct.unpack(">I", sp_io.read(4))

    # Save updates
    if pon:
        # Fix not being able to jack in to Surveillance System in Chapter 6
        if scenario_num == 6:
            sp_io.seek(_SP_HDR_SIZE + save_offset + 1262)
            sp_io.write(struct.pack(">B", 2))
    if lon:
        # If quest 44 cleared, give 3 Folders
        sp_io.seek(_SP_HDR_SIZE + save_offset + save_qflag_idx * 4)
        quest_flags = list(struct.unpack(">BBBBBBBB", sp_io.read(8)))
        if (quest_flags[(44 - 1) // 8] >> (7 - (44 - 1) % 8)) & 1:
            sp_io.seek(_SP_HDR_SIZE + save_offset + 36)
            sp_io.write(struct.pack(">I", 3))

    return sp_io.getvalue()


def rebuild_cache(jar: bytes, sp: bytes, game: Game) -> bytes:
    pon: bool = game == Game.PON
    lon: bool = game == Game.LON
    assert pon or lon

    quests = PON_QUESTS if pon else LON_QUESTS
    dat_file_count = 37 if pon else 42
    save_offset = 300 if pon else 400
    sp_file_offset = 0xD44 if pon else 0xDA8
    sys_dat_offset = 0x64000 if pon else 0x64000
    m_offset = 0 if pon else 0
    quest_e_offset = 4424 if pon else 5120
    quest_s_offset = 5448 if pon else 6144
    scenario_e_offset = 8520 if pon else 10240
    scenario_s_offset = 13640 if pon else 15360
    quest_all_offset = 34120 if pon else 39360
    quest_all_count = 10 if pon else 7
    quest_m_offset = None if pon else 41460
    dat_net_data_idx = 0 if pon else 0
    dat_quest_no_idx = 38 if pon else 64
    dat_write_state_idx = 39 if pon else 65
    dat_quest_e_size_idx = 40 if pon else 66
    dat_quest_s_size_idx = 41 if pon else 67
    dat_scenario_e_size_idx = 42 if pon else 68
    dat_scenario_s_0_size_idx = 43 if pon else 69
    dat_cache_addr_idx = 48 if pon else 48
    dat_cache_ok_idx = 49 if pon else 49
    dat_rank_year_idx = 55 if pon else None
    dat_rank_month_idx = 56 if pon else None
    dat_scenario_m_0_size_idx = None if pon else 75
    dat_scenario_m_count = None if pon else 5
    dat_scenario_s_count = 5 if pon else 6
    save_scenario_num_idx = 355 if pon else 444
    save_quest_num_idx = 360 if pon else 449
    save_stars_num_idx = 394 if pon else 483
    save_qflag_idx = 423 if pon else 515

    sp_io = BytesIO(sp)

    with ZipFile(BytesIO(jar)) as jar_zip:
        # Read network data sizes
        dat_files = []
        sp_io.seek(_SP_HDR_SIZE + sp_file_offset)
        for _ in range(dat_file_count):
            dat_files.append(struct.unpack(">I", sp_io.read(4))[0])

        # Compute file addresses
        file_addrs = []
        file_addrs.append(sp_file_offset + dat_file_count * 4)
        for i in range(1, dat_file_count):
            file_addrs.append(file_addrs[-1] + dat_files[i - 1])

        # Set cache start address
        cache_addr = file_addrs[-1] + dat_files[-1]

        # Erase cache variables
        sp_io.seek(_SP_HDR_SIZE + dat_net_data_idx * 0x4)
        sp_io.write(bytes(4 * dat_file_count))
        sp_io.seek(_SP_HDR_SIZE + dat_write_state_idx * 0x4)
        sp_io.write(bytes(4))
        sp_io.seek(_SP_HDR_SIZE + dat_quest_e_size_idx * 0x4)
        sp_io.write(bytes(4))
        sp_io.seek(_SP_HDR_SIZE + dat_quest_s_size_idx * 0x4)
        sp_io.write(bytes(4))
        sp_io.seek(_SP_HDR_SIZE + dat_scenario_e_size_idx * 0x4)
        sp_io.write(bytes(4))
        sp_io.seek(_SP_HDR_SIZE + dat_scenario_s_0_size_idx * 0x4)
        sp_io.write(bytes(4 * dat_scenario_s_count))
        sp_io.seek(_SP_HDR_SIZE + dat_cache_addr_idx * 0x4)
        sp_io.write(bytes(4))
        if pon:
            sp_io.seek(_SP_HDR_SIZE + dat_rank_year_idx * 0x4)
            sp_io.write(bytes(4))
            sp_io.seek(_SP_HDR_SIZE + dat_rank_month_idx * 0x4)
            sp_io.write(bytes(4))
        if lon:
            sp_io.seek(_SP_HDR_SIZE + dat_scenario_m_0_size_idx * 0x4)
            sp_io.write(bytes(4 * dat_scenario_m_count))
        quest_e_size = 0
        quest_s_size = 0
        scenario_e_size = 0
        scenario_s_sizes = [0] * dat_scenario_s_count
        scenario_m_sizes = [0] * dat_scenario_m_count if lon else []

        # Erase cache
        sp_io.seek(_SP_HDR_SIZE + cache_addr)
        while sp_io.tell() < _SP_HDR_SIZE + sys_dat_offset:
            sp_io.write(b"\0")

        # Load current scenario and quest from save
        sp_io.seek(_SP_HDR_SIZE + save_offset + save_scenario_num_idx * 4)
        (scenario_num,) = struct.unpack(">I", sp_io.read(4))
        sp_io.seek(_SP_HDR_SIZE + save_offset + save_quest_num_idx * 4)
        (quest_num_active,) = struct.unpack(">I", sp_io.read(4))
        sp_io.seek(_SP_HDR_SIZE + save_offset + save_stars_num_idx * 4)
        (stars,) = struct.unpack(">I", sp_io.read(4))
        sp_io.seek(_SP_HDR_SIZE + dat_quest_no_idx * 4)
        (quest_num_cached,) = struct.unpack(">I", sp_io.read(4))
        sp_io.seek(_SP_HDR_SIZE + save_offset + save_qflag_idx * 4)
        quest_flags = list(struct.unpack(">BBBBBBBB", sp_io.read(8)))
        if scenario_num == 0:
            scenario_num = 1
        print(
            f"Caching scenario {scenario_num}, quest {quest_num_cached} cached, quest {quest_num_active} active"
        )

        # Check for postgame quests
        quest_scenario_num = scenario_num
        if (stars & 0xF) != 0:
            quest_scenario_num += 1

        # Safety check, should never happen...
        if quest_num_cached == 0 and quest_num_active != 0:
            quest_num_cached = quest_num_active

        # Cache m.dat
        m_addr = cache_addr + m_offset
        # Restore scenario m.dat
        if pon:
            # Use scenario 1 as base
            m = jar_zip.read(f"data/scenario/{1}/m.dat")
            sp_io.seek(_SP_HDR_SIZE + m_addr)
            sp_io.write(m)
            # Overlap current scenario
            if scenario_num != 1:
                m = jar_zip.read(f"data/scenario/{scenario_num}/m.dat")
                sp_io.seek(_SP_HDR_SIZE + m_addr)
                sp_io.write(m[:836])
                for i in range(69):
                    sp_io.seek(_SP_HDR_SIZE + m_addr + 836 + i * 48 + 32)
                    sp_io.write(m[836 + i * 12 : 836 + (i + 1) * 12])
            for i in range(20):
                # This data is written when you finish or abort a quest
                # If you haven't finished or aborted a quest yet, it may be all 0 instead
                sp_io.seek(_SP_HDR_SIZE + m_addr + i * 36 + 12)
                sp_io.write(struct.pack(">BBBB", 0, 0, 0, 0))
                sp_io.seek(_SP_HDR_SIZE + m_addr + i * 36 + 28)
                sp_io.write(struct.pack(">BBBB", 31, 31, 31, 31))
        if lon:
            # While not strictly necessary, this mimics how consecutive scenarios are cached
            for i in range(1, scenario_num + 1):
                m = jar_zip.read(f"data/scenario/{i}/m.dat")
                sp_io.seek(_SP_HDR_SIZE + m_addr)
                sp_io.write(m)
                for j in range(dat_scenario_m_count):
                    (scenario_m_sizes[j],) = struct.unpack_from(">I", m, j * 4)
        if pon and quest_num_active != 0:
            # Restore quest m.dat
            m = jar_zip.read(f"data/quest/{quest_num_active}/m.dat")
            for i in range(8):
                x = m[i * 8 + 3]
                if x < 100:
                    sp_io.seek(_SP_HDR_SIZE + m_addr + 836 + x * 48 + 44)
                    sp_io.write(m[i * 8 + 4 : i * 8 + 4 + 4])
            for i in range(4):
                x = m[64 + i * 12 + 3]
                if x < 100:
                    sp_io.seek(_SP_HDR_SIZE + m_addr + x * 36 + 12)
                    sp_io.write(m[64 + i * 12 + 4 : 64 + i * 12 + 8])
                    sp_io.seek(_SP_HDR_SIZE + m_addr + x * 36 + 28)
                    sp_io.write(m[64 + i * 12 + 8 : 64 + i * 12 + 12])
        if lon and quest_num_cached != 0:
            m = jar_zip.read(f"data/quest/{quest_num_cached}/m.dat")
            quest_m_addr = cache_addr + quest_m_offset
            sp_io.seek(_SP_HDR_SIZE + quest_m_addr)
            sp_io.write(m)

        if quest_num_cached != 0:
            # Restore quest e.jar
            quest_e_addr = cache_addr + quest_e_offset
            e = jar_zip.read(f"data/quest/{quest_num_cached}/e.jar")
            sp_io.seek(_SP_HDR_SIZE + quest_e_addr)
            sp_io.write(e)
            quest_e_size = len(e)

            # Restore quest s.jar
            quest_s_addr = cache_addr + quest_s_offset
            s = jar_zip.read(f"data/quest/{quest_num_cached}/s.jar")
            sp_io.seek(_SP_HDR_SIZE + quest_s_addr)
            sp_io.write(s)
            quest_s_size = len(s)

        # While not strictly necessary, this mimics how consecutive scenarios are cached
        for i in range(1, scenario_num + 1):
            scenario_e_addr = cache_addr + scenario_e_offset
            e = jar_zip.read(f"data/scenario/{i}/e.jar")
            sp_io.seek(_SP_HDR_SIZE + scenario_e_addr)
            sp_io.write(e)
        scenario_e_size = len(e)

        # Restore scenario s.dat
        # While not strictly necessary, this mimics how consecutive scenarios are cached
        for i in range(1, scenario_num + 1):
            scenario_s_addr = cache_addr + scenario_s_offset
            s = jar_zip.read(f"data/scenario/{i}/s.dat")
            sp_io.seek(_SP_HDR_SIZE + scenario_s_addr)
            sp_io.write(s[dat_scenario_s_count * 4 :])
        for i in range(dat_scenario_s_count):
            (scenario_s_sizes[i],) = struct.unpack(">I", s[i * 4 : (i + 1) * 4])

        # Generate quests list
        available_quests = []
        print(f"quest flags: {quest_flags}")
        for quest in quests:
            if quest_scenario_num < quest.scenario_num:
                print(
                    f"quest {quest.quest_num}: skip min chapter {quest.scenario_num}, current chapter {quest_scenario_num}"
                )
            elif (
                (
                    quest_flags[(quest.quest_num - 1) // 8]
                    >> (7 - (quest.quest_num - 1) % 8)
                )
                & 1
            ) != 0:
                print(f"quest {quest.quest_num}: skip already cleared")
            elif (
                quest.prereq != 0
                and (
                    (
                        quest_flags[(quest.prereq - 1) // 8]
                        >> (7 - (quest.prereq - 1) % 8)
                    )
                    & 1
                )
                == 0
            ):
                print(
                    f"quest {quest.quest_num}: skip prereq quest {quest.prereq} not cleared"
                )
            else:
                print(f"quest {quest.quest_num}: ok")
                available_quests.append(quest.quest_num)
        available_quests = available_quests[:quest_all_count]
        quest_text = jar_zip.read(f"data/quest/quest.dat")
        quest_all_addr = cache_addr + quest_all_offset
        sp_io.seek(_SP_HDR_SIZE + quest_all_addr)
        for quest in available_quests:
            sp_io.write(quest_text[(quest - 1) * 360 + 60 : (quest - 1) * 360 + 360])

        # Write cache variables
        sp_io.seek(_SP_HDR_SIZE + dat_net_data_idx * 0x4)
        for dat_file in dat_files:
            sp_io.write(struct.pack(">I", dat_file))
        sp_io.seek(_SP_HDR_SIZE + dat_quest_e_size_idx * 0x4)
        sp_io.write(struct.pack(">I", quest_e_size))
        sp_io.seek(_SP_HDR_SIZE + dat_quest_s_size_idx * 0x4)
        sp_io.write(struct.pack(">I", quest_s_size))
        sp_io.seek(_SP_HDR_SIZE + dat_scenario_e_size_idx * 0x4)
        sp_io.write(struct.pack(">I", scenario_e_size))
        sp_io.seek(_SP_HDR_SIZE + dat_scenario_s_0_size_idx * 0x4)
        for i in range(dat_scenario_s_count):
            sp_io.write(struct.pack(">I", scenario_s_sizes[i]))
        if lon:
            sp_io.seek(_SP_HDR_SIZE + dat_scenario_m_0_size_idx * 0x4)
            for i in range(dat_scenario_m_count):
                sp_io.write(struct.pack(">I", scenario_m_sizes[i]))
        sp_io.seek(_SP_HDR_SIZE + dat_cache_addr_idx * 0x4)
        sp_io.write(struct.pack(">I", cache_addr))
        sp_io.seek(_SP_HDR_SIZE + dat_cache_ok_idx * 0x4)
        sp_io.write(struct.pack(">I", 1))

        return sp_io.getvalue()
