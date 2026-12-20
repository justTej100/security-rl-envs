import pytest

from secure_fix import sandbox


def pytest_collection_modifyitems(items):
    """Skips tests marked docker if it can't be used, rather than running an
    app's code outside it."""
    if any(i.get_closest_marker("docker") for i in items) and not sandbox.ready():
        for item in items:
            if item.get_closest_marker("docker"):
                item.add_marker(pytest.mark.skip(
                    reason=f"needs Docker and the {sandbox.IMAGE} image"))
