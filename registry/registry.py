import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

type VERSION_TYPE = dict[str, list[tuple[str, str]]]
type REGISTRY_TYPE = dict[str, dict[str, str]]
type ASSIGNED_TYPE = set[tuple[str, str]]  # (version, key)


def parse_options_file(path: Path) -> list[tuple[str, str]]:
	"""Parse a 'key: value' formatted file into an ordered list of (key, raw_value) pairs. Lines that don't match 'key: value' are skipped.

	Args:
	    path (Path): Path to options.txt file.

	Returns:
	    list[tuple[str, str]]: A list of tuples containing the key and value of each line.
	"""

	entries = []
	for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
		line = line.strip()
		if ":" in line:
			key, _, value = line.partition(":")
			entries.append((key.strip(), value.strip()))
	return entries


def sort_versions(versions: list[str]) -> list[str]:
	# TODO: Polish up old docstring
	"""Sort version strings numerically where possible."""
	return sorted(versions, key=lambda v: tuple(int(p) for p in v.split(".")))


def load_all_versions(file_directory: Path) -> VERSION_TYPE:
	"""Load all files from your directory with 'options_{version}.txt' formatted names.

	Args:
	    file_directory (Path): The folder containing your option files.

	Returns:
	    VERSION_TYPE: A dictionary mapping the version to a list of key-value pairs. (ex: { "1.12": [("sens", 100)] })
	"""

	files: VERSION_TYPE = {}
	for file in sorted(file_directory.glob("options_*.txt")):
		_, _, version = file.stem.partition("_")
		files[version] = parse_options_file(file)
	return files


def names_are_similar(a: str, b: str) -> bool:
	# TODO: Write documentation.
	if a in b or b in a:
		return True

	a_suffix = a.rsplit("_", 1)[-1]
	b_suffix = b.rsplit("_", 1)[-1]

	if a_suffix == b_suffix and a_suffix not in ("", a, b):
		return True
	return False


def load_rules(path: Path) -> dict:
	return json.loads(path.read_text(encoding="utf-8"))


def assign_exact_matches(
	versions: list[str],
	version_data: VERSION_TYPE,
	registry: REGISTRY_TYPE,
	assigned: ASSIGNED_TYPE,
) -> None:
	# TODO: Write documentation.
	# TODO: Write more comments.
	key_occurrences: dict[str, list[tuple[str, int]]] = {}
	for version in versions:
		for index, (key, _) in enumerate(version_data[version]):
			if (version, key) not in assigned:
				key_occurrences.setdefault(key, []).append((version, index))

	for key, occurrences in key_occurrences.items():
		if len(occurrences) > 1:
			registry.setdefault(key, {})
			for version, index in occurrences:
				registry[key][version] = key
				assigned.add((version, key))


def assign_rules(
	versions: list[str],
	version_data: VERSION_TYPE,
	registry: REGISTRY_TYPE,
	assigned: ASSIGNED_TYPE,
	rules_path: Path,
) -> None:
	# TODO: Write documentation.

	rules = load_rules(rules_path)
	maps_to_rules: dict[str, str] = {r["from"]: r["standard"] for r in rules.get("maps_to", [])}
	# You theoretically could add more rule-types here if needed for future versions
	# I just really don't want to have to maintain this too heavily.

	for version in versions:
		for _, (key, _) in enumerate(version_data[version]):
			standard = None

			if key in maps_to_rules:
				standard = maps_to_rules[key]

			if standard is None:
				continue

			registry.setdefault(standard, {})
			registry[standard][version] = key
			assigned.add((version, key))


def assign_unresolved(
	versions: list[str],
	version_data: VERSION_TYPE,
	registry: REGISTRY_TYPE,
	assigned: ASSIGNED_TYPE,
) -> None:
	# TODO: Write documentation.
	# TODO: Write more comments.
	unresolved = [
		(version, key, value)
		for version in versions
		for _, (key, value) in enumerate(version_data[version])
		if (version, key) not in assigned
	]

	if not unresolved:
		logger.info("No unresolved keys.")
		return

	logger.info(f"{len(unresolved)} unresolved keys added to their own group:")
	registry.setdefault("unresolved", {})
	for version, key, value in unresolved:
		logger.info(f"  [{version}] | {key}: {value}")
		registry["unresolved"][version] = key


def build_registry(version_data: VERSION_TYPE, rules_path: Path) -> REGISTRY_TYPE:
	"""Builds a JSON registry based on a pre-defined ruleset to standardize names.

	Args:
	    version_data (VERSION_TYPE): Your dictionary mapping of version-to-kv pairs.
	    rules_path (Path): Path to the rules for matching.

	Returns:
	    REGISTRY_TYPE: Your registry. Ex: { "Sensitivity": { "1.12": "sens" } }
	"""

	versions = list(version_data.keys())
	
	# registry[standard] = { version: key }
	registry: REGISTRY_TYPE = {}

	# Track which (version, index) entries have already been assigned
	assigned: ASSIGNED_TYPE = set()

	assign_rules(versions, version_data, registry, assigned, rules_path)
	assign_exact_matches(versions, version_data, registry, assigned)
	assign_unresolved(versions, version_data, registry, assigned)

	return registry
