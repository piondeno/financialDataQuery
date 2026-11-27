import pytest
from financial_data_query.registry import Registry


@pytest.fixture(autouse=True)
def cleanup_registered_sources():
    """Cleanup dynamically registered test sources after each test."""
    before = set(Registry.list_sources())
    yield
    after = set(Registry.list_sources())
    for source in after - before:
        if source in Registry._fetchers:
            del Registry._fetchers[source]
