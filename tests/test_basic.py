import e2c_client
import pytest


@pytest.fixture(scope="module")
def dummy_e2client():
    return e2c_client.E2CClient("localhost", port=2000, timeout=1, verbose=False)


def test_instance(dummy_e2client):
    e2c = dummy_e2client
    assert e2c.E2C_NUM_CHANNELS == 5
