from flask_restx import Resource, Namespace
import json
import pandas as pd
from flask import request, jsonify
from application.workers import api_key_required
from application.services.generation_forecast_service import GenerationForecastService

ns_test_weather_db = Namespace('Test Weather Database',
                                        path='test-weather-db/',
                                        description='api endpoints for test weather database')

@ns_test_weather_db.route('/test/<int:date_id>/<int:history>')
class TestWeatherDatabase(Resource):
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.generation_forecast_service = GenerationForecastService()
    
    # @api_key_required
    def get(self,date_id, history):
        dt_date = pd.to_datetime(date_id, format='%Y%m%d')
        df_owm = self.generation_forecast_service.get_owm_30mins_weather_data_by_date_id(dt_date, history)
        df_om = self.generation_forecast_service.get_open_meteo_30mins_weather_data_by_date_id(dt_date, history)
        
        df_owm.to_csv(f"owm_test_db_{date_id}_{history}.csv", index=False)
        df_om.to_csv(f"om_test_db_{date_id}_{history}.csv", index=False)
        

        return {"message": f"Test weather database API is working"}, 200