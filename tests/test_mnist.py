"""Story 4-2 : jeux MNIST, codec `mnist.pixels@1`, images montrées par les deux pilotes sans
pixel au journal (option B), jeu vide, évaluation, centroïde et C reproductibles.

Aucun téléchargement : une petite fixture IDX synthétique tient lieu de MNIST (barre horizontale
dont la hauteur code le chiffre, bruit en bas de l'image).
"""

from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
import struct
import zlib
from pathlib import Path

import numpy as np
import pytest
from conftest import claude_model, fake_model, read_journal, scenario

from nn_weight_writing.datasets import mnist as mnist_data
from nn_weight_writing.providers.fake import FakeProvider, reply
from nn_weight_writing.providers.types import ImagePart
from nn_weight_writing.sandbox.audit import audit
from nn_weight_writing.session import prompt
from nn_weight_writing.session.tools import TOOLS, catalogue
from nn_weight_writing.tasks.mnist import TASK as MNIST
from nn_weight_writing.tasks.mnist import images
from nn_weight_writing.tasks.registry import get_task

N_TRAIN, N_TEST = 120, 30
PNG_B64_PREFIX = base64.b64encode(b"\x89PNG\r\n\x1a\n").decode()[:10]


# --- fixture IDX ----------------------------------------------------------------------------


def _idx(array: np.ndarray) -> bytes:
    header = b"\x00\x00\x08" + bytes([array.ndim])
    header += b"".join(int(d).to_bytes(4, "big") for d in array.shape)
    return gzip.compress(header + array.astype(np.uint8).tobytes(), mtime=0)


def _synthetic(n: int, offset: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    labels = ((np.arange(n) + offset) % 10).astype(np.uint8)
    pixels = np.zeros((n, 28, 28), dtype=np.uint8)
    for i, k in enumerate(labels):
        pixels[i, 2 + 2 * k : 4 + 2 * k, 4:24] = 150 + int(rng.integers(0, 100))
        pixels[i, 24:28, :] = rng.integers(0, 60, size=(4, 28))
    return pixels, labels


def write_fixture(cache: Path) -> dict[str, str]:
    """Les quatre fichiers IDX synthétiques ; renvoie leurs sha256."""
    cache.mkdir(parents=True, exist_ok=True)
    train_x, train_y = _synthetic(N_TRAIN, 0, 1)
    test_x, test_y = _synthetic(N_TEST, 3, 2)
    payloads = {
        "train-images-idx3-ubyte.gz": _idx(train_x),
        "train-labels-idx1-ubyte.gz": _idx(train_y),
        "t10k-images-idx3-ubyte.gz": _idx(test_x),
        "t10k-labels-idx1-ubyte.gz": _idx(test_y),
    }
    for name, data in payloads.items():
        (cache / name).write_bytes(data)
    return {name: hashlib.sha256(data).hexdigest() for name, data in payloads.items()}


@pytest.fixture
def mnist_root(tmp_path):
    cache = tmp_path / "cache"
    sums = write_fixture(cache)
    root = tmp_path / "root"
    mnist_data.generate(seed=5, root=root, cache_dir=cache, checksums=sums)
    return root


def _lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text("utf-8").splitlines() if x.strip()]


