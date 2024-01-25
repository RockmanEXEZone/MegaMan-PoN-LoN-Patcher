from pathlib import Path


class Patcher:
	def __init__(self, path_in: str, path_out: str):
		self._path_in: Path = Path(path_in)
		self._path_out: Path = Path(path_out)

	def patch(self):
		if not self._path_in.is_absolute() or not self._path_in.exists():
			raise Exception("Input folder does not exist!")
		pass
