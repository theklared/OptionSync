import logging
from base64 import b64decode
from hashlib import sha1
from json import dumps
from pathlib import Path

from requests import Session

from .helpers import USER_DATA_PATH

logger = logging.getLogger(__name__)

type GitHubRequestData = dict[str, str | dict[str, str]]


def resolve_registry(
	session: Session,
	github_username: str,
	github_repository: str,
	github_file_path: str,
	allow_fetch_registry: bool,
) -> Path | None:
	"""Resolves the local registry path.

	Args:
		session (Session): requests.Session to use.
		github_username (str): GitHub registry username to fetch from.
		github_repository (str): GitHub registry repository to fetch from.
		github_file_path (str): GitHub registry file path to fetch from.
		allow_fetch_registry (bool): Whether to allow fetching the latest GitHub registry.

	Returns:
		Path | None: Path to the registry file, or None if it doesn't exist and fetching isn't allowed.
	"""

	registry_path = USER_DATA_PATH / "registry.json"
	if registry_path.exists():
		if allow_fetch_registry:
			logger.debug("Verifying registry...")
			verify_registry(session, github_username, github_repository, github_file_path, registry_path)
		return registry_path

	if not allow_fetch_registry:
		logger.warning("Unable to find registry and not authorized to fetch one. Skipping registry-dependant flags.")
		return None

	logger.debug(f"Registry not found. Writing new one: {registry_path.resolve()}")
	write_registry(session, github_username, github_repository, github_file_path, registry_path)
	return registry_path


def get_github_contents(
	session: Session,
	github_username: str,
	github_repository: str,
	github_file_path: str,
) -> GitHubRequestData:
	"""Retrieves the data for a file via GitHub API.

	Args:
		session: requests.Session to use.
		github_username (str): GitHub registry username to fetch from.
		github_repository (str): GitHub registry repository to fetch from.
		github_file_path (str): GitHub registry file path to fetch from.

	Returns:
		GitHubRequestData (dict[str, str | dict[str, str]]): GitHub request data.
	"""

	request = session.get(f"https://api.github.com/repos/{github_username}/{github_repository}/contents/{github_file_path}")
	request.raise_for_status()
	return request.json()


def decode_github_content(data: GitHubRequestData) -> str:
	"""Decodes the content of a file from the GitHub request data.

	Args:
		data (GitHubRequestData): Retrieved data from `get_github_contents()`.

	Returns:
		str: Decoded or still encoded file content.
	"""

	file_content = data["content"]

	# Linter thinks file_content can be a dict[str, str], though that will never actually happen.
	assert isinstance(file_content, str)

	file_content_encoding = data.get("encoding")
	if file_content_encoding == "base64":
		file_content = b64decode(file_content).decode()
	else:
		logger.warning(f"Unsupported encoding: {file_content_encoding}")
	return file_content


def git_blob_hash(content: bytes) -> str:
	"""Hashes a file's content the same way GitHub does.

	Args:
		content (bytes): File content in bytes.

	Returns:
		str: File hash in SHA1.
	"""

	header = f"blob {len(content)}\0".encode()
	return sha1(header + content).hexdigest()


def write_registry(
	session: Session,
	github_username: str,
	github_repository: str,
	github_file_path: str,
	registry_path: Path,
	data: GitHubRequestData | None = None,
):
	"""Writes a registry to a local file.

	Args:
		session (Session): requests.Session to use.
		github_username (str): GitHub registry username to fetch from.
		github_repository (str): GitHub registry repository to fetch from.
		github_file_path (str): GitHub registry file path to fetch from.
		registry_path (Path): Path to write registry to.
		data (GitHubRequestData | None, optional): GitHub request data if already fetched. Defaults to None.
	"""

	if not data:
		data = get_github_contents(session, github_username, github_repository, github_file_path)
	content = decode_github_content(data)

	with open(registry_path, "w") as file:
		file.write(dumps(content, indent=4))


def verify_registry(
	session: Session,
	github_username: str,
	github_repository: str,
	github_file_path: str,
	registry_path: Path,
):
	"""Verify your local registry against the latest GitHub version.

	Args:
		session (Session): requests.Session to use.
		github_username (str): GitHub registry username to fetch from.
		github_repository (str): GitHub registry repository to fetch from.
		github_file_path (str): GitHub registry file path to fetch from.
		registry_path (Path): Path to write registry to.
	"""

	data = get_github_contents(session, github_username, github_repository, github_file_path)
	github_hash = data.get("sha")

	content = open(registry_path, "r").read()
	bytes = content.encode()
	local_hash = git_blob_hash(bytes)

	# Write a new registry if outdated
	if github_hash != local_hash:
		logger.debug(f"Registry outdated! Writing new one: {registry_path.resolve}")
		write_registry(session, github_username, github_repository, github_file_path, registry_path, data)
