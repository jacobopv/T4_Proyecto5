import os

os.environ["WARMUP_ON_STARTUP"] = "false"

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def clean_store():
    # Cada prueba empieza con el almacén de recibos vacío.
    from app.services.store import store

    store.clear()
    yield
    store.clear()