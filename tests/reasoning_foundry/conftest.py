import importlib.util

import pytest

from knowledge_foundry.shared.paths import REPOSITORY_ROOT


@pytest.fixture(scope="session")
def fixture():
    path = REPOSITORY_ROOT / "examples/reasoning-foundry/replay.py"
    spec = importlib.util.spec_from_file_location("parcel_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
