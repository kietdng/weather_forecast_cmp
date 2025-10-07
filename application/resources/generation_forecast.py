from flask_restx import Resource, Namespace
import json
import pandas as pd
from flask import request, jsonify
from application.workers import api_key_required
from application.services.generation_forecast_service import GenerationForecastService

ns_generation_forecast = Namespace('Generation Forecast',
                                        path='generation-forecast/',
                                        description='api endpoints for generation forecast')

@ns_generation_forecast.route('/forecast/')
class GenerationForecast(Resource):
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.generation_forecast_service = GenerationForecastService()
    
    # @api_key_required
    def get(self):
        print("[GET-API] Generation forecast")
        self.generation_forecast_service.make_forecast()

        return {"message": "Generation forecast API is working"}, 200