"""Assemblage déterministe des archives d'un lot (AD-18, R2) : liste blanche, puis contrôles,
puis écriture, seulement si aucun contrôle ne refuse.

`runs-lot<N>.tar.gz` : sous `runs/<N>/`, pour chaque séance `journal.jsonl`, `system_prompt.md`,
`frozen/**`, `eval.json`, `eval-cross-*.json` ; pour chaque témoin (`**/train/<run_id>/`)
`run.json`, `frozen/**`, `eval*.json` ; plus `runs/<N>/SHA256SUMS`. `r-lot<N>.tar.gz` (si
`r_republish` et un jeu de `r_tasks` sous `data/` ou `heldout/`) : `examples.jsonl`,
`labels.jsonl`, `dataset.json`, `sources.jsonl` de chaque jeu, plus `SHA256SUMS`.

Séance d'une tâche d'images (`Rules.image_tasks`, revue 4-2, licence MNIST option B) : aucun
code publié. Dans le journal archivé, les arguments de code (`code`, `rows`, `invalid`) des
appels d'outil sont remplacés par `{redacted, sha256, length}` (le journal local reste intact) ;
`frozen/script.py` et `frozen/rules.py` sont retenus, leurs empreintes dans `withheld.json`. Si
le contrôle de recopie (`Rules.copy_check`) signale le journal ou les poids, la séance entière
n'est pas publiée (`Plan.withheld`). Les autres tâches sont archivées comme avant.
"""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import tarfile
from dataclasses import dataclass, field
from pathlib import Path

from nn_weight_writing.evaluation.schema import (
    EVAL_CROSS_PREFIX,
    EVAL_FILE,
    FROZEN_DIR,
    JOURNAL_FILE,
    RUN_FILE,
)
from nn_weight_writing.journal.reader import JournalError, read_records
from nn_weight_writing.publish.checks import (
    PublishRefusalCode,
    Rules,
    Violation,
    check_member,
    check_notice,
    check_sources,
    example_ids,
    extraction_date,
    is_linked,
    link_violation,
)

SYSTEM_PROMPT_FILE = "system_prompt.md"
SUMS_FILE = "SHA256SUMS"
# Revue 4-2 : séances d'images.
WITHHELD_FILE = "withheld.json"
CODE_FILES = ("script.py", "rules.py")
CODE_ARGUMENTS = frozenset({"code", "rows", "invalid"})
BUNDLE_EXAMPLES = "bundle/examples.jsonl"
WEIGHTS_FILE = "weights.npz"
CENTROID = "centroid"  # `baseline` du témoin centroïde (`baselines/centroid.py`)
R_FILES = ("examples.jsonl", "labels.jsonl", "dataset.json", "sources.jsonl")


def runs_archive(lot: int) -> str:
    return f"runs-lot{lot}.tar.gz"


def r_archive(lot: int) -> str:
    return f"r-lot{lot}.tar.gz"


@dataclass
class Plan:
    lot: int
    runs: dict[str, bytes] = field(default_factory=dict)
    r: dict[str, bytes] | None = None
    r_status: str = ""
    ignored: list[str] = field(default_factory=list)
    sessions: int = 0
    baselines: int = 0
    violations: list[Violation] = field(default_factory=list)
    # Séances d'images non publiées : recopie d'exemples signalée (revue 4-2).
    withheld: list[str] = field(default_factory=list)


