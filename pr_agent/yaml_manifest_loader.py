"""Secure Dynaconf loader for YAML-based manifests.

This loader allows users to consolidate their PR-Agent configuration into a
single YAML manifest that can optionally "extend" additional manifest files or
legacy TOML configuration fragments. The loader mirrors the safety guarantees of
the custom TOML loader by enforcing file-size limits, guarding against
path-escape attempts, and replacing lists/dicts instead of appending.
"""

from __future__ import annotations

import importlib
import os
from pathlib import Path
from typing import Any, Dict, Iterable, MutableMapping, Optional, Set

import tomllib
import yaml
from jinja2.exceptions import SecurityError

from pr_agent.log import get_logger

MAX_MANIFEST_SIZE_BYTES = 100 * 1024 * 1024
MAX_EXTEND_DEPTH = 20
RESERVED_TOP_LEVEL_KEYS = {"manifest", "manifest_version", "meta", "extends"}


def load(obj, env: Optional[str] = None, silent: bool = True, key: Optional[str] = None, filename: Optional[str] = None):
    """Entry-point invoked by Dynaconf."""

    try:
        if hasattr(obj, "_yaml_manifest_loaded") and obj._yaml_manifest_loaded:
            return

        manifest_path = _resolve_manifest_path(obj, filename)
        if manifest_path is None:
            return

        data = _load_manifest_tree(manifest_path, visited=set(), depth=0)
        for section_name, section_data in data.items():
            if not isinstance(section_data, MutableMapping):
                get_logger().warning(
                    "Manifest section '%s' is not a mapping; skipping", section_name
                )
                continue

            if key is None or key == section_name:
                obj.set(section_name, section_data)

        obj._yaml_manifest_loaded = True

    except Exception as exc:  # pragma: no cover - defensive logging
        if not silent:
            raise
        get_logger().exception("Failed loading YAML manifest: %s", exc)


def _resolve_manifest_path(obj, filename: Optional[str]) -> Optional[Path]:
    """Determine which manifest file (if any) should be loaded."""

    candidates: Iterable[Optional[Path]] = (
        _to_path(filename),
        _to_path(os.environ.get("PR_AGENT_MANIFEST_FILE")),
        _to_path(getattr(obj, "manifest_file", None)),
        *_default_manifest_locations(),
    )

    for candidate in candidates:
        if candidate and candidate.is_file():
            return candidate.resolve()

    return None


def _default_manifest_locations() -> Iterable[Path]:
    repo_root = _find_repository_root()
    search_roots = []
    if repo_root:
        search_roots.append(repo_root)

    # Fallback to the current working directory if repo root is not found.
    search_roots.append(Path.cwd())

    suffixes = (".yaml", ".yml")
    relative_candidates = (
        Path("config/manifest"),
        Path("manifest"),
    )

    for root in search_roots:
        for base in relative_candidates:
            for suffix in suffixes:
                yield (root / f"{base}{suffix}").resolve()


def _find_repository_root() -> Optional[Path]:
    cwd = Path.cwd().resolve()
    while True:
        if (cwd / ".git").is_dir():
            return cwd
        if cwd == cwd.parent:
            return None
        cwd = cwd.parent


def _load_manifest_tree(path: Path, visited: Set[Path], depth: int) -> Dict[str, Any]:
    if depth >= MAX_EXTEND_DEPTH:
        raise SecurityError("Maximum manifest extend depth exceeded")

    resolved = path.resolve()
    if resolved in visited:
        raise SecurityError(f"Recursive manifest include detected: {resolved}")

    if not resolved.is_file():
        raise FileNotFoundError(f"Manifest file not found: {resolved}")

    if resolved.stat().st_size > MAX_MANIFEST_SIZE_BYTES:
        raise SecurityError(f"Manifest file too large: {resolved}")

    visited.add(resolved)

    suffix = resolved.suffix.lower()
    if suffix in {".yaml", ".yml"}:
        with resolved.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
        if not isinstance(data, dict):
            raise SecurityError(f"Root of manifest must be a mapping: {resolved}")

        extends = data.get("extends", [])
        if extends and not isinstance(extends, list):
            raise SecurityError("'extends' must be a list of relative file paths")

        combined: Dict[str, Any] = {}
        for extend_entry in extends or []:
            child_path = _resolve_extend_path(extend_entry, base_dir=resolved.parent)
            child_data = _load_manifest_tree(child_path, visited, depth + 1)
            combined = _merge_dicts(combined, child_data)

        payload = {
            key: value
            for key, value in data.items()
            if key not in RESERVED_TOP_LEVEL_KEYS
        }
        combined = _merge_dicts(combined, payload)
        return combined

    if suffix == ".toml":
        return _load_toml_fragment(resolved)

    raise SecurityError(f"Unsupported manifest extension: {resolved.suffix}")


def _resolve_extend_path(entry: Any, base_dir: Path) -> Path:
    if not isinstance(entry, str):
        raise SecurityError("Extend entries must be string file paths")

    entry = entry.strip()

    if entry.startswith("builtin://"):
        entry = f"package://pr_agent/{entry[len('builtin://'):]}"

    if entry.startswith("package://"):
        package_spec = entry[len("package://") :]
        if "/" in package_spec:
            package_name, resource_path = package_spec.split("/", 1)
        else:
            package_name, resource_path = package_spec, ""

        if package_name != "pr_agent":
            raise SecurityError("Only package://pr_agent/... resources are allowed")

        module = importlib.import_module(package_name)
        package_root = Path(module.__file__).resolve().parent
        candidate = (package_root / resource_path).resolve()
    else:
        raw_path = Path(os.path.expanduser(entry))
        candidate = raw_path if raw_path.is_absolute() else (base_dir / raw_path)
        candidate = candidate.resolve()

    if not _is_path_allowed(candidate):
        raise SecurityError(f"Extend path outside allowed directories: {entry}")

    return candidate


def _is_path_allowed(path: Path) -> bool:
    repo_root = _find_repository_root()
    package_root = Path(__file__).resolve().parent
    package_settings = package_root / "settings"

    allowed_roots = {package_settings, package_root}
    if repo_root:
        allowed_roots.add(repo_root)

    allowed_roots.add(Path.cwd().resolve())

    for root in allowed_roots:
        try:
            path.relative_to(root)
            return True
        except ValueError:
            continue
    return False


def _load_toml_fragment(path: Path) -> Dict[str, Any]:
    with path.open("rb") as fh:
        data = tomllib.load(fh)

    if not isinstance(data, dict):
        raise SecurityError(f"TOML fragment root must be a table: {path}")

    return data


def _merge_dicts(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    result = dict(base)
    for key, value in override.items():
        if (
            key in result
            and isinstance(result[key], dict)
            and isinstance(value, dict)
        ):
            result[key] = _merge_dicts(result[key], value)
        else:
            result[key] = value
    return result


def _to_path(value: Optional[str | Path]) -> Optional[Path]:
    if value in (None, ""):
        return None
    if isinstance(value, Path):
        return value.expanduser().resolve()
    return Path(os.path.expanduser(str(value))).resolve()


