from sqlalchemy.orm import relationship
from sqlalchemy import Column, Float, Integer, String, DateTime, Date, Boolean, ForeignKey, UniqueConstraint
from datetime import datetime, timedelta
from application import db, application


# =============================================================================================
class OpenWeatherMapLocation(db.Model):
	__tablename__ = "owmap_locations"
	id = Column(Integer, primary_key=True)
	city_name = Column(String(25), nullable=False, unique=True)
	latitude = Column(Float)
	longitude = Column(Float)
	region_id = Column(Integer, ForeignKey('dim_regions.id'), nullable=False)
	created_at = Column(DateTime, default=datetime.utcnow())
	updated_at = Column(DateTime, default=datetime.utcnow(), onupdate=datetime.utcnow())
	# hourly_weather_data = relationship('OwmapHourlyWeatherData', backref='owmap_location')
	# daily_weather_forecasts = relationship('OwmapDailyWeatherForecasts', backref='owmap_location')
	def __repr__(self): return f"{'{:9}'.format(self.city_name.title())} | lat:{self.latitude} | lon:{self.longitude}"


class OpenWeatherMapApiCall(db.Model):
	__tablename__ = "owmap_api_calls"
	id = Column(Integer, primary_key=True)
	apicall_timestamp = Column(DateTime, nullable=False, unique=True)
	forecast_files = relationship('OwmapWeatherForecastFile', backref='owmap_api_call')


class OwmapWeatherForecastFile(db.Model):
	__tablename__ = "owmap_weather_forecast_files"
	id = Column(Integer, primary_key=True)
	apicall_id = Column(Integer, ForeignKey('owmap_api_calls.id'), nullable=False)
	owmap_location_id = Column(Integer, ForeignKey('owmap_locations.id'), nullable=False)
	data_type = Column(String(10), nullable=False)
	resolution = Column(String(10), default=None)
	file_path = Column(String(1000), nullable=False, unique=True)
	created_at = Column(DateTime, default=datetime.utcnow())
	updated_at = Column(DateTime, default=datetime.utcnow(), onupdate=datetime.utcnow())


class OwmapWeatherForecastHourly(db.Model):
	__tablename__ = "owmap_weather_forecasts_hourly"
	__table_args__ = (
		UniqueConstraint('owmap_api_call_id', 'owmap_location_id', 'dt',
						name='unique_owmap_api_call_id_location_id_dt_fcst_hourly'),
	)
	id = Column(Integer, primary_key=True)
	owmap_api_call_id = Column(Integer, ForeignKey('owmap_api_calls.id'), nullable=False, index=True)
	owmap_location_id = Column(Integer, ForeignKey('owmap_locations.id'), nullable=False, index=True)
	dt = Column(Integer, nullable=False)
	date = Column(Date, nullable=False, index=True)
	hour = Column(Integer, nullable=False, index=True)
	temp = Column(Float)
	feels_like = Column(Float)
	pressure = Column(Float)
	humidity = Column(Float)
	dew_point = Column(Float)
	uvi = Column(Float)
	clouds = Column(Float)
	visibility = Column(Float)
	wind_speed = Column(Float)
	wind_deg = Column(Float)
	wind_gust = Column(Float)
	weather_id = Column(String(5), index=True)
	weather_main = Column(String(50))
	weather_description = Column(String(50))
	weather_icon = Column(String(10))
	created_at = Column(DateTime, default=datetime.utcnow())
	updated_at = Column(DateTime, default=datetime.utcnow(), onupdate=datetime.utcnow())


class OwmapWeatherForecastDaily(db.Model):
	__tablename__ = "owmap_weather_forecasts_daily"
	__table_args__ = (
		UniqueConstraint('owmap_api_call_id', 'owmap_location_id', 'dt',
						name='unique_owmap_api_call_id_location_id_dt_fcst_daily'),
	)
	id = Column(Integer, primary_key=True)
	owmap_api_call_id = Column(Integer, ForeignKey('owmap_api_calls.id'), nullable=False, index=True)
	owmap_location_id = Column(Integer, ForeignKey('owmap_locations.id'), nullable=False, index=True)
	dt = Column(Integer, nullable=False)
	date = Column(Date, nullable=False, index=True)
	sunrise = Column(Integer)
	sunset = Column(Integer)
	moonrise = Column(Integer)
	moonset = Column(Integer)
	moon_phase = Column(Float)
	temp_morn = Column(Float)
	temp_day = Column(Float)
	temp_eve = Column(Float)
	temp_night = Column(Float)
	temp_min = Column(Float)
	temp_max = Column(Float)
	feels_like_morn = Column(Float)
	feels_like_day = Column(Float)
	feels_like_eve = Column(Float)
	feels_like_night = Column(Float)
	pressure = Column(Float)
	humidity = Column(Float)
	dew_point = Column(Float)
	uvi = Column(Float)
	clouds = Column(Float)
	wind_speed = Column(Float)
	wind_deg = Column(Float)
	wind_gust = Column(Float)
	pop = Column(Float)
	snow = Column(Float)
	rain = Column(Float)
	weather_id = Column(String(5), index=True)
	weather_main = Column(String(50))
	weather_description = Column(String(50))
	weather_icon = Column(String(10))
	summary = Column(String(200))
	created_at = Column(DateTime, default=datetime.utcnow())
	updated_at = Column(DateTime, default=datetime.utcnow(), onupdate=datetime.utcnow())