def decode_png(data: bytes) -> np.ndarray:
    """Décodeur minimal (gris 8 bits, filtre 0) : vérifie signature, CRC et dimensions."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, chunks = 8, {}
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind, body = data[pos + 4 : pos + 8], data[pos + 8 : pos + 8 + length]
        (crc,) = struct.unpack(">I", data[pos + 8 + length : pos + 12 + length])
        assert crc == zlib.crc32(kind + body) & 0xFFFFFFFF
        chunks[kind] = chunks.get(kind, b"") + body
        pos += 12 + length
    width, height, depth, color = struct.unpack(">IIBB", chunks[b"IHDR"][:10])
    assert (depth, color) == (8, 0)
    raw = zlib.decompress(chunks[b"IDAT"])
    rows = [raw[r * (width + 1) : (r + 1) * (width + 1)] for r in range(height)]
    assert all(row[0] == 0 for row in rows)
    return np.array([list(row[1:]) for row in rows], dtype=np.uint8)


# --- datagen ----------------------------------------------------------------------------------


def test_datagen_files_split_and_no_labels_in_session(mnist_root):
    data, held = mnist_root / "data" / "mnist", mnist_root / "heldout" / "mnist"
    assert sorted(p.name for p in (data / "train").iterdir()) == [
        "dataset.json",
        "examples.jsonl",
        "labels.jsonl",
    ]
    for name in ("session", "noexamples"):
        assert sorted(p.name for p in (data / name).iterdir()) == ["dataset.json", "examples.jsonl"]
    train = _lines(data / "train" / "examples.jsonl")
    session = _lines(data / "session" / "examples.jsonl")
    assert len(train) == N_TRAIN and len(session) == mnist_data.N_SESSION == 100
    assert (data / "noexamples" / "examples.jsonl").read_bytes() == b""
    assert all(set(r) == {"id", "raw"} for r in session)
    assert {r["id"] for r in session} < {r["id"] for r in train}
    assert all(r["id"].startswith("mnist:train:") and len(r["raw"]) == 784 for r in session)
    # Ordre d'entraînement tiré par la graine, toutes les images une fois.
    assert sorted(int(r["id"].split(":")[2]) for r in train) == list(range(N_TRAIN))
    assert [r["id"] for r in train] != [f"mnist:train:{i}" for i in range(N_TRAIN)]
    labels = _lines(data / "train" / "labels.jsonl")
    assert labels[0] == {
        "id": train[0]["id"],
        "label": labels[0]["label"],
        "type_id": labels[0]["label"],
    }
    assert {lab["label"] for lab in labels} == {str(d) for d in range(10)}
    # Le réservé (test) est hors de data/ : aucun identifiant de test sous data/.
    evals = _lines(held / "eval" / "examples.jsonl")
    assert [r["id"] for r in evals] == [f"mnist:test:{i}" for i in range(N_TEST)]
    assert len(_lines(held / "eval" / "labels.jsonl")) == N_TEST
    for path in data.rglob("*"):
        if path.is_file():
            assert "mnist:test:" not in path.read_text("utf-8")
    meta = json.loads((data / "session" / "dataset.json").read_text("utf-8"))
    assert meta["n"] == 100 and meta["composition"]["labels"] is False
    assert meta["composition"]["task"] == "mnist"


def test_datagen_is_reproducible_by_seed(tmp_path, mnist_root):
    sums = write_fixture(tmp_path / "cache2")
    again, other = tmp_path / "again", tmp_path / "other"
    mnist_data.generate(seed=5, root=again, cache_dir=tmp_path / "cache2", checksums=sums)
    mnist_data.generate(seed=6, root=other, cache_dir=tmp_path / "cache2", checksums=sums)
    for rel in ("data/mnist/train", "data/mnist/session", "heldout/mnist/eval"):
        a = (mnist_root / rel / "examples.jsonl").read_bytes()
        assert (again / rel / "examples.jsonl").read_bytes() == a
    session = "data/mnist/session/examples.jsonl"
    assert (other / session).read_bytes() != (mnist_root / session).read_bytes()
    with pytest.raises(FileExistsError):
        mnist_data.generate(seed=5, root=again, cache_dir=tmp_path / "cache2", checksums=sums)


def test_fetch_downloads_missing_files_and_checks_sha256(tmp_path):
    source = tmp_path / "source"
    sums = write_fixture(source)
    cache = tmp_path / "cache"
    urls = []

    def download(url: str, target: Path) -> None:
        urls.append(url)
        target.write_bytes((source / url.rsplit("/", 1)[1]).read_bytes())

    paths = mnist_data.fetch(cache, checksums=sums, download=download)
    assert urls == [mnist_data.MIRROR + name for name in sums]
    assert sorted(p.name for p in cache.iterdir()) == sorted(sums)
    assert set(paths) == set(sums)
    mnist_data.fetch(cache, checksums=sums, download=download)
    assert len(urls) == 4  # cache présent : aucun nouveau téléchargement
    bad = {**sums, "train-labels-idx1-ubyte.gz": "0" * 64}
    with pytest.raises(ValueError, match="train-labels-idx1-ubyte.gz : sha256"):
        mnist_data.fetch(cache, checksums=bad, download=download)
    assert not (cache / "train-labels-idx1-ubyte.gz").exists()


def test_hard_coded_mirror_and_checksums():
    assert mnist_data.MIRROR == "https://ossci-datasets.s3.amazonaws.com/mnist/"
    assert mnist_data.FILES == {
        "train-images-idx3-ubyte.gz": (
            "440fcabf73cc546fa21475e81ea370265605f56be210a4024d2ca8f203523609"
        ),
        "train-labels-idx1-ubyte.gz": (
            "3552534a0a558bbed6aed32b30c495cca23d567ec52cac8be1a0730e8010255c"
        ),
        "t10k-images-idx3-ubyte.gz": (
            "8d422c7b0a1c1c79245a5bcf07fe86e33eeafee792b84584aec276f5a2dbc4e6"
        ),
        "t10k-labels-idx1-ubyte.gz": (
            "f7ae60f92e00ec6debd23a6088c31dbd2371eca3ffa0defaefb259924204aec6"
        ),
    }
    assert mnist_data.DEFAULT_CACHE.parts[-3:] == (".cache", "nn-weight-writing", "mnist")


def test_cli_datagen_mnist_refuses_sizes_and_bad_cache(tmp_path, capsys):
    from nn_weight_writing.cli import main

    root = str(tmp_path / "root")
    assert main(["datagen", "mnist", "--seed", "1", "--root", root, "--n", "5"]) == 2
    cache = tmp_path / "cache"
    write_fixture(cache)  # empreintes de la fixture ≠ celles de MNIST codées en dur
    code = main(["datagen", "mnist", "--seed", "1", "--root", root, "--cache", str(cache)])
    assert code == 1
    assert "sha256" in capsys.readouterr().err
    assert not (tmp_path / "root" / "data").exists()


def test_read_idx_refuses_bad_header(tmp_path):
    path = tmp_path / "bad.gz"
    path.write_bytes(gzip.compress(b"\x00\x00\x09\x01\x00\x00\x00\x01\x00"))
    with pytest.raises(ValueError, match="en-tête"):
        mnist_data.read_idx(path)
    path.write_bytes(gzip.compress(b"\x00\x00\x08\x01\x00\x00\x00\x03\x00"))
    with pytest.raises(ValueError, match="taille"):
        mnist_data.read_idx(path)


# --- codec, registre, images -------------------------------------------------------------------


def test_codec_encode_decode_and_registry():
    spec = get_task("mnist")
    assert spec.codec is MNIST and MNIST.encoder_id == "mnist.pixels@1"
    assert spec.session_datasets == ("session", "noexamples")
    assert spec.empty_datasets == ("noexamples",)
    assert [v["id"] for v in spec.vocabulary] == [str(d) for d in range(10)]
    raw = [0] * 784
    raw[0], raw[783] = 255, 51
    x = MNIST.encode(raw)
    assert x.dtype == np.float32 and x.shape == (784,)
    assert (x[0], x[783], x[1]) == (1.0, np.float32(51) / np.float32(255), 0.0)
    for bad in ([0] * 783, [0] * 783 + [256], [0] * 783 + [-1], [0] * 783 + [1.0], "x"):
        with pytest.raises(ValueError):
            MNIST.encode(bad)
    with pytest.raises(ValueError):
        MNIST.encode([0] * 783 + [True])
    outputs = np.zeros(10, dtype=np.float32)
    outputs[[3, 7]] = 2.0
    assert MNIST.decode(outputs) == "3"  # égalité : le premier
    with pytest.raises(ValueError):
        MNIST.decode(np.zeros(9))


def test_sheets_are_png_of_ten_scaled_examples():
    rng = np.random.default_rng(0)
    pics = [rng.integers(0, 256, size=(28, 28), dtype=np.uint8) for _ in range(13)]
    raws = [p.reshape(-1).tolist() for p in pics]
    sheets = MNIST.sheets(raws)
    assert len(sheets) == 2
    first, last = decode_png(sheets[0]), decode_png(sheets[1])
    assert first.shape == (112, 10 * 112 + 9 * 4) and last.shape == (112, 3 * 112 + 2 * 4)
    assert (first[:4, :4] == pics[0][0, 0]).all() and (first[-1, 111] == pics[0][27, 27])
    start = 3 * (112 + 4)
    assert (first[:, start : start + 112] == np.kron(pics[3], np.ones((4, 4)))).all()
    assert (first[:, 112:116] == images.GAP_LEVEL).all()
    assert (last[:, 2 * 116 : 2 * 116 + 112] == np.kron(pics[12], np.ones((4, 4)))).all()
    assert MNIST.sheets([]) == []
    with pytest.raises(ValueError):
        images.png_gray(np.zeros((0, 3), dtype=np.uint8))


# --- catalogue et prompt -----------------------------------------------------------------------


def test_catalogue_adds_show_examples_only_for_images():
    for method in ("A-literal", "A-program", "B"):
        plain = catalogue(method)
        assert "show_examples" not in [t.name for t in plain]
        shown = catalogue(method, images=True)
        assert shown[0].name == "show_examples" and shown[1:] == plain
        assert shown[0].input_schema["properties"] == {}
        with_prediction = catalogue(method, prediction=True, images=True)
        assert with_prediction[1:] == catalogue(method, prediction=True)
    assert "show_examples" not in [t.name for t in TOOLS]


def test_lot1_service_still_refuses_show_examples(make_service):
    service = make_service("B")
    assert service.shows_images is False
    assert service.call("show_examples")["refused"] == "unknown_tool"


def test_task_message_lists_references_not_pixels(mnist_root, tmp_path):
    from nn_weight_writing.tasks.io import materialize_bundle

    bundle = materialize_bundle(
        mnist_root / "data" / "mnist" / "session" / "examples.jsonl",
        tmp_path / "bundle",
        task="mnist",
        description=MNIST.description,
        encoder=MNIST.encoder_id,
        vocabulary=MNIST.vocabulary,
    )
    text = prompt.task_message(bundle, images=True)
    assert "show_examples" in text and '"raw"' not in text and "[" not in text.split("##")[-1]
    assert all(e.id in text for e in bundle.examples)
    # Sans `images`, le message d'avant 4-2 (exemples en JSON) : inchangé pour le lot 1.
    assert '"raw"' in prompt.task_message(bundle)
    assert "interdit" in MNIST.description and "gabarits" in MNIST.description


# --- séances : images au modèle, références au journal ---------------------------------------


RULES = "def predict(raw):\n    return '1' if sum(raw[:392]) > sum(raw[392:]) else '7'\n"


def _walk_lists(value, found):
    if isinstance(value, list):
        if len(value) >= 784:
            found.append(len(value))
        for item in value:
            _walk_lists(item, found)
    elif isinstance(value, dict):
        for item in value.values():
            _walk_lists(item, found)


def assert_no_pixels(run_dir: Path, session_rows: list[dict]) -> list[dict]:
    """Aucun tableau de 784 valeurs, aucun PNG encodé, aucune ligne d'image dans le journal."""
    text = (run_dir / "journal.jsonl").read_text("utf-8")
    assert PNG_B64_PREFIX not in text and "data_b64" not in text and "base64" not in text
    records = read_journal(run_dir)
    found: list[int] = []
    for record in records:
        _walk_lists(record, found)
    assert found == []
    for row in session_rows[:5]:
        inked = next(r for r in range(28) if any(row["raw"][r * 28 : r * 28 + 28]))
        line = json.dumps(row["raw"][inked * 28 : inked * 28 + 28])
        assert line not in text and line.replace(" ", "") not in text
    return records


