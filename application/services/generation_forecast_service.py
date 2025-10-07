import pandas as pd
from datetime import datetime, timedelta, timezone
import time
import json
import numpy as np
# import xgboost as xgb
from sklearn.ensemble import RandomForestRegressor
from flask import request
from application.services.database_utils import OpenWeatherMapDatabaseUtils, OpenMeteoDatabaseUtils, AG2DatabaseUtils, GenerationDatabaseUtils

class GenerationForecastService(OpenWeatherMapDatabaseUtils, OpenMeteoDatabaseUtils, AG2DatabaseUtils, GenerationDatabaseUtils):
    def __init__(self):
        super(GenerationForecastService, self).__init__()
        
    def make_forecast(self, model_data=None):
        print("[SERVICE] Making generation forecast...")
        
        return None