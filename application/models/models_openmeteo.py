from sqlalchemy import Column, Integer, String, Date, DateTime, Boolean, ForeignKey, Float, Time, UniqueConstraint
from datetime import datetime, timedelta
from application import db, application


class OpenMeteoLocation(db.Model):
    __tablename__ = "openmeteo_locations"
    id = Column(Integer, primary_key=True)
    city_name = Column(String(25), nullable=False, unique=True)
    latitude = Column(Float)
    longitude = Column(Float)
    region_id = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow() + timedelta(hours=9))
    updated_at = Column(DateTime, default=datetime.utcnow() + timedelta(hours=9), onupdate=datetime.utcnow() + timedelta(hours=9))

    def __repr__(self): return f"{'{:9}'.format(self.city_name.title())} | lat:{self.latitude} | lon:{self.longitude}"
    # relationships
    # weather_forecast_hourly = db.relationship('OpenMeteoWeatherForecastHourly', backref='weather_station', lazy=True)

class OpenMeteoApiCall(db.Model):
    __tablename__ = "openmeteo_api_calls"
    id = Column(Integer, primary_key=True)
    apicall_timestamp = Column(DateTime, nullable=False, unique=True)

class OpenMeteoWeatherForecastHourly(db.Model):
    __tablename__ = "openmeteo_weather_forecasts_hourly"
    __table_args__ = (
        UniqueConstraint('openmeteo_api_call_id', 'openmeteo_location_id', 'date_id','hour',
                        name='unique_openmeteo_api_call_id_location_id_date_id_fcst_hourly'),
    )
    id = Column(Integer, primary_key=True)
    openmeteo_api_call_id = Column(Integer, ForeignKey('openmeteo_api_calls.id'), nullable=False, index=True)
    openmeteo_location_id = Column(Integer, ForeignKey('openmeteo_locations.id'), nullable=False, index=True)
    date_id = Column(Integer, nullable=False, index=True)
    hour = Column(Integer, nullable=False, index=True)

    # Forecast data columns
    temperature_2m = Column(Float)
    relative_humidity_2m = Column(Float)
    uv_index = Column(Float)
    cloud_cover = Column(Float)
    shortwave_radiation = Column(Float)
    direct_radiation = Column(Float)
    direct_normal_irradiance = Column(Float)
    diffuse_radiation = Column(Float)
    weather_code = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow() + timedelta(hours=9))
    updated_at = Column(DateTime, default=datetime.utcnow() + timedelta(hours=9), onupdate=datetime.utcnow() + timedelta(hours=9))
