from pathlib import Path
import sys
import zipfile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from evolution_seeds import collect, install_pool, save_json, seed_index, sha, verify_pool


def test_combines_archive_manifest_and_file_without_name_collisions(tmp_path):
    first = b"def entrypoint(panel): return panel.close\n"
    second = b"def entrypoint(panel): return panel.open\n"
    archive = tmp_path / "seeds.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("study/index.json", '{"files":["one/strategy.py","two/strategy.py"]}')
        z.writestr("study/one/strategy.py", first)
        z.writestr("study/two/strategy.py", second)
        z.writestr("study/unused.py", "raise AssertionError()")
    extra = tmp_path / "дубль.py"
    extra.write_bytes(first)
    programs, origins = collect([archive, extra], stock=True)
    assert list(programs.values()) == [first, second]
    assert origins[sha(first)] == [f"{archive}!/study/one/strategy.py", str(extra)]
    index = seed_index(programs)
    pool = install_pool(tmp_path, programs, index)
    assert install_pool(tmp_path, programs, index) == pool
    (pool / next(iter(index))).write_bytes(second)
    with pytest.raises(ValueError, match="changed"):
        verify_pool(pool, index)


def test_selected_sources_only_and_missing_member(tmp_path):
    (tmp_path / "all_elites/a").mkdir(parents=True)
    seed = tmp_path / "all_elites/a/strategy.py"
    seed.write_text("def entrypoint(panel): return panel.close\n")
    p = tmp_path / "selection_no_cluster.json"
    save_json(p, {"admitted": ["a"]})
    assert len(collect([p], stock=True)[0]) == 1
    save_json(p, {"admitted": ["absent"]})
    with pytest.raises(ValueError, match="absent"):
        collect([p], stock=True)
    save_json(p, {"admitted": ["../a"]})
    with pytest.raises(ValueError, match="relative seed"):
        collect([p], stock=True)
    save_json(p, {"format_version": "nabla-evolution-pool/1", "parents": [
        {"program_file": "all_elites/a/strategy.py", "program_sha256": "incorrect"}]})
    with pytest.raises(ValueError, match="SHA-256"):
        collect([p], stock=True)
