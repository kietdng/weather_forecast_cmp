from flask_restx import Resource, Namespace
import json
import pandas as pd
from flask import request, jsonify
from application.workers import api_key_required
from application.services.generation_forecast_service import GenerationForecastService

ns_test_generation_db = Namespace('Test Generation Database',
                                        path='test-generation-db/',
                                        description='api endpoints for test generation database')

@ns_test_generation_db.route('/test/<int:date_id>/<int:history>/<int:customer_type_id>')
class TestGenerationDatabase(Resource):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.generation_forecast_service = GenerationForecastService()
    
    # @api_key_required
    def get(self,date_id, history, customer_type_id):
        dt_date = pd.to_datetime(date_id, format='%Y%m%d')

        df_generation = self.generation_forecast_service.get_generation_data_by_customer_type_id(dt_date, history, customer_type_id)
        df_generation.to_csv(f"test_generation_{date_id}_{history}_{customer_type_id}.csv", index=False)

        return {"message": f"Test generation database API is working"}, 200