def _mnist_kwargs(root: Path, dataset: str = "session") -> dict:
    return {
        "task": get_task("mnist"),
        "dataset": dataset,
        "examples": root / "data" / "mnist" / dataset / "examples.jsonl",
        "lot": 2,
    }


def test_api_session_sends_images_and_journals_references(session_env, mnist_root):
    provider = FakeProvider(
        [
            reply(calls=[("show_examples", {}), ("submit_rules", {"code": RULES})]),
            reply(calls=[("run_on_examples", {}), ("freeze", {})]),
        ]
    )
    outcome = session_env.run(
        fake_model(), method="B", provider=provider, **_mnist_kwargs(mnist_root)
    )
    assert outcome.reason == "frozen"
    session_rows = _lines(mnist_root / "data" / "mnist" / "session" / "examples.jsonl")
    # Le modèle a reçu 10 planches PNG décodables, dans le résultat de show_examples.
    first = provider.requests[0]
    assert [t.name for t in first.tools] == [t.name for t in catalogue("B", images=True)]
    assert '"raw"' not in first.messages[0].text
    tool_message = provider.requests[1].messages[2]
    assert tool_message.role == "tool" and tool_message.tool_call_id == "call_0"
    pngs = [p for p in tool_message.content if isinstance(p, ImagePart)]
    assert len(pngs) == 10 and {p.media_type for p in pngs} == {"image/png"}
    sheet = decode_png(base64.b64decode(pngs[0].data_b64))
    pic = np.array(session_rows[0]["raw"], dtype=np.uint8).reshape(28, 28)
    assert (sheet[:, :112] == np.kron(pic, np.ones((4, 4)))).all()
    records = assert_no_pixels(outcome.run_dir, session_rows)
    shown = next(r for r in records if r["type"] == "tool_call" and r["tool"] == "show_examples")
    assert shown["result"]["sheets"] == 10
    assert shown["result"]["examples"][:2] == [
        {"id": session_rows[0]["id"], "sheet": 1, "position": 1},
        {"id": session_rows[1]["id"], "sheet": 1, "position": 2},
    ]
    assert shown["result"]["examples"][-1] == {
        "id": session_rows[-1]["id"],
        "sheet": 10,
        "position": 10,
    }
    sent = next(r for r in records if r["type"] == "model_call" and r["exchange"]["turn"] == 2)
    parts = sent["exchange"]["sent"][0]["content"]
    assert parts[1:] == [{"type": "image", "media_type": "image/png"}] * 10
    passes = [r for r in records if r["type"] == "pass"]
    assert passes[0]["valid"] is True and len(passes[0]["outputs"]) == 100
    assert set(passes[0]["outputs"][0]) == {"id", "label"}
    assert all("score" not in json.dumps(p) and "accuracy" not in json.dumps(p) for p in passes)


