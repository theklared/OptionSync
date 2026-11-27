import hashlib
from dataclasses import dataclass
from pathlib import Path

import tomllib


@dataclass
class IndexMeta:
	file_name: str
	file_path: str
	sha512: str | None = None
	sha1: str | None = None


def get_file_sha512(path: Path) -> str:
	"""Hashes a given file into SHA512.

	Args:
		path (Path): File to hash.

	Returns:
		str: File hash.
	"""

	hash = hashlib.sha512()
	with open(path, "rb") as file:
		for chunk in iter(lambda: file.read(8912), b""):
			hash.update(chunk)
	return hash.hexdigest()


def write_index(path: Path, file_name: str, file_path: Path, hash: str) -> None:
	"""Writes a TOML file in the same format as PrismLauncher, hardcoding the hash to SHA512

	Args:
		path (Path): Path to write to.
		file_name (str): Filename.
		file_path (Path): Filepath.
		hash (str): Hash value in SHA512
	"""

	lines = [
		f"filename = '{file_name}'",
		f"filepath = '{file_path}'",
		"[download]",
		f"hash = '{hash}'",
		"hash-format = 'sha512'",
	]

	path.write_text("\n".join(lines) + "\n")


def parse_index(path: Path) -> tuple[str, IndexMeta]:
	"""Parses a `.toml` file into an `IndexMeta` object.

	Args:
		path (Path): File to parse.

	Returns:
		Tuple[str, IndexMeta]: The hash value and IndexMeta separated for lookups.
	"""

	data = tomllib.loads(path.read_text())

	dl = data.get("download", {})
	hash_val = dl.get("hash")
	hash_fmt = dl.get("hash-format")

	return hash_val, IndexMeta(
		file_name=data["filename"],
		file_path=data["filepath"],
		sha512=hash_val if hash_fmt == "sha512" else None,
		sha1=hash_val if hash_fmt == "sha1" else None,
	)


# Collect metadata from whichever index exists (OptionSync vs PrismLauncher)
INDEX_DIRS = (".os_index", ".index")  # priority order


def resolve_index(dir_to_scan: Path, file_pattern: str | None = None) -> dict[str, IndexMeta]:
	"""Scans the given directory and returns indexed metadata from any of the indexes in `INDEX_DIRS`.

	Args:
		dir_to_scan (Path): Path to desired directory.
		file_pattern (str | None, optional): Optional file pattern to search for outside of the index. Defaults to None.

	Returns:
		dict[str, IndexMeta]: A dictionary mapping a hash to its `IndexMeta`.
	"""

	index: dict[str, IndexMeta] = {}

	# Try to find an index. We mimic PrismLauncher's index format for this reason.
	for name in INDEX_DIRS:
		index_path = dir_to_scan / name
		if index_path.exists():
			for file in index_path.glob("*.toml"):
				hash_val, meta = parse_index(file)
				index[hash_val] = meta
			break

	# Scan for any files not in the index
	if file_pattern is not None:
		for file in dir_to_scan.glob(file_pattern):
			if file.name not in index:
				sha512 = get_file_sha512(file)
				index[sha512] = IndexMeta(file_name=file.name, file_path=str(file), sha512=sha512)
	return index
