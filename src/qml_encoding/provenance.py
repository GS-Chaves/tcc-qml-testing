"""Registra as versões e os arquivos que permitem rastrear uma execução local."""

import hashlib
import json
import platform
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any


def source_hashes() -> dict[str, str]:
    """Calcula hashes do pacote e das configurações presentes nesta instalação."""
    package = Path(__file__).resolve().parent
    files = {f"qml_encoding/{path.relative_to(package)}": path for path in package.rglob("*.py")}
    root = source_root()
    if root is not None:
        for name in ("pyproject.toml", "uv.lock", ".python-version"):
            if (root / name).is_file():
                files[name] = root / name
        for path in (root / "tests").rglob("*.py"):
            files[str(path.relative_to(root))] = path
        for path in (root / "configs").glob("*.json"):
            files[str(path.relative_to(root))] = path
    return {
        name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in sorted(files.items())
    }


def source_root() -> Path | None:
    """Localiza fontes e metadados mesmo na imagem sem histórico Git."""
    package_path = Path(__file__).resolve().parent
    for parent in package_path.parents:
        if (parent / "src" / "qml_encoding").resolve() == package_path and (
            parent / "pyproject.toml"
        ).is_file():
            return parent
    return None


def repository_root() -> Path | None:
    root = source_root()
    return root if root is not None and (root / ".git").exists() else None


def _git_value(root: Path, *arguments: str) -> str | None:
    """Consulta o Git local sem executar um shell ou acessar serviços remotos."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *arguments],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def environment_manifest() -> dict[str, Any]:
    """Registra ambiente e revisão sem presumir que a instalação tenha um checkout."""
    packages: dict[str, str | None] = {}
    for name in ("tcc-qml-encoders", "qiskit", "numpy", "scipy"):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    root = repository_root()
    status = _git_value(root, "status", "--porcelain") if root else None
    source = source_root()
    revision_file = source / "source_revision.json" if source else None
    declared = (
        json.loads(revision_file.read_text()) if revision_file and revision_file.exists() else None
    )
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
        "packages": packages,
        "git_commit": _git_value(root, "rev-parse", "HEAD") if root else None,
        "git_branch": _git_value(root, "branch", "--show-current") if root else None,
        "git_dirty": bool(status) if status is not None else None,
        "build_revision": declared,
        "source_hashes": source_hashes(),
    }
