import inspect
import logging
import tarfile
from pathlib import Path
from typing import Any, Callable

from requests import Session

from flags import ActiveFlagType
from utils import ABS_PREFIX, create_backup, rotate_backups

logger = logging.getLogger(__name__)


def call_flag_logic(fn: Callable[..., Path], **wanted_arguments: Any) -> Any:
	"""Call `fn` with only the keyword arguments it declares in its signature. Skips the call entirely if any of the arguments resolve to None.

	Args:
		fn (Callable[..., Path]): Desired function to call.

	Returns:
		Any: The function's return value, or None if skipped.
	"""

	sig = inspect.signature(fn)
	args = {k: v for k, v in wanted_arguments.items() if k in sig.parameters}

	missing = [k for k, v in args.items() if v is None]
	if missing:
		logger.warning(f"Skipping {fn.__name__}: missing args {missing}")
		return None

	return fn(**args)

def save(
	active_flags: ActiveFlagType,
	instance_dir: Path,
	backup_dir: Path,
	max_backups: int,
	mc_version: str | None,
	registry_path: Path | None,
):
	"""Saves your instance into a backup.

	Args:
		active_flags (FlagType): All active flags for this run.
		instance_dir (Path): Path to instance directory.
		backup_dir (Path): Path to backup directory.
		max_backups (int): Max amount of concurrent backups.
		mc_version (str | None): Minecraft game version.
		registry_path (Path | None): Path to registry.
	"""

	paths_to_backup: list[Path] = []
	for name, data in active_flags.items():
		if not data.path.exists():
			logger.warning(f"'{name}' path does not exist: {data.path.resolve()}.")
			continue

		# Don't save empty directories
		if data.path.is_dir() and not any(data.path.iterdir()):
			logger.warning(f"'{name}' object is empty: {data.path.resolve()}.")
			continue

		if data.save_fn is not None:
			logger.debug(f"Calling custom save logic for '{name}'.")
			effective_path = call_flag_logic(
				data.save_fn,
				flag_obj=data.path,
				mc_version=mc_version,
				registry_path=registry_path,
			)

			if effective_path is None:
				logger.warning(f"Custom save logic for '{name}' returned nothing, falling back to default path.")
				effective_path = data.path
		else:
			effective_path = data.path
		paths_to_backup.append(effective_path)

	if paths_to_backup:
		# Make sure to stay underneath the backup maximum
		removed_backups = rotate_backups(max_backups, backup_dir)
		for i in removed_backups:
			logger.info(f"Removed old backup: {i.resolve()}")

		path = create_backup(paths_to_backup, instance_dir, backup_dir)
		logger.info(f"Created backup: {path.resolve()}")


def load(
	active_flags: ActiveFlagType,
	instance_dir: Path,
	backup_path: Path,
	session: Session,
	mc_version: str | None,
	mod_loader: str | None,
	shader_loader: str,
	keep_unknown_files: bool,
	registry_path: Path | None,
):
	"""Loads a backup into your instance, overwriting your pre-existing files.

	Args:
		active_flags (FlagType): All active flags for this run.
		instance_dir (Path): Path to instance directory.
		backup_path (Path): Path to desired backup.
		session (Session): requests.Session to use.
		mc_version (str | None): Minecraft game version.
		mod_loader (str | None): Mod loader.
		shader_loader (str): Shader loader.
		keep_unknown_files (bool): Whether to keep unknown files (mods, resource-packs, shader-packs.)
		registry_path (Path | None): Path to registry.
	"""

	# Extract backup
	with tarfile.open(backup_path, "r") as tar:
		for member in tar.getmembers():
			path = Path(member.name)
			if path.parts[0] == ABS_PREFIX:
				member.name = str(path.relative_to(ABS_PREFIX))
				tar.extract(member, "/")
				logger.debug(f"Extracting '{member.name}' to root.")
			else:
				tar.extract(member, instance_dir)
				logger.debug(f"Extracting '{member.name}' to {instance_dir.resolve()}.")

	for name, data in active_flags.items():
		if data.load_fn is not None:
			logger.debug(f"Calling custom load logic for {name}.")
			call_flag_logic(
				data.load_fn,
				flag_obj=data.path,
				mc_version=mc_version,
				mod_loader=mod_loader,
				shader_loader=shader_loader,
				keep_unknown_files=keep_unknown_files,
				session=session,
				registry_path=registry_path,
			)
