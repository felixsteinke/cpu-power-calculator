import pytest
from fastapi.testclient import TestClient
from main import app


def execute_request(payload):
    client = TestClient(app)
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json"
    }

    print("\n\n[TEST] Execute Request:\n")
    response = client.post("/api/calc-power", json=payload, headers=headers)
    print("\n[TEST] Response: " + response.text)

    return response

def test_calculate_full_model():
    payload = {
        "cpu_freq": 3000,
        "cpu_threads": 8,
        "cpu_cores": 4,
        "tdp": 65,
        "release_year": 2022,
        "ram": 16,
        "architecture": "haswell",
        "cpu_make": "intel"
    }

    response = execute_request(payload)

    assert response.status_code == 200
    assert "powerModel" in response.json()
    assert "sourceUrl" in response.json()
    assert "powerData" in response.json()

def test_calculate_half_model():
    payload = {
        "cpu_freq": 3000,
        "cpu_threads": 8,
        "cpu_cores": 4,
        "tdp": 65,
        "release_year": 2022,
        "ram": None,
        "architecture": None,
        "cpu_make": None
    }

    response = execute_request(payload)

    assert response.status_code == 200
    assert "powerModel" in response.json()
    assert "sourceUrl" in response.json()
    assert "powerData" in response.json()

def test_calculate_minimal_model():
    payload = {
        "cpu_freq": None,
        "cpu_threads": None,
        "cpu_cores": 4,
        "tdp": None,
        "release_year": None,
        "ram": None,
        "architecture": None,
        "cpu_make": None
    }

    response = execute_request(payload)

    assert response.status_code == 200
    assert "powerModel" in response.json()
    assert "sourceUrl" in response.json()
    assert "powerData" in response.json()

def test_calculate_empty_model():
    payload = {
        "cpu_freq": None,
        "cpu_threads": None,
        "cpu_cores": None,
        "tdp": None,
        "release_year": None,
        "ram": None,
        "architecture": None,
        "cpu_make": None
    }

    response = execute_request(payload)

    assert response.status_code == 200
    assert "powerModel" in response.json()
    assert "sourceUrl" in response.json()
    assert "powerData" in response.json()

SERVER = {
    "cpu_chips": 2,
    "cpu_freq": 2000,
    "cpu_threads": 224,
    "cpu_cores": 112,
    "release_year": 2023,
    "tdp": 350,
    "ram": 256,
    "cpu_make": "intel"
}

# The expected watts at 0, 10, 20 ... 100 % utilization are the outputs of the power model for the same parameters,
# copied from its validation scripts (cloud-energy-model/tests/validate-*.sh). Update them with the submodule.
@pytest.mark.parametrize("payload, expected_watts", [
    pytest.param({"cpu_chips": None}, [
        132.395751953125, 207.25340175628662, 240.31719970703125, 272.2276306152344, 304.59735107421875,
        338.1268005371094, 375.5067443847656, 417.59161376953125, 473.28057861328125, 539.199951171875,
        594.6326293945312
    ], id="validate-default"),
    pytest.param({**SERVER, "turbo": True}, [
        188.2284698486328, 286.0191307067871, 322.9798278808594, 358.8629455566406, 394.0746154785156,
        431.0144348144531, 466.8782653808594, 516.947998046875, 582.8397827148438, 659.6619873046875,
        714.2913818359375
    ], id="validate-turbo-yes"),
    pytest.param({**SERVER, "turbo": False}, [
        198.0268096923828, 285.4599952697754, 322.4131164550781, 357.2528991699219, 392.11102294921875,
        422.8811950683594, 461.5776062011719, 511.64739990234375, 558.457275390625, 594.4097290039062,
        633.9432983398438
    ], id="validate-turbo-no"),
    pytest.param({**SERVER, "form_factor": "2U"}, [
        184.95521545410156, 285.07657051086426, 325.63836669921875, 361.5328674316406, 399.64569091796875,
        435.9176330566406, 477.0279235839844, 533.1035766601562, 613.193115234375, 694.9983520507812,
        755.9241943359375
    ], id="validate-server-flags-form-factor"),
    pytest.param({**SERVER, "vendor": "hpe"}, [
        192.1084442138672, 286.5699806213379, 323.99432373046875, 357.477294921875, 390.72698974609375,
        426.0078430175781, 462.5207824707031, 514.637939453125, 576.7301635742188, 648.5735473632812,
        701.2958984375
    ], id="validate-server-flags-vendor"),
    pytest.param({**SERVER, "power_profile": "power-saver"}, [
        188.2540740966797, 284.50854682922363, 321.3250732421875, 355.1532897949219, 387.6937255859375,
        423.5396728515625, 453.531982421875, 499.5248718261719, 556.710693359375, 618.6759033203125,
        685.1058349609375
    ], id="validate-server-flags-power-profile"),
])
def test_calculate_same_power_data_as_power_model(payload, expected_watts):
    response = execute_request(payload)

    assert response.status_code == 200
    assert response.json()["powerModel"] == "GC XGBoost"
    assert response.json()["sourceUrl"] == "https://github.com/green-coding-solutions/cloud-energy"
    power_data = response.json()["powerData"]
    assert [data["utilization"] for data in power_data] == list(range(0, 101, 5))
    assert [data["watt"] for data in power_data[::2]] == pytest.approx(expected_watts, rel=1e-6)

def test_calculate_ignores_architecture():
    payload = {"cpu_cores": 8, "cpu_make": "intel"}

    response = execute_request(payload)
    response_with_architecture = execute_request({**payload, "architecture": "haswell"})

    assert response_with_architecture.status_code == 200
    assert response_with_architecture.json() == response.json()

@pytest.mark.parametrize("payload", [
    pytest.param({"cpu_chips": 3}, id="chips-not-in-training-data"),
    pytest.param({"cpu_chips": 0}, id="chips-below-1"),
    pytest.param({"form_factor": "7U"}, id="unknown-form-factor"),
    pytest.param({"vendor": "ibm"}, id="unknown-vendor"),
    pytest.param({"power_profile": "max"}, id="unknown-power-profile"),
])
def test_calculate_invalid_parameters(payload):
    response = execute_request(payload)

    assert response.status_code == 422