def test_claude_code_session_sends_images_and_journals_references(
    session_env, mnist_root, monkeypatch
):
    results = session_env.tmp / "results.jsonl"
    monkeypatch.setenv("NNWW_FAKE_CLAUDE_RESULTS", str(results))
    calls = [["show_examples", {}], ["submit_rules", {"code": RULES}]]
    capture = scenario(
        monkeypatch,
        session_env.tmp,
        {
            "turns": [
                {"usage": {"input_tokens": 10, "output_tokens": 5}, "calls": calls},
                {"calls": [["run_on_examples", {}], ["freeze", {}]]},
            ]
        },
    )
    outcome = session_env.run(claude_model(), method="B", **_mnist_kwargs(mnist_root))
    assert outcome.reason == "frozen", outcome.detail
    claude = json.loads(capture.read_text("utf-8"))
    tools = [(t["name"], t["description"], t["input_schema"]) for t in claude["tools"]]
    assert tools == [(t.name, t.description, t.input_schema) for t in catalogue("B", images=True)]
    shown = _lines(results)[0]
    assert shown["tool"] == "show_examples"
    assert [mime for mime, _ in shown["images"]] == ["image/png"] * 10
    assert decode_png(base64.b64decode(shown["pngs"][9])).shape == (112, 1156)
    assert json.loads(shown["text"])["sheets"] == 10
    assert '"raw"' not in claude["stdin"]
    session_rows = _lines(mnist_root / "data" / "mnist" / "session" / "examples.jsonl")
    assert_no_pixels(outcome.run_dir, session_rows)


def test_prompt_and_catalogue_identical_across_drivers_for_mnist(
    session_env, mnist_root, monkeypatch
):
    provider = FakeProvider([reply("fin")])
    session_env.run(fake_model(), method="B", provider=provider, **_mnist_kwargs(mnist_root))
    request = provider.requests[0]
    capture = scenario(monkeypatch, session_env.tmp, {"result": {"result": "fin"}})
    session_env.run(claude_model(), method="B", **_mnist_kwargs(mnist_root))
    claude = json.loads(capture.read_text("utf-8"))
    assert claude["system_prompt"] == request.system == prompt.system_prompt("B", 20)
    assert claude["stdin"] == request.messages[0].text
    assert [(t["name"], t["description"], t["input_schema"]) for t in claude["tools"]] == [
        (t.name, t.description, t.input_schema) for t in request.tools
    ]


def test_noexamples_show_examples_returns_empty_list(session_env, mnist_root):
    provider = FakeProvider(
        [
            reply(calls=[("show_examples", {}), ("submit_rules", {"code": RULES})]),
            reply(calls=[("run_on_examples", {}), ("freeze", {})]),
        ]
    )
    outcome = session_env.run(
        fake_model(), method="B", provider=provider, **_mnist_kwargs(mnist_root, "noexamples")
    )
    assert outcome.reason == "frozen"
    assert "Aucun exemple dans cette séance." in provider.requests[0].messages[0].text
    tool_message = provider.requests[1].messages[2]
    assert not [p for p in tool_message.content if isinstance(p, ImagePart)]
    records = read_journal(outcome.run_dir)
    shown = next(r for r in records if r["type"] == "tool_call" and r["tool"] == "show_examples")
    assert shown["result"] == {"examples": [], "sheets": 0}
    passes = [r for r in records if r["type"] == "pass"]
    assert (passes[0]["valid"], passes[0]["outputs"]) == (True, [])
    assert not [r for r in records if r["type"] == "refusal"]


def test_noexamples_a_program_freezes_without_examples(session_env, mnist_root):
    manifest = {
        "encoder": "mnist.pixels@1",
        "layers": [
            {"type": "dense", "in": 784, "out": 32, "activation": "relu"},
            {"type": "dense", "in": 32, "out": 32, "activation": "relu"},
            {"type": "dense", "in": 32, "out": 10, "activation": "identity"},
        ],
    }
    script = (
        "import numpy as np\n"
        "def build():\n"
        "    sizes = [(784, 32), (32, 32), (32, 10)]\n"
        "    out = {}\n"
        "    for i, (a, b) in enumerate(sizes):\n"
        "        out[f'L{i}.W'] = np.zeros((a, b))\n"
        "        out[f'L{i}.b'] = np.zeros(b)\n"
        "    return out\n"
    )
    units = [[layer, u] for layer in (0, 1) for u in range(32)]
    blocks = [{"rule": "vide", "types": ["0"], "units": units}]
    provider = FakeProvider(
        [
            reply(calls=[("declare_network", {"manifest": manifest})]),
            reply(calls=[("submit_script", {"code": script})]),
            reply(calls=[("freeze", {"blocks": blocks})]),
        ]
    )
    outcome = session_env.run(
        fake_model(),
        method="A-program",
        provider=provider,
        size_target=10_000,
        **_mnist_kwargs(mnist_root, "noexamples"),
    )
    assert outcome.reason == "frozen"
    freeze = next(r for r in read_journal(outcome.run_dir) if r["type"] == "freeze")
    assert freeze["valid"] is True and freeze["size_nominal"] == 26_506


# --- audit des pixels recopiés --------------------------------------------------------------


def test_audit_flags_copied_pixels_without_values():
    rng = np.random.default_rng(4)
    examples = [(f"mnist:train:{i}", rng.integers(0, 256, size=784).tolist()) for i in range(3)]
    raw = examples[1][1]
    fragment = raw[100:114]
    flags = audit(f"T = {fragment}\n", examples)
    pixel = [f for f in flags if f["kind"] == "pixel_overlap"]
    assert pixel == [{"kind": "pixel_overlap", "count": 3, "example_ids": ["mnist:train:1"]}]
    scaled = [round(v / 255, 4) for v in fragment]
    assert [f["kind"] for f in audit(f"T = {scaled}\n", examples)] == ["pixel_overlap"]
    column = [raw[r * 28 + 10] for r in range(28)]
    assert [f["kind"] for f in audit(f"T = {column}\n", examples)] == ["pixel_overlap"]
    assert audit(f"T = {[0] * 20}\n", examples) == []
    assert audit("T = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]\n", examples) == []
    assert audit("T = [255] * 12\n", examples) == []


