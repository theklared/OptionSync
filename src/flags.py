import logging
import shutil
from argparse import Namespace
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Generic, TypeVar

from requests import Session

from utils import (
	build_key_map,
	handle_index_creation,
	handle_modrinth_file_loading,
	translate_file,
)

logger = logging.getLogger(__name__)
OS_FILE = ".os_file"


def mods_save(flag_obj: Path) -> Path:
	return handle_index_creation(flag_obj, "*.jar")


def resource_packs_save(flag_obj: Path) -> Path:
	return handle_index_creation(flag_obj, "*.zip")


def mods_load(flag_obj: Path, session: Session, mc_version: str, mod_loader: str, keep_unknown_files: bool):
	handle_modrinth_file_loading(flag_obj, session, mc_version, mod_loader, "*.jar", keep_unknown_files)


def shader_packs_load(
	flag_obj: Path,
	session: Session,
	mc_version: str,
	shader_loader: str,
	keep_unknown_files: bool,
) -> None:
	handle_modrinth_file_loading(flag_obj, session, mc_version, shader_loader, "*.zip", keep_unknown_files)


def resource_packs_load(flag_obj: Path, session: Session, mc_version: str, keep_unknown_files: bool) -> None:
	handle_modrinth_file_loading(flag_obj, session, mc_version, "minecraft", "*.zip", keep_unknown_files)


def options_save(flag_obj: Path, mc_version: str, registry_path: Path) -> Path:
	# We cannot overwrite the options.txt file since it already works and would break if
	# ran without OptionSync, therefore we clone it and return that backup to OptionSync.
	backup_file = flag_obj.parent / "options.txt.os_file"
	shutil.copy(flag_obj, backup_file)  # flag_obj is the options.txt file.
	key_map = build_key_map(registry_path, mc_version, inverse=True)
	translate_file(backup_file, backup_file, key_map)
	return backup_file


def options_load(flag_obj: Path, mc_version: str, registry_path: Path):
	backup_file = flag_obj.parent / "options.txt.os_file"
	key_map = build_key_map(registry_path, mc_version, inverse=False)
	translate_file(backup_file, flag_obj, key_map)
	backup_file.unlink()


PathT = TypeVar("PathT", str, Path)


@dataclass(frozen=True)
class Flag(Generic[PathT]):
	path: PathT
	save_fn: Callable[..., Any] | None = None
	load_fn: Callable[..., Any] | None = None
	dependencies: set[str] = field(default_factory=set)


# Possible Dependencies:
# - mc_version
# - mod_loader
# - registry
# - shader_loader

type FlagType = dict[str, Flag[str]]
type ActiveFlagType = dict[str, Flag[Path]]

# I made the mistake of naming something so crucial "Flag" in a CLI tool. Whoops.
FLAGS: FlagType = {
	"mods": Flag(
		path="minecraft/mods",
		save_fn=mods_save,
		load_fn=mods_load,
		dependencies={"mc_version", "mod_loader"},
	),
	"options": Flag(
		path="minecraft/options.txt",
		save_fn=options_save,
		load_fn=options_load,
		dependencies={"mc_version", "registry"},
	),
	"resource-packs": Flag(
		path="minecraft/resourcepacks",
		save_fn=resource_packs_save,
		load_fn=resource_packs_load,
		dependencies={"mc_version"},
	),
	"shader-packs": Flag(
		path="minecraft/shaderpacks",
		save_fn=resource_packs_save,  # they use the same saving
		load_fn=shader_packs_load,
		dependencies={"mc_version", "shader_loader"},
	),
	"schematics": Flag(path="minecraft/schematics"),
	"mod-config": Flag(path="minecraft/config"),
	"screenshots": Flag(path="minecraft/screenshots"),
	"logs": Flag(path="minecraft/logs"),
	"servers": Flag(path="minecraft/servers.dat"),
}


def resolve_flag_path(instance_dir: Path, flag: Flag, custom_path: Path | None) -> Path:
	"""Resolves the effective filesystem path for a flag.

	Args:
		instance_dir (Path): Path to instance directory.
		flag (Flag): Desired flag.
		custom_path (Path | None): Optional custom path.

	Returns:
		Path: Flag's path or custom path if provided.
	"""

	return custom_path if custom_path is not None else instance_dir / flag.path


def resolve_flag_path_by_name(args: Namespace, instance_dir: Path, name: str) -> Path:
	"""Resolves a flag's path regardless of whether the flag is active

	Args:
		args (Namespace):  Argument namespace from argparse.
		instance_dir (Path): Path to instance directory.
		name (str): Name of flag.

	Returns:
		Path: Flag's path.
	"""

	custom_path = getattr(args, f"{name}_path", None)
	return resolve_flag_path(instance_dir, FLAGS[name], custom_path)


def resolve_flags(args: Namespace, instance_dir: Path) -> tuple[ActiveFlagType, set[str]]:
	"""Builds a new object containing only the active flags for this session.

	Args:
		args (Namespace): Argument namespace from argparse.
		instance_dir (Path): Path to instance directory.

	Returns:
		ActiveFlagType: New object containing only the active flags for this call.
	"""

	active_flags: ActiveFlagType = {}
	dependencies = set()
	logger.debug("Active Flags:")
	for name, data in FLAGS.items():
		if not getattr(args, name, False):
			continue

		dependencies.update(data.dependencies)
		custom_path = getattr(args, f"{name}_path", None)
		resolved_path = resolve_flag_path(instance_dir, FLAGS[name], custom_path)
		active_flags[name] = Flag(path=resolved_path, save_fn=data.save_fn, load_fn=data.load_fn)
		logger.debug(f"    Flag '{name}' is enabled with path: {resolved_path.resolve()}.")
	return active_flags, dependencies
