import os
import re
import sys
import traceback

from .gui import GUI


def main() -> int:
    GUI(
        title="MMBN PoN & LoN patcher",
        version="1.1.0",
    ).show()
    return 0


sys.exit(main())
