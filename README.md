# CPU Power Calculator

REST API that calculates the power consumption of a server in watts from its CPU specifications, e.g. to estimate the
energy consumption and carbon footprint of servers. It returns the power draw at 0–100 % CPU utilization (in 5 % steps),
predicted by the XGBoost power model [cloud-energy](https://github.com/green-coding-solutions/cloud-energy) of Green
Coding Solutions, which is trained on **SPECpower benchmark** results. The inputs are the CPU make (Intel, AMD, Ampere,
NVIDIA), cores, threads, frequency, TDP, RAM and server details, all optional. Built with FastAPI
and Python, available as Docker image.

## Table of Contents

* [Dockerfile](Dockerfile)
* [main.py (FastAPI)](main.py)
* [requirements.txt (Dependencies)](requirements.txt)

## Installation

Requires __Python 3.14__ (tested with Python 3.14.1) and the submodules [cloud-energy-model](cloud-energy-model) (power
model) and `cloud-energy-model/spec-power-data` (training data):

```shell
git submodule update --init --recursive
python -m venv venv
venv/Scripts/activate
pip install -r requirements.txt
python main.py
```

Running [tests](tests/test_main.py):

```shell
pytest --verbose --capture=no
```

## Usage

Endpoint is available at: `POST http://localhost:8080/api/calc-power` (e.g. [test_main.http](test_main.http))

### Request Body Parameters

All parameters are optional. Parameters that are missing or `null` are not used by the model.

| Parameter     | Datatype | Unit | Expected Values                                                   | Description                                                                       |
|---------------|----------|------|-------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| cpu_freq      | integer  | MHz  | 3500                                                              | CPU base frequency                                                                |
| cpu_threads   | integer  | #    | 128                                                               | Number of CPU threads of all chips                                                |
| cpu_cores     | integer  | #    | 64                                                                | Number of CPU cores of all chips                                                  |
| tdp           | integer  | Watt | 240                                                               | TDP of the CPU                                                                    |
| release_year  | integer  | Year | 2023                                                              | Release year of the CPU                                                           |
| ram           | integer  | GB   | 16                                                                | Amount of DRAM for the bare metal system                                          |
| cpu_make      | string   | Enum | `intel`, `amd`, `ampere` or `nvidia`                              | The make of the CPU. lowercase!                                                   |
| cpu_chips     | integer  | #    | `1` (default), `2`, `4`, `8`                                      | Number of CPU chips. `null` for servers with any amount of chips                  |
| turbo         | boolean  |      | `true` or `false`                                                 | Whether Turbo Boost is enabled on the CPU                                         |
| form_factor   | string   | Enum | `1U`, `2U`, `3U`, `4U`, `5U`, `6U`, `8U`, `10U`, `Tower`, `Blade` | The form factor of the server                                                     |
| vendor        | string   | Enum | `hpe`, `lenovo`, `fujitsu`, `supermicro`, `dell` or `other`       | The vendor of the server                                                          |
| power_profile | string   | Enum | `power-saver`, `balanced` or `performance`                        | Coarse power setting of the system                                                |
| architecture  | string   |      | `haswell`                                                         | __Deprecated__: ignored, the power model does not use the architecture of the CPU |

See the [power model](https://github.com/green-coding-solutions/cloud-energy#readme) for details about the
parameters. A `cpu_chips` amount without servers in the training data is rejected with `422`.

> __CPU values:__ the specifications of Intel, AMD and Ampere processors (cores, threads, base frequency, TDP and
> launch date) are available in [cpu-spec-dataset](https://github.com/felixsteinke/cpu-spec-dataset). Its values
> are per chip, so multiply the cores and threads by `cpu_chips`.

### Response Body

Power Model including an array of power data that describes the watt consumption at different utilization levels.

The utilization values in the array are between `0` and `100` with the step range 5.

```json
{
  "powerModel": "GC XGBoost",
  "sourceUrl": "https://github.com/green-coding-solutions/cloud-energy",
  "powerData": [
    {
      "utilization": 0,
      "watt": 14.133478164672852
    }
  ]
}
```

## Container Image

Published
images: [ghcr.io/felixsteinke/cpu-power-calculator](https://github.com/users/felixsteinke/packages/container/package/cpu-power-calculator)
with one tag per release (e.g. `v2.0`) and `latest` for the newest release.

```shell
docker run -p 8080:8080 --name cpu-power-api ghcr.io/felixsteinke/cpu-power-calculator:latest
```

Local build (requires the checked out submodules):

```shell
docker build -t cpu-power-calculator:local .
docker run -p 8080:8080 --name cpu-power-api cpu-power-calculator:local
```

## Release

Versions follow `vMAJOR.MINOR` (e.g. `v2.0`): __MAJOR__ for breaking API changes or major dependency upgrades, __MINOR__
for updates and fixes.

1. Merge the changes to `main`.
2. Publish a [GitHub Release](https://github.com/felixsteinke/cpu-power-calculator/releases/new) with the tag `v2.0`.
3. The [Docker-Image workflow](.github/workflows/docker-image.yml) builds the image and pushes the tags `v2.0`
   and `latest` (pre-releases only get their version tag). The workflow fails before building if the image `v2.0`
   already exists (published versions are never overwritten).
