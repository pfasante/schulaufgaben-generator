import shutil

import pytest


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if shutil.which("typst") is not None:
        return
    skip_marker = pytest.mark.skip(reason="typst binary not on PATH")
    for item in items:
        if "requires_typst" in item.keywords:
            item.add_marker(skip_marker)
