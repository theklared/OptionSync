import asyncio
import json
import logging
import shutil
from pathlib import Path
from typing import Any

import platformdirs
from requests import Session

from utils.indexing import IndexMeta, get_file_sha512, resolve_index, write_index
from utils.modrinth import download_files, get_latest_versions_from_hashes

logger = logging.getLogger(__name__)

OS_INDEX = ".os_index"
USER_DATA_PATH = platformdirs.user_data_path("OptionSync", appauthor=False)
USER_CONFIG_PATH = platformdirs.user_config_path("OptionSync", appauthor=False)


def build_key_map(registry_path: Path, mc_version: str, inverse: bool) -> dict:
	registry = json.loads(registry_path.read_text())
	if inverse:
		return build_inverse_mapping(registry, mc_version)
	return {
		standard: version_map[mc_version]
		for standard, version_map in registry.items()
		if mc_version in version_map  # fmt: skip
	}


def translate_file(source_file: Path, target_file: Path, key_map: dict) -> None:
	lines = source_file.read_text().splitlines(keepends=True)
	target_file.write_text("".join(translate_lines(lines, key_map)))


def _handle_hashes(
	index: dict[str, IndexMeta],
	session: Session,
	mc_version: str,
	loader: str,
) -> tuple[list[str], list[str], list[str]]:
	"""Gathers a list of project hashes from the

	Args:
		index (dict[str, IndexMeta]): A dictionary mapping a hash to its `IndexMeta`.
		session (Session): requests.Session to use.
		mc_version (str): Minecraft game version.
		loader (str): Mod/Shader loader.

	Returns:
		tuple[list[str], list[str]]: A tuple of lists with found hashes and projects the Modrinth API did not recognize.
	"""

	sha512 = [m.sha512 for m in index.values() if m.sha512]
	sha1 = [m.sha1 for m in index.values() if m.sha1 and not m.sha512]

	api_results = {}
	if sha512:
		api_results.update(get_latest_versions_from_hashes(session, sha512, [loader], [mc_version], algorithm="sha512"))
	if sha1:
		api_results.update(get_latest_versions_from_hashes(session, sha1, [loader], [mc_version], algorithm="sha1"))

	# Remove files that already are up to date
	for hash, version in api_results:
		hashes = version["files"]["hashes"]
		if hashes["sha512"] == hash or hashes["sha1"] == hash:
			api_results.popitem(hash)

	missing_projects = [h for h in sha512 if h not in api_results] + [h for h in sha1 if h not in api_results]
	return api_results, missing_projects


def _handle_api_result(
	results: dict[str, Any],
	flag_obj: Path,
	missing_projects: list[str],
	index: dict[str, IndexMeta],
	keep_unknown_files: bool,
):
	"""Handles the API results for the Modrinth file loading.

	Args:
		results (dict[str, Any]): A dictionary mapping hashes to the most recent file of the project.
		flag_obj (Path): Path to your flag directory.
		missing_projects (list[str]): _description_
		index (dict[str, IndexMeta]): _description_
		keep_unknown_files (bool): Whether to keep files not recognized by the Modrinth API.
	"""

	logger.debug(json.dumps(results, indent=4))
	passed, failed = asyncio.run(download_files(results, flag_obj))

	for hash in missing_projects:
		file_name = index[hash].file_name
		if not keep_unknown_files:
			logger.warning(f"Couldn't find project for '{file_name}'.")
			continue

		file_path = Path(index[hash].file_path)
		if not file_path.exists() or file_path.parent == flag_obj:
			logger.warning(f"Couldn't find project for '{file_name}' and the old object was not found.")
			continue

		# Move the old object into the new directory
		dst = flag_obj / file_name
		shutil.copy(file_path, dst)
		logger.debug(f"Copied '{file_path.resolve()}' to '{dst.resolve()}'")
		logger.debug(f"Couldn't find project for '{file_name}', using old version instead.")

	# Debugging purposes
	for path in passed:
		logger.debug(f"Downloaded: {path.name}")
	for exception in failed:
		logger.warning(f"Download Failed: {exception}")


def handle_modrinth_file_loading(
	flag_obj: Path,
	session: Session,
	file_pattern: str,
	mc_version: str,
	loader: str,
	keep_unknown_files: bool,
):
	"""Handles updating your files via the Modrinth API.

	Args:
		flag_obj (Path): Path to your flag directory.
		session (Session): requests.Session to use.
		file_pattern (str): File pattern to scan for.
		mc_version (str): Minecraft game version.
		loader (str): Loader dependency (vanilla, shader, mod).
		keep_unknown_files (bool): Whether to keep files not recognized by the Modrinth API.
	"""

	index = resolve_index(flag_obj, file_pattern)
	api_results, missing_projects = _handle_hashes(index, session, mc_version, loader)
	_handle_api_result(api_results, flag_obj, missing_projects, index, keep_unknown_files)


def handle_index_creation(flag_obj: Path, file_pattern: str) -> Path:
	# This is a really bad docstring
	"""Handles the index creation of your `flag_obj` directory.

	Args:
		flag_obj (Path): Path to your flag directory.
		file_pattern (str): File pattern to search for.

	Returns:
		Path: Path to the index folder.
	"""

	index = flag_obj / OS_INDEX
	index.mkdir(parents=True, exist_ok=True)

	for file in flag_obj.glob(file_pattern):
		toml_path = (index / file.stem).with_suffix(".toml")
		write_index(toml_path, file.name, file.resolve(), get_file_sha512(file))
	return index


def build_inverse_mapping(registry: dict, mc_version: str) -> dict[str, str]:
	"""Build an inverse mapping of the registry.

	Args:
		registry (dict): Registry content.
		mc_version (str): Minecraft game version.

	Returns:
		dict[str, str]: Reversed registry mapping.
	"""

	return {
		real_key: standard
		for standard, version_map in registry.items()
		for version, real_key in version_map.items()
		if version == mc_version
	}


def translate_lines(lines: list[str], key_map: dict[str, str]) -> list[str]:
	"""Translates option keys in lines using the provided mapping, skipping lines without a colon.

	Args:
		lines (list[str]): List of lines to translate.
		key_map (dict[str, str]): Your key mapping (inverse or original registry).

	Returns:
		list[str]: List of translated lines.
	"""

	result = []
	for line in lines:
		key, sep, value = line.partition(":")
		if not sep:
			result.append(line)
			continue

		translated = key_map.get(key.strip(), key.strip())
		result.append(f"{translated}:{value}")
	return result
