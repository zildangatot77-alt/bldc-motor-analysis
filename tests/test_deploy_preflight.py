"""Exercise publication boundaries without GitHub access or network mutations."""
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "deploy_preflight.py"
SPEC = spec_from_file_location("bldc_deploy_preflight", SCRIPT)
preflight = module_from_spec(SPEC)
SPEC.loader.exec_module(preflight)


def write(root, relative, content="example"):
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return target


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "standalone-project"
    root.mkdir()
    for relative in ["app.py", "requirements.txt", ".gitignore", "assets/theme-switch.js", "adapters/sample_pack.py"]:
        write(root, relative)
    write(root, ".streamlit/config.toml", "[theme.light]\nprimaryColor = '#2f6fed'\n[theme.dark]\nprimaryColor = '#d23d4c'\n")
    for filename in preflight.PACK_FILES:
        write(root, "sample_data/paket_simulasi/" + filename)
    return root


def test_public_source_config_demo_and_template_env_are_approved():
    paths = ["app.py", "README.md", ".gitignore", ".env.example", ".streamlit/config.toml",
             "core/regression.py", "scripts/DEPLOY_GITHUB_STREAMLIT.ps1", ".github/workflows/tests.yml",
             "sample_data/paket_simulasi/01_simulasi_lengkap.csv"]
    assert all(preflight.approved_path(path) for path in paths)


def test_credentials_runtime_unknown_root_and_escaping_paths_are_rejected():
    paths = [".env", ".env.production", ".streamlit/secrets.toml", "assets/secrets.toml",
             "docs/.env.local", ".venv/runtime.py", "assets/data/personal.csv", ".backups/app.py",
             "sample_data/experiment.sqlite3", "reports/result.pdf", "docs/private.pem",
             "docs/id_rsa", ".pytest-tmp-extra/fixture.json", "personal_notes.txt", "unknown/app.py",
             "/tmp/app.py", "C:/private/app.py", "C:\\private\\app.py", "../app.py",
             "core/../../secret.py", "core\\..\\secret.py"]
    assert not any(preflight.approved_path(path) for path in paths)


def test_valid_project_check_does_not_modify_any_files(project):
    before = {path.relative_to(project).as_posix(): path.read_bytes() for path in project.rglob("*") if path.is_file()}
    preflight.check_project(project)
    after = {path.relative_to(project).as_posix(): path.read_bytes() for path in project.rglob("*") if path.is_file()}
    assert after == before


def test_missing_demo_file_blocks_deployment(project):
    missing = project / "sample_data/paket_simulasi/08_validasi_SIM-02.csv"
    missing.unlink()
    with pytest.raises(ValueError, match="08_validasi_SIM-02.csv"):
        preflight.check_project(project)


def test_cloud_config_requires_both_themes_and_rejects_loopback_listener(project):
    config = project / ".streamlit/config.toml"
    config.write_text("[theme.light]\n", encoding="utf-8")
    with pytest.raises(ValueError, match="light and dark"):
        preflight.check_project(project)
    config.write_text("[theme.light]\n[theme.dark]\n[server]\naddress='127.0.0.1'\n", encoding="utf-8")
    with pytest.raises(ValueError, match="local-only server.address"):
        preflight.check_project(project)
    config.write_text("[theme.light]\n[theme.dark]\n[server]\naddress='0.0.0.0'\n", encoding="utf-8")
    preflight.check_project(project)


def private_header():
    # Construct test data so this test source does not contain a private-key header.
    return "-----BEGIN " + "OPENSSH " + "PRIVATE KEY-----"


def test_selection_prunes_private_folders_and_preserves_public_demo(project):
    for relative in [".venv/package.py", ".backups/README.md", "data/telemetry.csv",
                     "assets/data/operator.txt", ".pytest-tmp-other/fixture.py"]:
        write(project, relative, private_header())
    write(project, "personal_notes.txt", private_header())
    write(project, ".streamlit/secrets.toml", "password='not-public'")
    write(project, ".env.example", "BLDC_MODE=cloud\n")
    files = preflight.publication_files(project)
    assert files == sorted(files)
    assert ".env.example" in files
    assert ".streamlit/config.toml" in files
    assert "sample_data/paket_simulasi/01_simulasi_lengkap.csv" in files
    assert not any(".venv" in path or ".backups" in path or "personal_notes" in path for path in files)
    assert "assets/data/operator.txt" not in files
    assert ".streamlit/secrets.toml" not in files


def test_obvious_private_key_and_credential_in_selected_source_block_upload(project):
    source = write(project, "core/accidental.py", private_header())
    with pytest.raises(ValueError, match="Private key found"):
        preflight.publication_files(project)
    source.write_text("gh" + "p_" + "A" * 36, encoding="utf-8")
    with pytest.raises(ValueError, match="GitHub credential"):
        preflight.publication_files(project)


def test_public_file_link_outside_project_is_rejected(project, tmp_path):
    outside = write(tmp_path, "outside.txt", "private outside contents")
    link = project / "assets" / "external.txt"
    try:
        link.symlink_to(outside)
    except OSError as exc:
        pytest.skip(f"Symlink creation unavailable on this Windows account: {exc}")
    with pytest.raises(ValueError, match="outside the project"):
        preflight.publication_files(project)


def test_tracked_unknown_file_is_rejected_even_when_not_selected_for_new_upload(project, tmp_path, monkeypatch):
    tracked = write(tmp_path, "tracked.json", json.dumps(["app.py", "personal_notes.txt"]))
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--root", str(project), "--validate-paths-json", str(tracked)])
    with pytest.raises(ValueError, match="outside the publication list.*personal_notes.txt"):
        preflight.main()