def test_audit_pixel_overlap_resists_simple_evasions():
    """Revue 4-2 : tranches, constantes, texte, hexadécimal, base64 et bytes sont lus."""
    rng = np.random.default_rng(4)
    examples = [(f"mnist:train:{i}", rng.integers(0, 256, size=784).tolist()) for i in range(3)]
    fragment = examples[2][1][300:324]

    def kinds(code: str) -> list[str]:
        return [f["kind"] for f in audit(code, examples)]

    evasions = [
        f"A = {fragment[:11]}\nB = {fragment[11:]}\n",
        "\n".join(f"v{i} = {v}" for i, v in enumerate(fragment)) + "\n",
        f"T = '{' '.join(map(str, fragment))}'\n",
        f"T = '{bytes(fragment).hex()}'\n",
        f"T = '{base64.b64encode(bytes(fragment)).decode()}'\n",
        f"T = {bytes(fragment)!r}\n",
    ]
    for code in evasions:
        assert kinds(code) == ["pixel_overlap"], code
    flagged = audit(evasions[3], examples)[0]
    assert flagged["example_ids"] == ["mnist:train:2"] and "samples" not in flagged
    clean = (
        "import numpy as np\n"
        "def build():\n"
        "    W = np.zeros((784, 32))\n"
        "    W[100:124, 0] = 0.5\n"
        "    return {'L0.W': W, 'L0.b': np.zeros(32), 'note': 'deadbeef' * 4}\n"
    )
    assert audit(clean, examples) == []


def test_empty_bundle_only_for_declared_empty_datasets(mnist_root, tmp_path):
    """Revue 4-2 : le jeu vide n'est admis que pour `empty_datasets` de la tâche."""
    from nn_weight_writing.tasks.io import BundleError, materialize_bundle, read_bundle

    spec = get_task("mnist")
    assert spec.empty_datasets == ("noexamples",)
    assert all(not get_task(n).empty_datasets for n in ("parity", "legal_s"))
    empty = mnist_root / "data" / "mnist" / "noexamples" / "examples.jsonl"
    kwargs = {
        "task": "mnist",
        "description": spec.description,
        "encoder": spec.codec.encoder_id,
        "vocabulary": list(spec.vocabulary),
    }
    with pytest.raises(BundleError, match="aucun exemple"):
        materialize_bundle(empty, tmp_path / "a", **kwargs)
    bundle = materialize_bundle(empty, tmp_path / "b", allow_empty=True, **kwargs)
    assert bundle.examples == ()
    with pytest.raises(BundleError, match="aucun exemple"):
        read_bundle(tmp_path / "b")
    assert read_bundle(tmp_path / "b", allow_empty=True).examples == ()


# --- évaluation, centroïde, C ------------------------------------------------------------------


def handmade_network() -> tuple[dict, dict[str, np.ndarray]]:
    """784 → 32 → 32 → 10 écrit à la main : une unité par hauteur de barre de la fixture."""
    w0 = np.zeros((784, 32), dtype=np.float32)
    for k in range(10):
        mask = np.zeros((28, 28), dtype=np.float32)
        mask[2 + 2 * k : 4 + 2 * k, 4:24] = 1 / 40
        w0[:, k] = mask.reshape(-1)
    w2 = np.zeros((32, 10), dtype=np.float32)
    w2[np.arange(10), np.arange(10)] = 1.0
    weights = {
        "L0.W": w0,
        "L0.b": np.zeros(32, dtype=np.float32),
        "L1.W": np.eye(32, dtype=np.float32),
        "L1.b": np.zeros(32, dtype=np.float32),
        "L2.W": w2,
        "L2.b": np.zeros(10, dtype=np.float32),
    }
    manifest = {
        "encoder": "mnist.pixels@1",
        "layers": [
            {"type": "dense", "in": 784, "out": 32, "activation": "relu"},
            {"type": "dense", "in": 32, "out": 32, "activation": "relu"},
            {"type": "dense", "in": 32, "out": 10, "activation": "identity"},
        ],
    }
    return manifest, weights


def _accuracy(run_dir: Path) -> dict:
    return json.loads((run_dir / "eval.json").read_text("utf-8"))["metrics"]["accuracy"]


def test_handmade_network_evaluated_on_heldout_eval(mnist_root, tmp_path):
    from nn_weight_writing.baselines.common import freeze_run
    from nn_weight_writing.evaluation.verify import evaluate

    manifest, weights = handmade_network()
    run_dir = tmp_path / "runs" / "2" / "train" / "mnist-handmade-n0-s0"
    freeze_run(run_dir, manifest, weights, baseline="handmade", n=0, seed=0, task="mnist")
    evaluate(run_dir, mnist_root / "heldout")
    record = json.loads((run_dir / "eval.json").read_text("utf-8"))
    assert record["target"]["task"] == "mnist" and record["target"]["dataset"] == "eval"
    assert _accuracy(run_dir) == {"correct": N_TEST, "n": N_TEST}
    # Un réseau qui répond toujours « 0 » : exactitude exacte de la fixture (3 sur 30).
    zero = {k: np.zeros_like(v) for k, v in weights.items()}
    zero["L2.b"][0] = 1.0
    other = tmp_path / "runs" / "2" / "train" / "mnist-handmade-n0-s1"
    freeze_run(other, manifest, zero, baseline="handmade", n=0, seed=1, task="mnist")
    evaluate(other, mnist_root / "heldout")
    assert _accuracy(other) == {"correct": 3, "n": N_TEST}


