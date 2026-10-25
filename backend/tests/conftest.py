import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--run-emulator", action="store_true", default=False)


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if not config.getoption("--run-emulator"):
        for item in items:
            if "emulator" in item.keywords:
                item.add_marker(pytest.mark.skip(reason="Start emulators and use --run-emulator"))
