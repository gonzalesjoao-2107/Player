"""Evidências de uso (AD-12): lê o CSV do SQL Profiler em fluxo, mascara dado pessoal e agrega por consumidor.

Só o resumo mascarado sai deste módulo. O arquivo bruto nunca é enviado ao modelo nem guardado.
"""
import csv
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

COLUMNS = ("ApplicationName", "HostName", "LoginName", "DatabaseName", "ComandoResumido", "QtdExecucoes")
DELIMITERS = (",", ";", "\t")
MAX_COMMANDS_PER_CONSUMER = 3
MAX_DISTINCT_COMMANDS = 50
MAX_COMMAND_CHARS = 200
MAX_CELL_CHARS = 5000
MAX_DATABASES_PER_APP = 20
EVIDENCE_NAME = "EVIDENCIAS.md"


class EvidenceError(Exception):
    """O código é o motivo mostrado ao Tech Lead; `detail` traz, por exemplo, as colunas que faltam."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(code)
        self.code, self.detail = code, detail


# Padrões pessoais: valem para todas as colunas. A ordem importa (CNPJ e CPF antes do telefone).
PERSONAL = (
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[EMAIL]"),
    (re.compile(r"(?<!\w)\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}(?!\w)"), "[CNPJ]"),
    (re.compile(r"(?<!\w)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\w)"), "[CPF]"),
    (re.compile(r"(?<!\w)(?:\+?55[\s-]?)?(?:\(?\d{2}\)?[\s-]?)?9?\d{4}[\s-]?\d{4}(?!\w)"), "[TELEFONE]"),
)
# Só no comando: textos entre aspas (inclusive o que ficou aberto no corte de 500 caracteres) e números.
QUOTED = re.compile(r"""[Nn]?'(?:[^']|'')*'|'[^']*$|"(?:[^"]|"")*"|"[^"]*$""")
COMMENT = re.compile(r"/\*.*?(?:\*/|$)|--[^\r\n]*", re.DOTALL)
HEX = re.compile(r"\b0[xX][0-9A-Fa-f]+\b")
NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?!\w)")


def flat(text: str) -> str:
    """Uma linha só: quebras dentro de uma célula não podem virar estrutura do Markdown nem do prompt."""
    return " ".join(text.split())


def mask_identity(text: str) -> str:
    for pattern, marker in PERSONAL:
        text = pattern.sub(marker, text)
    return text


def mask_command(text: str) -> str:
    text = COMMENT.sub("?", mask_identity(text))
    text = QUOTED.sub("?", text)
    text = HEX.sub("?", text)
    return flat(NUMBER.sub("?", text))


@dataclass
class Summary:
    rows: int = 0
    executions: int = 0
    consumers: list[dict] = field(default_factory=list)  # por aplicação, host, login e banco
    apps: list[str] = field(default_factory=list)  # nomes de aplicação, mais executadas primeiro
    omitted: int = 0  # consumidores que passaram do limite do resumo
    app_stats: dict = field(default_factory=dict)  # por aplicação: execuções e bancos, somados antes do corte


def _encoding(head: bytes) -> str:
    if head.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16"
    if head.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    if len(head) >= 2 and head[1:2] == b"\x00":  # UTF-16 sem BOM, pouco comum
        return "utf-16-le"
    return "utf-8"


def _count(value: str, line: int) -> int:
    try:
        number = int(value.strip())
    except ValueError:
        raise EvidenceError("evidence_count", str(line)) from None
    if number < 0:
        raise EvidenceError("evidence_count", str(line))
    return number


def parse(path: Path, max_consumers: int) -> Summary:
    """Lê o arquivo em fluxo (linha a linha) e devolve o resumo já mascarado."""
    with path.open("rb") as raw:
        encoding = _encoding(raw.read(4))
    totals: dict[tuple, int] = {}
    commands: dict[tuple, Counter] = {}
    apps: Counter = Counter()
    app_dbs: dict[str, list] = {}
    summary = Summary()
    try:
        with path.open("r", encoding=encoding, newline="") as handle:
            header = handle.readline()
            if not header.strip():
                raise EvidenceError("evidence_empty")
            delimiter = max(DELIMITERS, key=header.count)
            handle.seek(0)
            reader = csv.reader(handle, delimiter=delimiter)
            names = [cell.strip().lstrip("﻿").casefold() for cell in next(reader)]
            missing = [c for c in COLUMNS if c.casefold() not in names]
            if missing:
                raise EvidenceError("evidence_columns", ", ".join(missing))
            index = {c: names.index(c.casefold()) for c in COLUMNS}
            for row in reader:
                line = reader.line_num  # linha física, mesmo com quebras dentro de uma célula
                if not any(cell.strip() for cell in row):
                    continue
                row += [""] * (len(names) - len(row))
                if any(len(cell) > MAX_CELL_CHARS for cell in row):
                    raise EvidenceError("evidence_format", str(line))
                count = _count(row[index["QtdExecucoes"]], line)
                key = tuple(flat(mask_identity(row[index[c]].strip()))
                            for c in ("ApplicationName", "HostName", "LoginName", "DatabaseName"))
                command = mask_command(row[index["ComandoResumido"]].strip())[:MAX_COMMAND_CHARS]
                summary.rows += 1
                summary.executions += count
                totals[key] = totals.get(key, 0) + count
                apps[key[0]] += count
                found = app_dbs.setdefault(key[0], [])
                if key[3] and key[3] not in found and len(found) < MAX_DATABASES_PER_APP:
                    found.append(key[3])
                seen = commands.setdefault(key, Counter())
                if command and (command in seen or len(seen) < MAX_DISTINCT_COMMANDS):
                    seen[command] += count
    except UnicodeError:
        raise EvidenceError("evidence_encoding") from None
    except csv.Error:
        raise EvidenceError("evidence_format") from None
    if summary.rows == 0:
        raise EvidenceError("evidence_empty")
    ranked = sorted(totals.items(), key=lambda item: -item[1])
    summary.omitted = max(0, len(ranked) - max_consumers)
    for (app, host, login, database), count in ranked[:max_consumers]:
        top = [c for c, _ in commands[(app, host, login, database)].most_common(MAX_COMMANDS_PER_CONSUMER)]
        summary.consumers.append({"application": app, "host": host, "login": login, "database": database,
                                  "executions": count, "commands": top})
    summary.apps = [name for name, _ in apps.most_common(max_consumers) if name]
    summary.app_stats = {name: {"executions": apps[name], "databases": app_dbs[name]} for name in summary.apps}
    return summary


def render(summary: Summary) -> str:
    """Resumo em Markdown, o único texto da evidência que vai ao modelo e fica guardado."""
    lines = ["# Evidências de uso do banco (SQL Profiler)", "",
             f"Linhas lidas: {summary.rows}. Execuções: {summary.executions}. "
             f"Consumidores (aplicação, host, login e banco): {len(summary.consumers) + summary.omitted}.",
             "Valores pessoais e valores dentro dos comandos foram mascarados antes deste resumo.", ""]
    for c in summary.consumers:
        lines.append(f"- Aplicação: {c['application'] or '(sem nome)'} | Host: {c['host'] or '-'} | "
                     f"Login: {c['login'] or '-'} | Banco: {c['database'] or '-'} | Execuções: {c['executions']}")
        lines += [f"  - Comando: {command}" for command in c["commands"]]
    if summary.omitted:
        lines.append(f"- … e mais {summary.omitted} consumidores menos frequentes, fora deste resumo.")
    return "\n".join(lines) + "\n"