def test_handmade_network_same_measure_as_c_code(mnist_root, tmp_path):
    pytest.importorskip("torch")
    from nn_weight_writing.baselines import curve
    from nn_weight_writing.baselines.common import freeze_run
    from nn_weight_writing.evaluation.verify import evaluate

    manifest, weights = handmade_network()
    weights["L2.b"] = np.zeros(10, dtype=np.float32)
    weights["L2.b"][4] = 0.7  # quelques erreurs, pour comparer autre chose que 100 %
    run_dir = tmp_path / "runs" / "2" / "train" / "mnist-handmade-n0-s2"
    freeze_run(run_dir, manifest, weights, baseline="handmade", n=0, seed=2, task="mnist")
    evaluate(run_dir, mnist_root / "heldout")
    by_c = curve.measure(run_dir, "mnist", mnist_root / "heldout" / "mnist" / "eval")["all"]
    assert _accuracy(run_dir) == by_c
    assert 0 < by_c["correct"] < N_TEST


def test_centroid_network_is_nearest_centroid():
    from nn_weight_writing.baselines.centroid import ABSENT_BIAS, centroid_network
    from nn_weight_writing.network.layers import forward

    rng = np.random.default_rng(3)
    x = rng.random((60, 784), dtype=np.float32)
    y = np.arange(60) % 3
    manifest, weights = centroid_network(x, y, 4, "mnist.pixels@1")
    assert manifest["layers"] == [{"type": "dense", "in": 784, "out": 4, "activation": "identity"}]
    assert weights["L0.b"][3] == np.float32(ABSENT_BIAS) and not weights["L0.W"][:, 3].any()
    centroids = np.stack([x[y == k].mean(axis=0) for k in range(3)])
    probe = rng.random((40, 784), dtype=np.float32)
    nearest = np.argmin(((probe[:, None, :] - centroids[None]) ** 2).sum(axis=2), axis=1)
    assert (forward(manifest, weights, probe).argmax(axis=1) == nearest).all()
    with pytest.raises(ValueError):
        centroid_network(x[:0], y[:0], 4, "mnist.pixels@1")


def test_centroid_baseline_reproducible_by_seed(mnist_root, tmp_path):
    from nn_weight_writing.baselines.centroid import run_centroid, subset
    from nn_weight_writing.cli import main
    from nn_weight_writing.evaluation.verify import evaluate

    train = mnist_root / "data" / "mnist" / "train"
    a = run_centroid("mnist", train, n=40, seed=1, runs_root=tmp_path / "a", lot="2")
    b = run_centroid("mnist", train, n=40, seed=1, runs_root=tmp_path / "b", lot="2")
    c = run_centroid("mnist", train, n=40, seed=2, runs_root=tmp_path / "a", lot="2")
    assert a.name == "mnist-centroid-n40-s1"
    weights = lambda d: (d / "frozen" / "weights.npz").read_bytes()  # noqa: E731
    # Revue 4-2 : les N premiers, comme C ; la graine ne change pas les poids (une valeur par N).
    assert weights(a) == weights(b) == weights(c)
    record = json.loads((a / "run.json").read_text("utf-8"))
    assert (record["baseline"], record["n"], record["task"]) == ("centroid", 40, "mnist")
    assert record["dataset"]["draw"] == "first(n)"
    assert list(subset(5, 5)) == [0, 1, 2, 3, 4] and list(subset(120, 3)) == [0, 1, 2]
    with pytest.raises(ValueError):
        subset(5, 6)
    rows = _lines(train / "examples.jsonl")[:40]
    labels = {r["id"]: r["label"] for r in _lines(train / "labels.jsonl")}
    first = np.array([r["raw"] for r in rows if labels[r["id"]] == "3"], dtype=np.float64) / 255
    with np.load(a / "frozen" / "weights.npz") as frozen:
        assert np.allclose(frozen["L0.W"][:, 3], 2 * first.mean(axis=0), atol=1e-5)
    full = run_centroid("mnist", train, n=N_TRAIN, seed=0, runs_root=tmp_path / "a", lot="2")
    evaluate(full, mnist_root / "heldout")
    assert _accuracy(full) == {"correct": N_TEST, "n": N_TEST}
    held = mnist_root / "heldout" / "mnist" / "eval"
    with pytest.raises(ValueError, match="réservé"):
        run_centroid("mnist", held, n=5, seed=0, runs_root=tmp_path / "a", lot="2")
    args = ["centroid", "mnist", "--data", str(train), "--n", "40", "--seed", "3"]
    assert main([*args, "--runs-root", str(tmp_path / "cli")]) == 0
    assert (tmp_path / "cli" / "2" / "train" / "mnist-centroid-n40-s3" / "run.json").is_file()


def test_train_config_and_reference_network_for_mnist():
    pytest.importorskip("torch")
    from nn_weight_writing.baselines.train import get_task as train_task
    from nn_weight_writing.baselines.train import load_train_config, reference_manifest
    from nn_weight_writing.network import io as netio

    config = load_train_config("mnist")
    assert config.hidden == (32, 32) and config.epochs == 100
    assert config.n_values == (64, 256, 1024, 8192, 60000) and config.seeds == (0, 1, 2)
    assert (config.learning_rate, config.batch_size) == (0.01, 64)
    manifest = reference_manifest(train_task("mnist"), config)
    assert netio.n_params(manifest) == 26_506
    assert [layer["activation"] for layer in manifest["layers"]] == ["relu", "relu", "identity"]


def test_c_on_fixture_reproducible_by_seed(mnist_root, tmp_path):
    pytest.importorskip("torch")
    from nn_weight_writing.baselines.train import train

    config = tmp_path / "train.toml"
    config.write_text(
        "[defaults]\noptimizer = 'adam'\nlearning_rate = 0.01\nepochs = 3\nbatch_size = 16\n"
        "n_values = [32]\nseeds = [0, 1]\n\n[tasks.mnist]\nhidden = [32, 32]\n",
        "utf-8",
    )
    data = mnist_root / "data" / "mnist" / "train"
    runs = [
        train("mnist", data, n=32, seed=s, runs_root=tmp_path / r, lot="2", config_path=config)
        for r, s in (("a", 0), ("b", 0), ("a", 1))
    ]
    blobs = [(d / "frozen" / "weights.npz").read_bytes() for d in runs]
    assert blobs[0] == blobs[1] and blobs[0] != blobs[2]
    assert runs[0].name == "mnist-C-n32-s0"
    assert json.loads((runs[0] / "run.json").read_text("utf-8"))["task"] == "mnist"


