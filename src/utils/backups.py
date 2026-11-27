import logging
import tarfile
from datetime import datetime
from pathlib import Path

from .helpers import USER_DATA_PATH

logger = logging.getLogger(__name__)
# Paths outside the instance directory are archived under the "_abs/" prefix,
# preserving their full absolute path (minus the leading "/").
# This allows syncing files from arbitrary locations while keeping them
# distinguishable from instance-relative paths on extraction.
ABS_PREFIX = "_abs"


def resolve_backup(backup_dir: Path, override: Path | None, allow_load_any_backup_dir: bool) -> Path | None:
	"""Resolves which backup to load from via an override path, or most recent archive.

	Args:
		backup_dir (Path): Path to backup directory.
		override (str | None): Optional backup override.
		allow_load_any_backup_dir (bool): Whether to load backups from any directory if the default is empty.

	Returns:
		Path | None: Path of backup to use, or None if none are found.
	"""

	if override is not None and override.exists():
		return override

	search_dirs = [backup_dir]
	if allow_load_any_backup_dir:
		if USER_DATA_PATH != backup_dir:
			search_dirs.append(USER_DATA_PATH)

	backups: list[Path] = []
	for directory in search_dirs:
		backups.extend(directory.glob("*.tar.gz"))

	if not backups:
		searched = ", ".join(str(d.resolve()) for d in search_dirs)
		logger.warning(f"No backups found in: {searched}. Nothing to load.")
		return None

	return max(backups, key=lambda p: p.name)


def create_backup(paths: list[Path], instance_dir: Path, backup_dir: Path) -> Path:
	"""Creates a timestamped `.tar.gz` archive of the given paths. Any path inside `instance_dir` are archived relative to it, whereas the ones outside are archived under the `_abs/` prefix to preserve distinction.

	Args:
		paths (list[Path]): List of paths to backup.
		instance_dir (Path): Path to instance directory.
		backup_dir (Path): Path to backup directory.

	Returns:
		Path: Path to the created backup.
	"""

	timestamp = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
	archive_path = backup_dir / f"{backup_dir.name}_{timestamp}.tar.gz"

	with tarfile.open(archive_path, "w") as tar:
		for path in paths:
			if path.is_relative_to(instance_dir):
				tar.add(path, arcname=path.relative_to(instance_dir))
			else:
				tar.add(path, arcname=Path(ABS_PREFIX) / path.relative_to("/"), recursive=True)
	return archive_path


def rotate_backups(max_backups: int, backup_dir: Path) -> list[Path]:
	"""Deletes the oldest backups if the total exceeds `max_backups`.

	Args:
		max_backups (int): Maximum amount of concurrect backups.
		backup_dir (Path): Path to backup directory.

	Returns:
		list[Path]: All deleted backups in a list.
	"""

	backups = sorted(backup_dir.glob("*.tar.gz"))
	removed = backups[:-max_backups]
	for old in removed:
		old.unlink()
	return removed
