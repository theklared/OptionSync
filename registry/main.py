import json
import logging
import os
from argparse import ArgumentParser, Namespace
from pathlib import Path

import platformdirs
from generation import generate_options
from requests import get

from registry import build_registry, load_all_versions

logger = logging.getLogger(__name__)


def fetch_major_releases() -> list[str]:
	"""Fetches the Minecraft version manifest and returns a list of release version IDs.

	Returns:
	    list[str]: Every major release version.
	"""

	return [
		v["id"]
		for v in get("https://launchermeta.mojang.com/mc/game/version_manifest.json").json()["versions"]
		if v["type"] == "release"
	]


def validate_options(versions: list[str], files_dir: Path) -> set[str] | None:
	"""Compares existing versions with the major releases.

	Args:
	    versions (list[str]): Every major release version.
	    files_dir (Path): Path to directory with all option files.

	Returns:
	    set[str]: If any major versions are missing.
	    None: If all major versions are found.
	"""

	versions_found = []
	for file in files_dir.glob("options_*.txt"):
		match = next((v for v in versions if v in file.name), None)
		if match:
			versions_found.append(match)

	missing_versions = set(versions) - set(versions_found)
	if missing_versions:
		logger.warning(f"Options for versions not found: {missing_versions}.")
		return missing_versions


def main(args: Namespace):
	"""Entrypoint for building the option-registry.

	Args:
		args (Namespace): Argument namespace from argparse.

	Raises:
		ValueError: Raises if the output path is empty.
		NotADirectoryError: Raises if the directory containing your options.txt files isn't present.
		FileNotFoundError: Raises if your rules.json file isn't present.
	"""

	files_dir: Path = args.files_dir
	if not files_dir.exists():
		raise NotADirectoryError(f"Not a directory: {files_dir.resolve()}.")

	rules_path: Path = args.rules_path
	if not rules_path.exists():
		raise FileNotFoundError(f"Not a file: {rules_path.resolve()}.")

	# Check if all version files are present
	latest_versions = fetch_major_releases()
	missing_versions = validate_options(latest_versions, files_dir)

	# If missing any major versions try to generate them
	if missing_versions and args.allow_generation:
		generate_options(missing_versions, files_dir)

	# Delete the registry if pre-existing
	registry_path: Path = args.output
	if registry_path.exists():
		registry_path.unlink()

	# Build the registry
	version_data = load_all_versions(files_dir)
	registry = build_registry(version_data, rules_path)

	# Avoid FileNotFoundError by making sure parent directories exist
	if not registry_path.parent.exists():
		os.mkdir(registry_path.parent)

	# Write the registry
	with open(registry_path, "w") as file:
		file.write(json.dumps(registry, indent=4))
	logger.info(f"Registry successfully built to {registry_path.resolve()} with {len(registry)} standardized keys.")


if __name__ == "__main__":
	registry_path = platformdirs.user_data_path("OptionSync", "theklared") / "registry.json"

	parser = ArgumentParser(description="Minecraft Instance Synchronizer: Option Registry")
	parser.add_argument("--files-dir", "-f", type=Path, help="Path to directory with all option files.", required=True)
	parser.add_argument("--rules-path", "-r", type=Path, help="Path to your rules.json for matching.")
	parser.add_argument(
		"--output",
		"-o",
		default=registry_path,
		help="Path to output registry.",
		type=Path,
	)
	parser.add_argument(
		"--allow-generation",
		"-a",
		action="store_true",
		default=False,
		help="Allow the program to generate the options if missing.",
	)
	parser.add_argument("--verbose", action="store_true", default=False, help="Log debug information.")
	args = parser.parse_args()

	logging.basicConfig(
		level=logging.DEBUG if args.verbose else logging.INFO,
		format="[%(levelname)s] OptionSync >> %(message)s",
	)

	main(args)
