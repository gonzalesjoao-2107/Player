"""Ingestão somente leitura do legado (E04-REQ-01, 02) e seleção do que vai ao modelo."""
import base64
import io
import os
import re
import shutil
import stat
import subprocess
import time
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path

MAX_ZIP_BYTES = 100 * 1024 * 1024
MAX_UNPACKED_BYTES = 300 * 1024 * 1024
MAX_ENTRIES = 20000
MAX_SELECTED_BYTES = 5 * 1024 * 1024
MAX_SELECTED_FILES = 300
MAX_FILE_BYTES = 200 * 1024
GIT_TIMEOUT = 120
IGNORED_DIRS = {".git", "bin", "obj", "packages", "node_modules", ".vs", ".idea", "dist", "build",
                "target", "__pycache__", ".venv", "venv", "TestResults"}
CONFIG_EXT = {".csproj", ".vbproj", ".sln", ".config", ".json", ".xml", ".sql", ".yml", ".yaml", ".toml",
              ".properties", ".gradle", ".md", ".txt"}
CODE_EXT = {".cs", ".vb", ".java", ".py", ".js", ".ts", ".tsx", ".php", ".rb", ".go", ".cpp", ".c", ".h",
            ".aspx", ".ascx", ".cshtml", ".razor", ".html", ".css", ".sh", ".ps1", ".bas", ".frm", ".cls"}
REPO_URL = re.compile(r"^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?/[A-Za-z0-9._~/%+-]+$")


def _force_remove(function, path, _exc) -> None:
    # No Windows os arquivos do .git são somente leitura e o rmtree comum não os remove.
    os.chmod(path, stat.S_IWRITE)
    function(path)


# .NET Framework: <TargetFrameworkVersion>v4.x</...> ou moniker sem ponto (net48), também em <TargetFrameworks>.
FRAMEWORK_TARGET = re.compile(
    r"<TargetFrameworkVersion>\s*v[1-4]\.|<TargetFrameworks?>[^<]*(?<![A-Za-z0-9.])net[1-4][0-9]{0,2}(?![0-9.])")


class IngestError(Exception):
    """O código é o motivo mostrado ao Tech Lead; nunca inclui segredo."""


def _inside(root: Path, target: Path) -> bool:
    try:
        return os.path.commonpath([root.resolve(), target.resolve()]) == str(root.resolve())
    except ValueError:  # outro disco ou caminho absoluto no Windows
        return False


def _staging(dest: Path) -> Path:
    """Pasta temporária ao lado do destino: uma ingestão que falha não destrói a fonte anterior."""
    staging = dest.with_name(dest.name + ".new")
    shutil.rmtree(staging, ignore_errors=True)
    return staging


def _promote(staging: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest, onexc=_force_remove)
    for attempt in range(6):
        try:
            staging.replace(dest)
            return
        except PermissionError:
            # No Windows, antivírus e indexador seguram a pasta por instantes logo depois da escrita.
            if attempt == 5:
                raise
            time.sleep(0.25)


def extract_zip(data: bytes, dest: Path) -> None:
    if len(data) > MAX_ZIP_BYTES:
        raise IngestError("zip_too_large")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
        infos = archive.infolist()
    except zipfile.BadZipFile as exc:
        raise IngestError("zip_corrupt") from exc
    # Os limites vêm antes de qualquer descompressão.
    if len(infos) > MAX_ENTRIES or sum(i.file_size for i in infos) > MAX_UNPACKED_BYTES:
        raise IngestError("zip_too_large")
    try:
        if archive.testzip() is not None:
            raise IngestError("zip_corrupt")
    except (zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError) as exc:
        raise IngestError("zip_corrupt") from exc
    staging = _staging(dest)
    staging.mkdir(parents=True)
    try:
        for info in infos:
            target = staging / info.filename
            # Sem caminho fora da pasta, sem link simbólico (atributo Unix 0o120000).
            if not _inside(staging, target) or (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise IngestError("zip_unsafe")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(info))
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    _promote(staging, dest)


def clone_git(url: str, branch: str, token: str | None, dest: Path) -> None:
    if not REPO_URL.match(url):
        raise IngestError("repo_url_invalid")
    staging = _staging(dest)
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1"}
    if token:
        # O token vai por variável de ambiente, nunca na URL nem nos argumentos do processo.
        basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        env.update({"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "http.extraHeader",
                    "GIT_CONFIG_VALUE_0": f"Authorization: Basic {basic}"})
    command = ["git", "-c", "core.hooksPath=", "-c", "protocol.file.allow=never", "clone", "--depth", "1",
               "--single-branch", "--no-tags"]
    if branch:
        command += ["--branch", branch]
    command += ["--", url, str(staging)]
    try:
        result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=GIT_TIMEOUT)
    except (subprocess.TimeoutExpired, OSError) as exc:
        shutil.rmtree(staging, onexc=_force_remove, ignore_errors=True)
        raise IngestError("git_unavailable") from exc
    if result.returncode != 0:
        shutil.rmtree(staging, onexc=_force_remove, ignore_errors=True)
        err = result.stderr.lower()
        if "authentication" in err or "could not read username" in err or "403" in err or "401" in err:
            raise IngestError("git_auth")
        if "not found" in err or "does not appear to be a git repository" in err or "404" in err:
            raise IngestError("git_not_found")
        if "remote branch" in err:
            raise IngestError("git_branch")
        raise IngestError("git_failed")
    shutil.rmtree(staging / ".git", onexc=_force_remove)
    _promote(staging, dest)


@dataclass
class Selection:
    files: list[tuple[str, str]] = field(default_factory=list)  # (caminho relativo, texto)
    skipped: list[str] = field(default_factory=list)
    dotnet_framework: bool = False


def _priority(path: Path) -> int:
    ext = path.suffix.lower()
    if ext in CONFIG_EXT and ext not in {".md", ".txt"}:
        return 0
    if ext in CODE_EXT:
        return 1
    return 2


def select_files(root: Path, budget_bytes: int = MAX_SELECTED_BYTES) -> Selection:
    """Escolhe texto por prioridade e registra o que ficou de fora (decisão 2 do plano)."""
    budget = min(budget_bytes, MAX_SELECTED_BYTES)
    candidates: list[tuple[int, int, str, Path]] = []
    selection = Selection()
    for current, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS)
        for name in sorted(names):
            path = Path(current) / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink() or not path.is_file():
                continue
            try:
                size = path.stat().st_size
            except OSError:
                continue
            ext = path.suffix.lower()
            if ext not in CONFIG_EXT and ext not in CODE_EXT:
                selection.skipped.append(f"{rel} (tipo ignorado)")
            elif size > MAX_FILE_BYTES:
                selection.skipped.append(f"{rel} (grande demais)")
            else:
                candidates.append((_priority(path), size, rel, path))
    candidates.sort(key=lambda c: (c[0], c[1], c[2]))
    total = 0
    for _, size, rel, path in candidates:
        if len(selection.files) >= MAX_SELECTED_FILES or total + size > budget:
            selection.skipped.append(f"{rel} (limite de contexto)")
            continue
        raw = path.read_bytes()
        if b"\0" in raw[:8192]:
            selection.skipped.append(f"{rel} (binário)")
            continue
        text = raw.decode("utf-8", errors="replace")
        selection.files.append((rel, text))
        total += size
    selection.dotnet_framework = any(
        rel.lower().endswith((".csproj", ".vbproj")) and FRAMEWORK_TARGET.search(text)
        for rel, text in selection.files
    )
    return selection
