"""Configuration du protocole (D9) : un seul lecteur de `config/protocol.toml`."""

from __future__ import annotations

import hashlib
import tomllib

import pytest

from nn_weight_writing.config import PROTOCOL_PATH, load_models, load_pricing, load_protocol


def test_protocol_values():
    config = load_protocol()
    assert (
        config.pass_budget,
        config.turn_limit,
        config.exec_timeout_s,
        config.session_timeout_s,
        config.max_freeze_attempts,
        config.journal_schema_version,
    ) == (20, 200, 60.0, 7200.0, 3, 1)
    assert config.protocol_sha256 == hashlib.sha256(PROTOCOL_PATH.read_bytes()).hexdigest()


@pytest.mark.parametrize("value", ["0", "-1", "true", '"20"'])
def test_invalid_values_refused(tmp_path, value):
    text = PROTOCOL_PATH.read_text("utf-8").replace("pass_budget = 20", f"pass_budget = {value}")
    path = tmp_path / "protocol.toml"
    path.write_text(text, "utf-8")
    with pytest.raises(ValueError, match="pass_budget"):
        load_protocol(path)


def test_budget_caps():
    config = load_protocol()
    assert (config.max_session_usd, config.project_cap_usd) == (5.0, 200.0)
    assert config.lot_caps_usd == {1: 100.0, 2: 75.0, 3: 25.0}
    assert config.lot_cap_usd(1) == 100.0


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("max_session_usd = 5.0", "max_session_usd = 0", "max_session_usd"),
        ("max_session_usd = 5.0", "max_session_usd = 30.0", "dépasse un plafond de lot"),
        ("project_cap_usd = 200.0", "project_cap_usd = 150.0", "somme des plafonds"),
        ("1 = 100.0", "un = 100.0", "lot_caps_usd"),
    ],
)
def test_invalid_budget_refused(tmp_path, old, new, message):
    path = tmp_path / "protocol.toml"
    path.write_text(PROTOCOL_PATH.read_text("utf-8").replace(old, new), "utf-8")
    with pytest.raises(ValueError, match=message):
        load_protocol(path)


def test_models_config():
    models = load_models()
    assert {name: (m.driver, m.provider, m.id) for name, m in models.items()} == {
        "sonnet-5.5": ("claude_code", "subscription", "claude-sonnet-5-5"),
        "fable-5.1": ("claude_code", "subscription", "claude-fable-5-1"),
        "mimo-v2.6-pro": ("api", "openrouter", "xiaomi/mimo-v2.6-pro"),
        "sonnet-5.5-api": ("api", "anthropic", "claude-sonnet-5-5"),
        "fable-5.1-api": ("api", "anthropic", "claude-fable-5-1"),
    }
    assert models["mimo-v2.6-pro"].provider_order == ("xiaomi",)
    assert models["mimo-v2.6-pro"].effort == "medium"
    assert models["mimo-v2.6-pro"].max_tokens == 131072
    assert not models["sonnet-5.5"].billed and models["sonnet-5.5-api"].billed


def test_models_config_rejects_claude_code_billed(tmp_path):
    path = tmp_path / "models.toml"
    path.write_text(
        '[models.x]\ndriver = "claude_code"\nprovider = "anthropic"\nid = "m"\n', "utf-8"
    )
    with pytest.raises(ValueError, match="claude_code va avec subscription"):
        load_models(path)


def test_pricing_requires_date_and_source(tmp_path):
    path = tmp_path / "pricing.toml"
    path.write_text("[models.m]\ninput = 1\noutput = 1\ncache_read = 0\ncache_write = 0\n", "utf-8")
    with pytest.raises(ValueError, match="date et source"):
        load_pricing(path)
    path.write_text("[models.m]\ninput = -1\noutput = 1\ncache_read = 0\ncache_write = 0\n")
    with pytest.raises(ValueError, match="input invalide"):
        load_pricing(path)


def test_pricing_cache_write_1h_optional_and_priced_apart(tmp_path):
    from nn_weight_writing.budget.cost import cost_equiv_usd
    from nn_weight_writing.providers.types import Usage

    prices = load_pricing()
    assert prices["claude-sonnet-5-5"].cache_write_1h == 4.0
    assert prices["xiaomi/mimo-v2.6-pro"].cache_write_1h is None
    usage = Usage(cache_write=1_000_000, cache_write_1h=400_000)
    # 600 k à 2,50 (5 min) + 400 k à 4,00 (1 h).
    assert cost_equiv_usd(usage, prices["claude-sonnet-5-5"]) == 3.1
    # Sans tarif d'une heure : toute l'écriture au tarif de 5 minutes.
    assert cost_equiv_usd(Usage(cache_write=1_000_000), prices["claude-sonnet-5-5"]) == 2.5
    path = tmp_path / "pricing.toml"
    path.write_text(
        '[models.m]\ndate = "d"\nsource = "s"\ninput = 1\noutput = 1\ncache_read = 0\n'
        'cache_write = 0\ncache_write_1h = "x"\n',
        "utf-8",
    )
    with pytest.raises(ValueError, match="cache_write_1h invalide"):
        load_pricing(path)


