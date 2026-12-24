import concurrent.futures
import json
import os
import sys
import time

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "tools")]

import build as builder  # noqa: E402

EDITIONS = sorted(f[:-5] for f in os.listdir(os.path.join(HERE, "editions")) if f.endswith(".json"))


def pytest_addoption(parser):
    parser.addoption("--render", action="store_true", help="also run the real menu in a container")


def pytest_collection_modifyitems(config, items):
    if not config.getoption("--render"):
        for item in items:
            if "render" in item.keywords:
                item.add_marker(pytest.mark.skip(reason="needs --render"))


@pytest.fixture(scope="session")
def out(tmp_path_factory, request):
    """Every edition, built once per run, also when pytest -n splits the tests between processes."""
    parallel = hasattr(request.config, "workerinput")
    base = tmp_path_factory.getbasetemp()
    base = base.parent if parallel else base
    folder, done = base / "dist", base / "dist.done"
    try:
        folder.mkdir()
    except FileExistsError:  # another process is building
        for _ in range(6000):
            if done.exists():
                return str(folder)
            time.sleep(.1)
        raise RuntimeError("the shared build did not finish") from None
    n = len(EDITIONS)
    # The audio masters need large FFT buffers even with a single pytest worker.
    with concurrent.futures.ProcessPoolExecutor(min(int(os.environ.get("ARRAKIS_JOBS", 3)), n)) as pool:
        list(pool.map(builder.build, [os.path.join(HERE, "editions", e + ".json") for e in EDITIONS], [str(folder)] * n, ["tester"] * n, [True] * n))
    done.touch()
    return str(folder)


class Theme:
    def __init__(self, name, out):
        self.edition = builder.load_edition(os.path.join(HERE, "editions", name + ".json"))
        self.colors = self.edition["colors"]
        self.path = os.path.join(out, f"{self.edition['name']} by tester")
        self.zip = self.path + ".zip"
        with open(os.path.join(self.path, "config.json"), encoding="utf-8") as f:
            self.config = json.load(f)

    def file(self, *parts):
        return os.path.join(self.path, *parts)


@pytest.fixture(params=EDITIONS)
def theme(request, out):
    return Theme(request.param, out)
