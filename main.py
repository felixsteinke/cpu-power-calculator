import importlib
from typing import Literal, Optional

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# the power model (git submodule cloud-energy-model), the hyphens in the name prevent a regular import
power_model = importlib.import_module('cloud-energy-model.xgb')


class ArgumentInputModel(BaseModel):
    cpu_freq: Optional[int] = None
    cpu_threads: Optional[int] = None
    cpu_cores: Optional[int] = None
    tdp: Optional[int] = None
    release_year: Optional[int] = None
    ram: Optional[int] = None
    architecture: Optional[str] = Field(default=None, deprecated='Ignored, the power model does not use the architecture')
    cpu_make: Optional[str] = None
    # null trains the model on the servers with any amount of chips
    cpu_chips: Optional[int] = Field(default=1, ge=1)
    turbo: Optional[bool] = None
    form_factor: Optional[Literal['1U', '2U', '3U', '4U', '5U', '6U', '8U', '10U', 'Tower', 'Blade']] = None
    vendor: Optional[Literal['hpe', 'lenovo', 'fujitsu', 'supermicro', 'dell', 'other']] = None
    power_profile: Optional[Literal['power-saver', 'balanced', 'performance']] = None


class PowerConsumptionData(BaseModel):
    utilization: int
    watt: float


class PowerOutputModel(BaseModel):
    powerModel: str = "GC XGBoost"
    sourceUrl: str = "https://github.com/green-coding-solutions/cloud-energy"
    powerData: list[PowerConsumptionData] = Field(default_factory=list)


app = FastAPI()


@app.post('/api/calc-power', response_model=PowerOutputModel)
async def calculate(argsModel: ArgumentInputModel):
    print('Input Arguments: ' + argsModel.model_dump_json())

    # same columns as the command line of cloud-energy-model/xgb.py
    data_frame = pd.DataFrame.from_dict({
        'HW_CPUFreq': [argsModel.cpu_freq],
        'CPUThreads': [argsModel.cpu_threads],
        'CPUCores': [argsModel.cpu_cores],
        'TDP': [argsModel.tdp],
        'Hardware_Availability_Year': [argsModel.release_year],
        'HW_MemAmountGB': [argsModel.ram],
        'CPUMake': [argsModel.cpu_make],
        'FormFactor': [argsModel.form_factor],
        'Vendor': [argsModel.vendor],
        'PowerProfile': [argsModel.power_profile],
        'Turbo': [argsModel.turbo],
        'utilization': [0.0]
    })

    data_frame = pd.get_dummies(data_frame, columns=['CPUMake', 'FormFactor', 'Vendor', 'PowerProfile'])
    data_frame = data_frame.dropna(axis=1)
    try:
        ml_model = power_model.train_model(cpu_chips=argsModel.cpu_chips, Z=data_frame)
    except RuntimeError as error:
        # the training data has no servers with the requested amount of chips
        raise HTTPException(status_code=422, detail=str(error))

    print('Sending following dataframe to model:\n', data_frame)

    predictions_inferred = power_model.infer_predictions(ml_model, data_frame)
    predictions_interpolated = power_model.interpolate_predictions(predictions_inferred)

    response = PowerOutputModel()
    for utilization in range(0, 101, 5):
        response.powerData.append(
            PowerConsumptionData(utilization=utilization, watt=predictions_interpolated[utilization]))
    return response


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8080)
