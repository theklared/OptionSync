import logging
import os
import tempfile
import tomllib
from argparse import Namespace
from pathlib import Path

import tomli_w

from flags import FLAGS
from utils import USER_DATA_PATH

logger = logging.getLogger(__name__)

# (toml_section, toml_key, target_key, coercion)
_PRESET_SCHEMA: tuple[tuple[str, str, str, type | None], ...] = (
	("backups", "max", 					"max_backups", 			None),
	("backups", "dir", 					"backup_dir", 			Path),
	("backups", "force", 				"force_backup", 		Path),
	("backups", "keep_unknown_files", 	"keep_unknown_files",	None),
	("github", 	"allow_fetch_registry", "allow_fetch_registry", None),
	("github", 	"username", 			"github_username", 		None),
	("github", 	"repository", 			"github_repository", 	None),
	("github", 	"file_path", 			"github_file_path", 	None),
)  # fmt: skip

def load_preset(preset_dir: Path, preset_name: str) -> dict[str, str | int | Path]:
	"""Tries to load the given preset into a dictionary mimicking the argparse format.

	Args:
		preset_dir (Path): Path to preset directory.
		preset_name (str): Name of preset.

	Returns:
		dict[str, str | int | Path] | None: Formatted dictionary containing the arguments, or None if the preset isn't found.
	"""

	file_path = preset_dir / f"{preset_name}.toml"
	if not file_path.exists():
		logger.error(f"Preset not found: {file_path.resolve()}")
		return

	with open(file_path, "rb") as file:
		data = tomllib.load(file)

	# Mimic the argparse format with the preset data
	formatted_data: dict[str, str | int | Path] = {}
	for section, toml_key, target_key, coerce in _PRESET_SCHEMA:
		value = data.get(section, {}).get(toml_key)
		if value is not None:
			formatted_data[target_key] = coerce(value) if coerce else value

	return formatted_data


def generate_preset(preset_dir: Path, args: Namespace):
	"""Generates a preset file from the given arguments.

	Args:
		preset_dir (Path): Path to preset directory.
		args (Namespace): Argument namespace from argparse.
	"""

	preset_name: str = args.name.lower()
	file_path = preset_dir / f"{preset_name}.toml"
	if file_path.exists() and not args.force:
		logger.error(f"Preset '{preset_name}' already exists. Use '--force' to overwrite.")
		return

	# Create a separate backup directory for this preset unless explicitly set
	preset_backup_dir = USER_DATA_PATH / preset_name

	data = {
		"backups": {
			"max": args.max_backups,
			"dir": str(args.backup_dir) if args.backup_dir else str(preset_backup_dir),
			"force": str(args.force_backup) if args.force_backup else "",
			"keep_unknown_files": args.keep_unknown_files,
		},
		"github": {
			"username": args.github_username,
			"repository": args.github_repository,
			"file_path": args.github_file_path,
			"allow_fetch_registry": args.allow_fetch_registry,
		},
		"flags": {},
	}

	for name in FLAGS:
		enabled = getattr(args, name, False)
		path = getattr(args, f"{name}_path", "")
		data["flags"][name] = {"enabled": enabled, "path": str(path) if path else ""}

	file_path.touch(exist_ok=True)
	with open(file_path, "wb") as file:
		tomli_w.dump(data, file)

	# Write to a temp file in the same directory, then atomically replace
	fd, tmp_path = tempfile.mkstemp(dir=preset_dir, suffix=".toml.tmp")
	try:
		with os.fdopen(fd, "wb") as file:
			tomli_w.dump(data, file)
		os.replace(tmp_path, file_path)  # atomic on POSIX and Windows
	except Exception:
		os.unlink(tmp_path)  # clean up the partial temp file
		raise

	logger.info(f"Created new preset: {file_path.resolve()}")


def delete(preset_dir: Path, name: str, skip_confirmation: bool):
	"""Deletes the given preset from the preset directory.

	Args:
		preset_dir (Path): Path to preset directory.
		name (str): Name of preset.
		skip_confirmation (bool): Whether to skip delete confirmation.
	"""

	file_path = preset_dir / f"{name}.toml"
	if not file_path.exists():
		logger.error(f"Preset not found: {file_path.resolve()}")
		return

	if not skip_confirmation:
		inp = input(f"Delete preset {name}? [y/N]: ").lower().strip()
		if inp != "y":
			logger.info("Deletion cancelled.")
			return

	file_path.unlink()
	logger.info(f"Deleted {name}.")


def list(preset_dir: Path):
	"""Lists all files ending in `.toml` inside of the preset directory.

	Args:
		preset_dir (Path): Path to preset directory.
	"""

	logger.info("Available Presets:")
	for preset in preset_dir.glob("*.toml"):
		logger.info(f"	{preset.stem}")


def flags():
	"""Lists every inclusion flag and some technical information about them."""
	logger.info("Available Inclusions:")
	for name, flag in FLAGS.items():
		deps = ", ".join(sorted(flag.dependencies)) if flag.dependencies else ""
		logger.info(f"{name:<15} path={flag.path!s:<30} dependencies={deps}")