# --- fichiers de lot (4-1) ----------------------------------------------------------------------


def test_lot_file_read(tmp_path):
    from conftest import LOT_MODELS, write_lot_file

    from nn_weight_writing.config import load_lot

    path = write_lot_file(tmp_path)
    lot = load_lot(9, tmp_path, LOT_MODELS)
    assert (lot.id, lot.title, lot.cap_usd) == (9, "Lot de test", 15.0)
    assert lot.thresholds == {"min_gain_pp": 5.0, "note": "seuil de test"}
    assert lot.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    zero, literal = lot.cases
    assert (zero.id, zero.task, zero.dataset, zero.method, zero.model) == (
        "toy-B-p0",
        "toy",
        "toy",
        "B",
        "sonnet-5.5",
    )
    assert (zero.size, zero.attempts, zero.pass_budget, zero.predicted_accuracy) == (
        None,
        2,
        0,
        80.0,
    )
    assert (literal.size, literal.pass_budget, literal.predicted_accuracy) == (10000, None, 65.0)
    protocol = load_protocol()
    assert zero.effective_pass_budget(protocol) == 0
    assert literal.effective_pass_budget(protocol) == 20
    assert lot.case("toy-Alit-1e4") is literal and lot.case("absent") is None


def test_lot_without_file_is_none(tmp_path):
    from nn_weight_writing.config import LOTS_DIR, load_lot

    assert load_lot(9, tmp_path) is None
    assert load_lot(1) is None  # le lot 1 (jouet) n'a pas de fichier
    # Fichiers de lot réels (lot 7 : méthode E, hors séance, sans [[case]]) : [lot].id = nom.
    for path in LOTS_DIR.glob("lot-*.toml"):
        head = tomllib.loads(path.read_text("utf-8"))["lot"]
        assert f"lot-{head['id']}.toml" == path.name


@pytest.mark.parametrize(
    ("old", "new", "field"),
    [
        ('id = "toy-Alit-1e4"', 'id = "toy-B-p0"', "toy-B-p0' en double"),
        ("pass_budget = 0", "pass_budget = -1", "pass_budget"),
        ("predicted_accuracy = 80.0", "predicted_accuracy = 100.5", "predicted_accuracy"),
        ("predicted_accuracy = 65", "predicted_accuracy = -1", "predicted_accuracy"),
        ("predicted_accuracy = 80.0", 'predicted_accuracy = "80"', "predicted_accuracy"),
        ("id = 9", "id = 8", r"\[lot\]\.id = 8"),
        ("attempts = 2", "attempts = 0", "attempts"),
        ('method = "B"', 'method = "C"', "method"),
        ('model = "sonnet-5.5"', 'model = "gpt-9"', "model"),
        ("cap_usd = 15.0", "cap_usd = 0", "cap_usd"),
        ('id = "toy-B-p0"', 'id = "toy B"', "case.id"),
        ("size = 10000", "size = 10000\nsizes = 1", "champs inconnus"),
        ("pass_budget = 0", "pass_budget = 21", "pass_budget 21 > 20"),
        ("cap_usd = 15.0", "cap_usd = 200.5", "cap_usd 200.5 > 200.0"),
    ],
)
def test_invalid_lot_file_names_the_field(tmp_path, old, new, field):
    from conftest import LOT9, LOT_MODELS, write_lot_file

    from nn_weight_writing.config import load_lot

    assert old in LOT9
    write_lot_file(tmp_path, LOT9.replace(old, new, 1))
    with pytest.raises(ValueError, match=field):
        load_lot(9, tmp_path, LOT_MODELS)


def test_protocol_bytes_unchanged():
    """Le sha256 de protocol.toml figure dans les journaux du lot 1 : octets inchangés."""
    assert load_protocol().protocol_sha256 == (
        "0d753121ff3bb3a5b8eccfd603c1775cf6dba8169ded62ed62af06e0104b34f0"
    )