def _session_task(journal: Path) -> str:
    """`task` du premier événement `open` ; journal illisible : lu ligne à ligne."""
    try:
        for record in read_records(journal):
            if record.get("type") == "open":
                return record.get("task") or ""
        return ""
    except JournalError, ValueError, KeyError:
        pass
    with open(journal, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if isinstance(record, dict) and record.get("type") == "open":
                task = record.get("task")
                return task if isinstance(task, str) else ""
    return ""


def _json_task(data: bytes, *keys: str) -> set[str]:
    try:
        value = json.loads(data)
    except ValueError:
        return set()
    for key in keys[:-1]:
        value = value.get(key, {}) if isinstance(value, dict) else {}
    if not isinstance(value, dict):
        return set()
    return {value.get(keys[-1]) or ""}


def _eval_tasks(data: bytes) -> set[str]:
    return _json_task(data, "target", "task") | _json_task(data, "target", "written_task")


def _dir_members(run_dir: Path, names: tuple[str, ...]) -> list[Path]:
    files = [run_dir / name for name in names if (run_dir / name).is_file()]
    files += sorted(
        p
        for p in run_dir.glob("*.json")
        if p.name == EVAL_FILE or p.name.startswith(EVAL_CROSS_PREFIX)
    )
    files += sorted(p for p in (run_dir / FROZEN_DIR).rglob("*") if p.is_file())
    return sorted(set(files))


def _digest(value: object) -> dict:
    """Empreinte d'un argument de code retiré : sha256 (UTF-8 d'une chaîne, JSON sinon)."""
    if isinstance(value, str):
        data = value.encode("utf-8", "surrogatepass")
    else:
        data = json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
    length = len(value) if isinstance(value, str | list | dict) else len(data)
    return {"redacted": True, "sha256": hashlib.sha256(data).hexdigest(), "length": length}


def _redact_arguments(arguments: object) -> object:
    if not isinstance(arguments, dict):
        return arguments
    return {k: _digest(v) if k in CODE_ARGUMENTS else v for k, v in arguments.items()}


def _redact_argument_text(text: object) -> object:
    """`arguments` d'un appel d'outil du pilote API (chaîne JSON)."""
    if not isinstance(text, str):
        return _redact_arguments(text)
    try:
        value = json.loads(text)
    except ValueError:
        return json.dumps(_digest(text), ensure_ascii=False)
    if isinstance(value, dict):
        return json.dumps(_redact_arguments(value), ensure_ascii=False)
    return json.dumps(_digest(text), ensure_ascii=False)


def _redact_exchange(value: object) -> object:
    """Appels d'outil d'un échange : `tool_calls[].arguments` (API), `tool_use.input` (Claude)."""
    if isinstance(value, list):
        return [_redact_exchange(item) for item in value]
    if not isinstance(value, dict):
        return value
    out = {k: _redact_exchange(v) for k, v in value.items()}
    if isinstance(out.get("tool_calls"), list):
        out["tool_calls"] = [
            {**c, "arguments": _redact_argument_text(c["arguments"])}
            if isinstance(c, dict) and "arguments" in c
            else c
            for c in out["tool_calls"]
        ]
    if out.get("type") == "tool_use" and "input" in out:
        out["input"] = _redact_arguments(out["input"])
    return out


def redact_journal(data: bytes) -> bytes:
    """Journal d'une séance d'images sans code ; lignes inchangées gardées octet pour octet.

    Une ligne illisible est gardée telle quelle : le contrôle `uncheckable` la refuse ensuite."""
    out = []
    for line in data.split(b"\n"):
        try:
            record = json.loads(line) if line.strip() else None
        except ValueError:
            record = None
        if not isinstance(record, dict):
            out.append(line)
            continue
        if record.get("type") == "tool_call" and "arguments" in record:
            redacted = {**record, "arguments": _redact_arguments(record["arguments"])}
            if not isinstance(record["arguments"], dict):
                redacted["arguments"] = _digest(record["arguments"])
        elif record.get("type") == "model_call" and "exchange" in record:
            redacted = {**record, "exchange": _redact_exchange(record["exchange"])}
        else:
            redacted = record
        if redacted == record:
            out.append(line)
        else:
            out.append(json.dumps(redacted, ensure_ascii=False).encode("utf-8"))
    return b"\n".join(out)


def _bundle_examples(run_dir: Path) -> list[tuple[str, object]] | None:
    path = run_dir / BUNDLE_EXAMPLES
    if not path.is_file() or is_linked(path, run_dir):
        return None
    pairs = []
    for line in path.read_text("utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            pairs.append((row.get("id"), row.get("raw")))
    return pairs


def _image_session(
    run_dir: Path, files: list[Path], name: str, rules: Rules, plan: Plan
) -> list[tuple[Path, bytes]] | None:
    """Membres publiables d'une séance d'images (chemin, octets), ou None si elle est retenue."""
    members: list[tuple[Path, bytes]] = []
    withheld: dict[str, dict] = {}
    weights: bytes | None = None
    journal = b""
    for path in files:
        relative = path.relative_to(run_dir).as_posix()
        if is_linked(path, run_dir):
            members.append((path, b""))  # refusé par `add` (lien)
            continue
        data = path.read_bytes()
        if path.parent.name == FROZEN_DIR and path.name in CODE_FILES:
            digest = hashlib.sha256(data).hexdigest()
            withheld[relative] = {"sha256": digest, "bytes": len(data)}
            continue
        if path.name == JOURNAL_FILE and path.parent == run_dir:
            data = journal = redact_journal(data)
        if path.parent.name == FROZEN_DIR and path.name == WEIGHTS_FILE:
            weights = data
        members.append((path, data))
    examples = _bundle_examples(run_dir)
    if rules.copy_check is None or examples is None:
        detail = "séance d'images : contrôle de recopie ou exemples du paquet indisponibles"
        plan.violations.append(Violation(name, PublishRefusalCode.UNCHECKABLE, detail))
        return members
    try:
        flag = rules.copy_check(journal, weights, examples)
    except (ValueError, OSError) as exc:
        detail = f"contrôle de recopie impossible ({type(exc).__name__})"
        plan.violations.append(Violation(name, PublishRefusalCode.UNCHECKABLE, detail))
        return members
    if flag:
        ids = ", ".join(str(i) for i in flag.get("example_ids", []))
        plan.withheld.append(f"{name} : recopie d'exemples ({flag.get('count')} fragments ; {ids})")
        return None
    if withheld:
        note = {
            "reason": "tâche d'images : code non publié (licence MNIST, option B)",
            "files": withheld,
        }
        text = json.dumps(note, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        members.append((run_dir / WITHHELD_FILE, text.encode("utf-8")))
    return members


def _centroid_members(run_dir: Path, files: list[Path]) -> list[tuple[Path, bytes | None]]:
    """Témoin centroïde d'une tâche d'images : ses poids sont des moyennes de quelques images
    (≈ 6 par chiffre à N = 64), donc retenus ; score, manifeste et `run.json` publiés, l'empreinte
    des poids dans `withheld.json` (revue 4-2, passe 2)."""
    members: list[tuple[Path, bytes | None]] = []
    withheld: dict[str, dict] = {}
    for path in files:
        if (
            path.parent.name == FROZEN_DIR
            and path.name == WEIGHTS_FILE
            and not is_linked(path, run_dir)
        ):
            data = path.read_bytes()
            relative = path.relative_to(run_dir).as_posix()
            withheld[relative] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
            continue
        members.append((path, None))
    if withheld:
        note = {
            "reason": "tâche d'images : poids du centroïde (moyennes d'images) non publiés",
            "files": withheld,
        }
        text = json.dumps(note, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        members.append((run_dir / WITHHELD_FILE, text.encode("utf-8")))
    return members


def collect_runs(
    root: Path, lot: int, r_tasks: frozenset[str], rules: Rules | None = None
) -> tuple[Plan, set[str]]:
    """Membres de l'archive des runs (liste blanche) et ceux qui sont des artefacts de R.

    `rules` porte les tâches d'images et le contrôle de recopie (revue 4-2) ; sans elles, rien
    ne change pour les autres tâches."""
    lot_dir = Path(root) / "runs" / str(lot)
    if not lot_dir.is_dir():
        raise FileNotFoundError(f"{lot_dir} : dossier du lot introuvable")
    plan = Plan(lot)
    r_members: set[str] = set()
    prefix = f"runs/{lot}/"
    image_tasks = rules.image_tasks if rules is not None else frozenset()

    def add(files: list[tuple[Path, bytes | None]], is_r: bool) -> None:
        for path, given in files:
            name = prefix + path.relative_to(lot_dir).as_posix()
            if path.exists() and is_linked(path, lot_dir):  # un lien pourrait viser `.env`
                plan.violations.append(link_violation(name))
                plan.runs[name] = b""
                continue
            data = path.read_bytes() if given is None else given
            plan.runs[name] = data
            if is_r or (path.name.startswith("eval") and _eval_tasks(data) & r_tasks):
                r_members.add(name)

    seen: set[str] = set()
    for run_dir in sorted(p for p in lot_dir.iterdir() if (p / JOURNAL_FILE).is_file()):
        plan.sessions += 1
        task = _session_task(run_dir / JOURNAL_FILE)
        files = _dir_members(run_dir, (JOURNAL_FILE, SYSTEM_PROMPT_FILE))
        if task in image_tasks:
            seen.update(prefix + p.relative_to(lot_dir).as_posix() for p in files)
            name = prefix + run_dir.relative_to(lot_dir).as_posix()
            members = _image_session(run_dir, files, name, rules, plan)
            if members is not None:
                add(list(members), task in r_tasks)
            continue
        add([(p, None) for p in files], task in r_tasks)
    for run_dir in sorted(p.parent for p in lot_dir.glob(f"**/train/*/{RUN_FILE}")):
        plan.baselines += 1
        record = (run_dir / RUN_FILE).read_bytes()
        tasks = _json_task(record, "task")
        files = _dir_members(run_dir, (RUN_FILE,))
        if tasks & image_tasks and _json_task(record, "baseline") == {CENTROID}:
            seen.update(prefix + p.relative_to(lot_dir).as_posix() for p in files)
            add(_centroid_members(run_dir, files), bool(tasks & r_tasks))
            continue
        add([(p, None) for p in files], bool(tasks & r_tasks))
    plan.ignored = sorted(
        prefix + p.relative_to(lot_dir).as_posix()
        for p in lot_dir.rglob("*")
        if p.is_file()
        and prefix + p.relative_to(lot_dir).as_posix() not in plan.runs
        and prefix + p.relative_to(lot_dir).as_posix() not in seen
    )
    return plan, r_members


def _r_datasets(root: Path, r_tasks: frozenset[str]) -> list[tuple[str, Path]]:
    found = []
    for task in sorted(r_tasks):
        for base in ("data", "heldout"):
            directory = Path(root) / base / task
            if directory.is_dir():
                found += [
                    (f"{base}/{task}/{d.name}", d)
                    for d in sorted(directory.iterdir())
                    if d.is_dir()
                ]
    return found


def plan(
    root: Path,
    lot: int,
    out: Path,
    rules: Rules,
    notice_path: Path,
) -> Plan:
    """Toutes les listes et tous les contrôles, sans aucune écriture."""
    root = Path(root)
    result, r_members = collect_runs(root, lot, rules.r_tasks, rules)
    found = result.violations
    if rules.reserved is None:
        found.append(Violation("heldout/", PublishRefusalCode.NO_HELDOUT, "aucun jeu réservé"))
    for name, data in sorted(result.runs.items()):
        found += check_member(name, data, rules)
    if not rules.r_republish:
        found += [
            Violation(name, PublishRefusalCode.R_WITHOUT_REPUBLISH, "artefact de R")
            for name in sorted(r_members)
        ]
    datasets = _r_datasets(root, rules.r_tasks)
    if not rules.r_republish:
        result.r_status = "non construite : r_republish n'est pas true"
    elif not datasets:
        result.r_status = "non construite : aucun jeu de r_tasks sous data/ ni heldout/"
    else:
        result.r, dates = {}, []
        for label, directory in datasets:
            for name in R_FILES:
                if is_linked(directory / name, Path(root)):
                    found.append(link_violation(f"{label}/{name}"))
                elif (directory / name).is_file():
                    result.r[f"{label}/{name}"] = (directory / name).read_bytes()
            examples = result.r.get(f"{label}/examples.jsonl")
            ids = None
            if examples is not None:
                ids = example_ids(examples)
            found += check_sources(
                f"{label}/sources.jsonl", result.r.get(f"{label}/sources.jsonl"), ids
            )
            meta = result.r.get(f"{label}/dataset.json")
            dates.append(
                (f"{label}/dataset.json", extraction_date(json.loads(meta)) if meta else None)
            )
        for name, data in sorted(result.r.items()):
            found += check_member(name, data, rules, reserved=False, strict=True)
        notice = notice_path.read_text("utf-8") if notice_path.is_file() else None
        found += check_notice(str(notice_path), notice, dates)
        result.r_status = f"construite ({len(datasets)} jeux)"
    out = Path(out)
    for name in (runs_archive(lot), r_archive(lot), SUMS_FILE):
        if (out / name).exists():
            found.append(
                Violation(str(out / name), PublishRefusalCode.OUTPUT_EXISTS, "existe déjà")
            )
    return result


def with_sums(members: dict[str, bytes], sums_name: str) -> dict[str, bytes]:
    lines = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(members.items())
    )
    return {**members, sums_name: lines.encode("utf-8")}


def tar_gz(members: dict[str, bytes]) -> bytes:
    """Archive reproductible : membres triés, `mtime = 0`, uid et gid nuls, mode 0644."""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for name in sorted(members):
            data = members[name]
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mtime = 0
            info.mode = 0o644
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            tar.addfile(info, io.BytesIO(data))
    packed = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=packed, mtime=0) as handle:
        handle.write(raw.getvalue())
    return packed.getvalue()


def write(result: Plan, out: Path) -> list[Path]:
    """Écrit les archives et `<out>/SHA256SUMS` ; à n'appeler que sans violation."""
    if result.violations:
        raise ValueError("publication refusée : rien n'est écrit")
    archives = {
        runs_archive(result.lot): tar_gz(with_sums(result.runs, f"runs/{result.lot}/{SUMS_FILE}"))
    }
    if result.r is not None:
        archives[r_archive(result.lot)] = tar_gz(with_sums(result.r, SUMS_FILE))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, data in sorted(archives.items()):
        with open(out / name, "xb") as handle:
            handle.write(data)
        written.append(out / name)
    sums = "".join(f"{hashlib.sha256(d).hexdigest()}  {n}\n" for n, d in sorted(archives.items()))
    with open(out / SUMS_FILE, "xb") as handle:
        handle.write(sums.encode("utf-8"))
    return [*written, out / SUMS_FILE]
