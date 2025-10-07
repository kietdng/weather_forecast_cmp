from flask import Flask

from .extensions import api, db
from .workers import setup_config


application = Flask(__name__, instance_relative_config=True)
setup_config()

api.init_app(
	application,
	title="OpenWeather data aggregation API",
	description="API microservice for weather data aggregation.",
)

db.init_app(application)

from .resources import *