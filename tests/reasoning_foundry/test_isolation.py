"""Mount real file allowlists; a copied cwd alone cannot exclude absolute host paths."""
from importlib.metadata import distribution
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from knowledge_foundry.shared.hashing import file_hash
from knowledge_foundry.shared.paths import REPOSITORY_ROOT as ROOT

EXAMPLE = Path("examples/reasoning-foundry")
PACKAGE = Path("src/knowledge_foundry")
DISTRIBUTIONS = ("attrs", "rpds-py", "referencing", "jsonschema-specifications", "jsonschema",
                 "typing-extensions", "lxml", "pypdfium2")


def sandbox(files, output, actions, denied, *, packages=()):
    binary = shutil.which("bwrap")
    assert binary, "fixture isolation requires Linux bubblewrap and user namespaces"
    runtime = Path(sys.base_prefix)
    cmd = [binary, "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
           "--ro-bind", "/usr/lib", "/usr/lib", "--ro-bind", "/usr/lib64", "/usr/lib64",
           "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
           "--ro-bind", str(runtime / "lib"), "/runtime/lib", "--tmpfs",
           f"/runtime/lib/python{sys.version_info.major}.{sys.version_info.minor}/site-packages",
           "--ro-bind", str(Path(sys.executable).resolve()), "/runtime/bin/python",
           "--setenv", "LD_LIBRARY_PATH", "/runtime/lib", "--dev", "/dev", "--tmpfs", "/tmp", "--dir", "/work", "--dir", "/packages",
           "--bind", str(output), "/out", "--chdir", "/work"]
    for name in packages:
        dist = distribution(name)
        for top in sorted({p.parts[0] for p in dist.files} - {"..", "__pycache__"}):
            cmd.extend(["--ro-bind", str(dist.locate_file(top)), "/packages/" + top])
    for source, dest in files.items():
        cmd.extend(["--ro-bind", str(source), str(Path("/work") / dest)])
    probe = """
import importlib.util, json, os, runpy, sys
from pathlib import Path
sys.path[:0] = ["/packages", "/work/src"]
assert not os.getenv("OPENAI_API_KEY")
for name in DENIED:
    try:
        Path(name).read_bytes()
    except (FileNotFoundError, PermissionError, NotADirectoryError):
        pass
    else:
        raise AssertionError("unexpected readable file: " + name)
class RejectImport:
    def find_spec(self, fullname, path=None, target=None):
        if fullname.startswith(("knowledge_foundry.reasoning_engine", "knowledge_foundry.knowledge_engineering",
                                "knowledge_foundry.retrieval", "knowledge_foundry.storage", "knowledge_foundry.assistant",
                                "psycopg", "sqlite3")):
            raise AssertionError("unexpected dependency: " + fullname)
sys.meta_path.insert(0, RejectImport())
"""
    code = "DENIED = " + repr(denied) + "\n" + probe + actions
    result = subprocess.run([*cmd, "/runtime/bin/python", "-IBS", "-c", code],
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    return {"allowed": {str(dst): file_hash(src) for src, dst in files.items()},
            "denied_reads": denied, "exit": result.returncode}


@pytest.mark.parametrize("media", ["html", "pdf"])
def test_raw_and_incremental_replay_in_allowlisted_workspace(tmp_path, media):
    files = [EXAMPLE / name for name in ("records.json", "replay.py", "parcel-bulletin.html", f"parcel-policy.{media}")]
    files.extend([Path("schemas/reasoning-foundry-v2.json"), PACKAGE / "__init__.py"])
    files.extend(PACKAGE / "shared" / f for f in ("__init__.py", "paths.py", "hashing.py"))
    files.extend(p.relative_to(ROOT) for p in (ROOT / PACKAGE / "reasoning_foundry").glob("*.py"))
    protected = [EXAMPLE / "reference.json", Path("scripts/aml_cft_reasoning.py"), Path("config/aml-cft-reasoning-datasets.json"),
                 Path("schemas/aml-cft-reasoning-schema-v1.json"), Path("data/manifest.json"),
                 Path("src/knowledge_foundry/knowledge_engineering/__init__.py"), Path("artifacts/db/corpus-lcb-ft.sqlite3"),
                 Path("artifacts/db/foundry.sqlite3"),
                 Path("artifacts/reasoning-foundry/tax-law/foundry.sqlite3"),
                 Path("artifacts/reasoning-foundry/tax-law-pilot-2/foundry.sqlite3")]
    canary = tmp_path / "unshared-canary"
    canary.write_text("reference withheld")
    denied = [str(canary), *(str(root / p) for root in (ROOT, Path("/work")) for p in protected)]
    report = sandbox({ROOT / p: p for p in files}, make_output(tmp_path),
                     f"""
for name in ('first', 'second'):
    sys.argv = ['replay.py', '/out/' + name, '--media', '{media}']
    runpy.run_path('examples/reasoning-foundry/replay.py', run_name='__main__')
""", denied, packages=DISTRIBUTIONS)
    out = tmp_path / "output"
    manifest = json.loads((out / "first/manifest.json").read_bytes())
    assert (out / "first/manifest.json").read_bytes() == (out / "second/manifest.json").read_bytes()
    for key, digest in manifest["outputs"].items():
        assert file_hash(out / "first" / key) == file_hash(out / "second" / key) == digest
    assert report["allowed"] == manifest["inputs"]
    assert json.loads((out / "first/duplicate.json").read_bytes()) == "already_received"
    assert json.loads((out / "first/applicability.json").read_bytes())["outcome"] == "unsupported_by_verifier"
    assert next(r for r in json.loads((out / "first/records.json").read_bytes()) if r["kind"] == "judgment")["outcome"] == "valid"
    (out / "access.json").write_text(json.dumps(report, indent=2))


def make_output(tmp_path):
    output = tmp_path / "output"
    output.mkdir()
    return output


def test_solver_sees_only_public_dossier_and_original(tmp_path, fixture):
    rows, _ = fixture.catalog()
    dossier = fixture.solver_input(next(r for r in rows if r["kind"] == "scenario"))
    public = tmp_path / "dossier.json"
    public.write_text(json.dumps(dossier))
    raw = EXAMPLE / "parcel-policy.html"
    denied = [str(ROOT / EXAMPLE / "reference.json"), "/work/reference.json", str(ROOT / EXAMPLE / "replay.py"),
              "/work/model.json", str(ROOT / EXAMPLE / "records.json"), str(ROOT / "src/knowledge_foundry/reasoning_foundry/contracts.py")]
    report = sandbox({public: "dossier.json", ROOT / raw: raw.name}, make_output(tmp_path), """
assert sorted(p.name for p in Path.cwd().iterdir()) == ['dossier.json', 'parcel-policy.html']
assert json.loads(Path('dossier.json').read_bytes())['facts']
""", denied)
    (tmp_path / "output/access.json").write_text(json.dumps(report, indent=2))