def test_providers_carry_tool_images():
    from nn_weight_writing.providers.anthropic import to_anthropic_messages
    from nn_weight_writing.providers.openrouter import to_openai_messages
    from nn_weight_writing.providers.types import ChatRequest, Message, TextPart, ToolCall

    image = ImagePart("image/png", "QUJD")
    calls = (ToolCall("c1", "show_examples", "{}"), ToolCall("c2", "submit_rules", "{}"))
    messages = (
        Message("user", (TextPart("tâche"),)),
        Message("assistant", (), calls),
        Message("tool", (TextPart('{"sheets": 1}'), image), tool_call_id="c1"),
        Message("tool", (TextPart('{"ok": true}'),), tool_call_id="c2"),
    )
    anthropic = to_anthropic_messages(messages)
    results = anthropic[2]["content"]
    assert results[0]["content"] == [
        {"type": "text", "text": '{"sheets": 1}'},
        {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "QUJD"}},
    ]
    assert results[1]["content"] == '{"ok": true}'  # sans image : texte, comme au lot 1
    request = ChatRequest("m", "sys", messages, (), 10)
    openai = to_openai_messages(request)
    assert [m["role"] for m in openai] == ["system", "user", "assistant", "tool", "tool", "user"]
    assert openai[3]["content"] == '{"sheets": 1}'
    assert openai[5]["content"] == [
        {"type": "text", "text": "Images du résultat d'outil c1 :"},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64,QUJD"}},
    ]
    plain = ChatRequest("m", "sys", messages[:2] + (messages[3],), (), 10)
    assert [m["role"] for m in to_openai_messages(plain)] == ["system", "user", "assistant", "tool"]


# --- revue 4-2 : publication d'une séance d'images sans code ---------------------------------


def _publish_rules(heldout: Path, *, images: bool = True):
    from nn_weight_writing.publish.checks import Rules, collect_secrets, load_reserved
    from nn_weight_writing.sandbox.audit import published_copies

    secrets = collect_secrets({}, [])
    reserved = load_reserved(heldout)
    if not images:
        return Rules(secrets, reserved, frozenset(), False)
    return Rules(
        secrets,
        reserved,
        frozenset(),
        False,
        image_tasks=frozenset({"mnist"}),
        copy_check=published_copies,
    )


def _plan(root: Path, lot: int, rules):
    from nn_weight_writing.publish import archive

    return archive.plan(root, lot, root / "dist", rules, root / "NOTICE")


def test_publish_image_session_without_code(session_env, mnist_root):
    provider = FakeProvider(
        [
            reply(calls=[("show_examples", {}), ("submit_rules", {"code": RULES})]),
            reply(calls=[("run_on_examples", {}), ("freeze", {})]),
        ]
    )
    outcome = session_env.run(
        fake_model(), method="B", provider=provider, **_mnist_kwargs(mnist_root)
    )
    assert outcome.reason == "frozen"
    local = (outcome.run_dir / "journal.jsonl").read_bytes()
    result = _plan(session_env.tmp, 2, _publish_rules(mnist_root / "heldout"))
    assert result.violations == [] and result.withheld == []
    prefix = f"runs/2/{outcome.run_dir.name}/"
    assert prefix + "frozen/rules.py" not in result.runs
    journal = result.runs[prefix + "journal.jsonl"]
    assert b"def predict" not in journal and b"predict(raw)" not in journal
    digest = hashlib.sha256(RULES.encode("utf-8")).hexdigest()
    withheld = json.loads(result.runs[prefix + "withheld.json"])
    assert withheld["files"] == {"frozen/rules.py": {"sha256": digest, "bytes": len(RULES)}}
    records = [json.loads(line) for line in journal.decode("utf-8").splitlines()]
    submitted = next(r for r in records if r["type"] == "tool_call" and r["tool"] == "submit_rules")
    assert submitted["arguments"]["code"] == {
        "redacted": True,
        "sha256": digest,
        "length": len(RULES),
    }
    freeze = next(r for r in records if r["type"] == "freeze")
    assert freeze["files"]["rules.py"] == digest
    # Le journal local reste intact ; seules les lignes porteuses de code changent.
    assert (outcome.run_dir / "journal.jsonl").read_bytes() == local and b"def predict" in local
    kept = (set(local.split(b"\n")) & set(journal.split(b"\n"))) - {b""}
    assert len(kept) == len(records) - 2  # tool_call et model_call de submit_rules


def test_publish_withholds_image_session_with_copied_weights(session_env, mnist_root):
    session_rows = _lines(mnist_root / "data" / "mnist" / "session" / "examples.jsonl")
    template = [round(v / 255, 4) for v in session_rows[4]["raw"]]
    manifest = {
        "encoder": "mnist.pixels@1",
        "layers": [
            {"type": "dense", "in": 784, "out": 12, "activation": "relu"},
            {"type": "dense", "in": 12, "out": 10, "activation": "identity"},
        ],
    }
    rows = [[t] + [0.0] * 11 for t in template]  # gabarit recopié : colonne 0 de L0.W

    def write(layer: int, param: str, start: int, values: list) -> tuple[str, dict]:
        args = {"layer": layer, "param": param, "row_start": start, "rows": values}
        return ("write_weights", args)

    calls = [("declare_network", {"manifest": manifest})]
    calls += [write(0, "W", i, rows[i : i + 392]) for i in (0, 392)]
    calls += [write(0, "b", 0, [0.0] * 12), write(1, "W", 0, [[0.0] * 10] * 12)]
    calls.append(write(1, "b", 0, [0.0] * 10))
    blocks = [{"rule": "gabarit", "types": ["0"], "units": [[0, u] for u in range(12)]}]
    provider = FakeProvider([reply(calls=calls), reply(calls=[("freeze", {"blocks": blocks})])])
    outcome = session_env.run(
        fake_model(),
        method="A-literal",
        provider=provider,
        size_target=10_000,
        **_mnist_kwargs(mnist_root),
    )
    assert outcome.reason == "frozen", outcome.detail
    result = _plan(session_env.tmp, 2, _publish_rules(mnist_root / "heldout"))
    name = f"runs/2/{outcome.run_dir.name}"
    assert not [m for m in result.runs if m.startswith(name + "/")]
    assert len(result.withheld) == 1 and result.withheld[0].startswith(name + " : recopie")
    assert session_rows[4]["id"] in result.withheld[0] and result.violations == []
    # Le signal vient des poids : le journal expurgé (rows retirés) ne porte plus le gabarit.
    from nn_weight_writing.publish.archive import redact_journal
    from nn_weight_writing.sandbox.audit import published_copies

    journal = redact_journal((outcome.run_dir / "journal.jsonl").read_bytes())
    pairs = [(r["id"], r["raw"]) for r in session_rows]
    assert published_copies(journal, None, pairs) is None
    weights = (outcome.run_dir / "frozen" / "weights.npz").read_bytes()
    assert session_rows[4]["id"] in published_copies(journal, weights, pairs)["example_ids"]


