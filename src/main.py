import logging
from argparse import ArgumentParser, Namespace
from pathlib import Path

from flags import resolve_flag_path_by_name, resolve_flags
from operations import load, save
from parsing import preset, synchronizing
from presets import delete, flags, generate_preset, list, load_preset
from utils import (
	USER_CONFIG_PATH,
	USER_DATA_PATH,
	make_session,
	parse_mmc_pack,
	parse_mods,
	resolve_backup,
	resolve_registry,
)

logger = logging.getLogger(__name__)


def validate_instance(instance: Path, backup_dir: Path) -> tuple[bool, Path | None]:
	"""Validate given instance before any work begins.

	Args:
		instance (Path): Path to instance.
		backup_dir (Path): Path to the backup directory.

	Returns:
		tuple[bool, Path | None]: Whether the instance is valid, and the validated path to the backup directory.
	"""

	if not instance.exists():
		logger.warning(f"Invalid instance path: {instance.resolve()}.")
		return False

	minecraft_path = instance / "minecraft"
	if not minecraft_path.exists():
		logger.warning(f"Invalid Minecraft path: {minecraft_path.resolve()}.")
		return False

	if not backup_dir.exists():
		USER_DATA_PATH.mkdir(exist_ok=True)
		logger.warning(
			f"Invalid backup path: {backup_dir}. Defaulting to: {USER_DATA_PATH.resolve()}. (loading will still use this backup path if it's the latest version)"
		)
		return True, USER_DATA_PATH
	return True, backup_dir


def entry_sync(args: Namespace, intent: str):
	status, backup_dir = validate_instance(args.instance, args.backup_dir)
	if not status:
		logger.warning("Your instance is not valid. To keep your data intact, OptionSync is stopping.")
		return

	# backup_dir is a Path, but the linter doesn't understand that
	assert isinstance(backup_dir, Path)

	# active_flags & dependencies
	active_flags, dependencies = resolve_flags(args, args.instance)
	logger.debug(f"Flag Dependencies: {dependencies}")

	# dependencies
	mc_version = None
	mod_loader = None
	registry_path = None
	shader_loader = None

	# intent
	logger.debug(f"Intent: {intent}")
	logger.debug(f"Instance Directory: {args.instance.resolve()}")

	# backup_dir
	backup_dir.mkdir(parents=True, exist_ok=True)
	logger.debug(f"Backup Directory: {backup_dir.resolve()}")
	logger.debug(f"Max Backups: {args.max_backups}")

	# mc_version & mod_loader
	if dependencies & {"mc_version", "mod_loader"}:
		mc_version, mod_loader = parse_mmc_pack(args.instance / "mmc-pack.json")
		logger.debug(f"Minecraft Version: {mc_version}")
		logger.debug(f"Mod Loader: {mod_loader}")

	# registry
	session = make_session()
	if dependencies & {"registry"}:
		registry_path = resolve_registry(
			session,
			github_username=args.github_username,
			github_repository=args.github_repository,
			github_file_path=args.github_file_path,
			allow_fetch_registry=args.allow_fetch_registry,
		)
		logger.debug(f"Registry Path: {registry_path.resolve()}")

	# save
	if intent == "save":
		save(
			active_flags=active_flags,
			instance_dir=args.instance,
			backup_dir=backup_dir,
			max_backups=args.max_backups,
			mc_version=mc_version,
			registry_path=registry_path,
		)
		logger.info("Successfully saved your instance.")
		return

	# backup
	backup = resolve_backup(backup_dir, args.force_backup, args.allow_load_any_backup_dir)
	if not backup:
		return
	logger.debug(f"Using backup: {backup.resolve()}")

	# shader_loader
	if dependencies & {"shader_loader"}:
		mods_dir = resolve_flag_path_by_name(args, args.instance, "mods")
		logger.debug(f"Mods Directory: {mods_dir.resolve()}")
		shader_loader = parse_mods(mods_dir, session)
		logger.debug(f"Shader Loader: {shader_loader}")

	# load
	load(
		active_flags=active_flags,
		instance_dir=args.instance,
		backup_path=backup,
		session=session,
		mc_version=mc_version,
		mod_loader=mod_loader,
		shader_loader=shader_loader,
		keep_unknown_files=args.keep_unknown_files,
		registry_path=registry_path,
	)


def main():
	parser = ArgumentParser(description="Minecraft Instance Synchronizer")
	parser.add_argument("--verbose", action="store_true", default=False, help="use verbose logger.")
	subparsers = parser.add_subparsers(dest="command", required=True)

	sync = synchronizing()
	save_parser = subparsers.add_parser("save", parents=[sync], help="save current instance options.")
	load_parser = subparsers.add_parser("load", parents=[sync], help="load saved options into the instance.")
	sync_parsers = {"save": save_parser, "load": load_parser}

	presets = preset()
	subparsers.add_parser("preset", parents=[presets], help="manage your presets")

	args = parser.parse_args()
	intent = args.command.lower()

	logging.basicConfig(
		level=logging.DEBUG if args.verbose else logging.INFO,
		format="[%(levelname)s] OptionSync >> %(message)s",
	)

	USER_CONFIG_PATH.mkdir(exist_ok=True)
	USER_DATA_PATH.mkdir(exist_ok=True)

	preset_dir = USER_CONFIG_PATH / "presets"
	preset_dir.mkdir(exist_ok=True)

	# Main Entrypoint
	if intent == "preset":
		action = args.action.lower()
		match action:
			case "generate":
				generate_preset(preset_dir, args)
			case "delete":
				delete(preset_dir, args.name, args.yes)
			case "list":
				list(preset_dir)
			case "flags":
				flags()
	elif intent in ("save", "load"):
		if args.preset:
			# If we use a preset we need to prioritize CLI flags set along with the preset.
			# Therefore, we load the preset values in the same format as argparse and override
			# the defaults of whichever parser is being used (save/load).

			preset_values = load_preset(preset_dir, args.preset)
			if preset_values:
				sync_parsers[intent].set_defaults(**preset_values)
				args = parser.parse_args()

		for name in args.enable:  # list[str]
			setattr(args, name, True)
		for name in args.disable:  # list[str]
			setattr(args, name, False)
		entry_sync(args, intent)


if __name__ == "__main__":
	main()
