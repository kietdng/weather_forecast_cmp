# from solar_application.extensions import api
from application.extensions import api
from flask_restx.fields import String, Integer, Boolean
from flask_restx import fields


forecast_model = api.model("ForecastDataModel", {
    "date_id": Integer(description="The target date for generating forecast data (format: YYYYmmdd)", required=False, example=20250801),
    "training_window": Integer(description="The number of days for training data (default 3)", required=False, example=1),
    "forecast_horizon": Integer(description="The number of days ahead for prediction (default 1)", required=False, example=1),
    "model_id": String(description="The id of the model to be used for training and prediction", required=True, example="1"),
    "ioe_dev_ids": String(description="The ids of the groups to be used for training and prediction (comma-separated)", required=False, example="180"),
    "is_backtest": Boolean(description="Flag to indicate if the forecast is for backtesting", required=False, example=False),
})


forecast_period_model = api.model("ForecastPeriodModel", {
    "date_id": Integer(description="The current date for generating forecast data (format: YYYYmmdd)", required=False, example=20250801),
    "training_window": Integer(description="The number of days for training data (default 3)", required=False, example=3),
    "forecast_horizon_periods": Integer(description="The number of periods ahead for prediction (default 48)", required=False, example=48),
    "model_id": String(description="The id of the model to be used for training and prediction", required=True, example="1"),
    "ioe_dev_ids": String(description="The ids of the groups to be used for training and prediction (comma-separated)", required=False, example="106,180")
})

model_forecasted_data = api.model("ModelForecastedData", {
    "model_id": String(description="The id of the model used for getting historical data", required=True, example="1"),
    "date_id": Integer(description="The end date for getting historical data (format: YYYYmmdd)", required=False, example=20250801),
    "history": Integer(description="The number of days before the historical data (default 1)", required=False, example=1),
    "ioe_dev_id": String(description="The id of the group used for getting historical data", required=False, example="180"),
})

main_forecast_model = api.model("MainForecastDataModel", {
    "date_id": Integer(description="The target date for generating forecast data (format: YYYYmmdd)", required=True, example=20250801),
    "training_window": Integer(description="The number of days for training data (default 30)", required=False, example=30),
    "forecast_horizon": Integer(description="The number of days ahead for prediction (default 1)", required=False, example=1),
    "model_id": String(description="The id of the model to be used for training and prediction", required=True, example="15")
})