def test_publish_non_image_lot_unchanged_by_image_rules(tmp_path):
    from artefacts import write_baseline, write_heldout, write_session

    root = tmp_path / "artefacts"
    write_heldout(root / "heldout", "typed", "eval", [("Cass. civ. 1re, 12 mai 2021", "a", "a")])
    lot = root / "runs" / "1"
    write_session(lot, attempt=1, stamp="20261107T010000Z", rules="def predict(raw):\n    1\n")
    write_session(lot, attempt=2, stamp="20261107T020000Z")
    write_baseline(lot, n=64, seed=0)
    before = _plan(root, 1, _publish_rules(root / "heldout", images=False))
    after = _plan(root, 1, _publish_rules(root / "heldout"))
    assert before.runs == after.runs and before.ignored == after.ignored
    assert after.withheld == [] and after.violations == before.violations
    assert any(m.endswith("frozen/rules.py") for m in after.runs)


def test_publish_withholds_centroid_weights_of_image_task(mnist_root, tmp_path):
    """Revue 4-2, passe 2 : les poids du centroïde sont des moyennes de quelques images ; pour
    une tâche d'images, score, manifeste et run.json sont publiés, les poids seulement par leur
    empreinte dans withheld.json."""
    from nn_weight_writing.baselines.centroid import run_centroid

    root = tmp_path / "artefacts"
    train = mnist_root / "data" / "mnist" / "train"
    run_dir = run_centroid("mnist", train, n=40, seed=0, runs_root=root / "runs", lot="2")
    weights = (run_dir / "frozen" / "weights.npz").read_bytes()
    prefix = f"runs/2/train/{run_dir.name}/"
    result = _plan(root, 2, _publish_rules(mnist_root / "heldout"))
    assert result.baselines == 1
    assert prefix + "frozen/weights.npz" not in result.runs
    assert prefix + "frozen/weights.npz" not in result.ignored
    assert {prefix + "run.json", prefix + "frozen/manifest.json"} <= set(result.runs)
    assert any(m.startswith(prefix + "eval") for m in result.runs)
    assert not [v for v in result.violations if v.path.startswith(prefix)]
    note = json.loads(result.runs[prefix + "withheld.json"])
    digest = hashlib.sha256(weights).hexdigest()
    assert note["files"] == {"frozen/weights.npz": {"sha256": digest, "bytes": len(weights)}}
    # Sans tâche d'images déclarée, le témoin est archivé comme avant (poids compris).
    plain = _plan(root, 2, _publish_rules(mnist_root / "heldout", images=False))
    assert plain.runs[prefix + "frozen/weights.npz"] == weights
    assert prefix + "withheld.json" not in plain.runs


def test_copy_check_ignores_flat_windows():
    """Revue 4-2, passe 2 : un aplat (12 poids égaux, ramenés à 1 par leur maximum ; 12 « 255 »
    d'un journal) ou une marche 0/plein ne porte pas d'image et ne retient pas la séance ; une
    rangée variée recopiée, si."""
    from nn_weight_writing.sandbox.audit import published_copies

    stroke = [0] * 8 + [255] * 20 + [0] * 8 + [0, 30, 90, 160, 220, 250, 200, 120, 60, 10]
    examples = [("img-0", stroke + [0] * (784 - len(stroke)))]
    flat = np.zeros((784, 3), dtype=np.float32)
    flat[100:130, 0] = 0.4  # unité « bande » : 30 poids égaux
    buffer = io.BytesIO()
    np.savez(buffer, **{"L0.W": flat})
    journal = json.dumps({"rows": [[255] * 20, [0] * 6 + [1] * 12]}).encode()
    assert published_copies(journal, buffer.getvalue(), examples) is None
    copied = json.dumps({"label": str(examples[0][1][34:50])}).encode()
    assert published_copies(copied, None, examples)["example_ids"] == ["img-0"]


def test_publish_withholds_image_session_with_pixels_in_labels(session_env, mnist_root):
    """Les labels de B peuvent porter jusqu'à 1 000 caractères : le contrôle de recopie lit
    aussi le journal expurgé, et une séance qui y fait sortir des pixels n'est pas publiée."""
    # Rangées bruitées du bas (24 à 27) : les barres du fixture sont des aplats, sans image.
    leak = "def predict(raw):\n    return str(raw[672:784])\n"
    provider = FakeProvider(
        [
            reply(calls=[("submit_rules", {"code": leak})]),
            reply(calls=[("run_on_examples", {}), ("freeze", {})]),
        ]
    )
    outcome = session_env.run(
        fake_model(), method="B", provider=provider, **_mnist_kwargs(mnist_root)
    )
    assert outcome.reason == "frozen"
    passes = [r for r in read_journal(outcome.run_dir) if r["type"] == "pass"]
    assert passes[0]["outputs"][0]["label"].startswith("[")
    result = _plan(session_env.tmp, 2, _publish_rules(mnist_root / "heldout"))
    assert len(result.withheld) == 1 and not [m for m in result.runs if "/mnist-" in m]
