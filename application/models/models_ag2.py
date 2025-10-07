from sqlalchemy import Column, Integer, String, Date, DateTime, Boolean, ForeignKey, Float, Time, UniqueConstraint
from datetime import datetime, timedelta
from application import db, application

class AG2Location(db.Model):
    __tablename__ = "ag2_locations"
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

class AG2ApiCall(db.Model):
    __tablename__ = "ag2_api_calls"
    id = Column(Integer, primary_key=True)
    apicall_timestamp = Column(DateTime, nullable=False, unique=True)

class AG2WeatherForecast30mins(db.Model):
    __tablename__ = "ag2_weather_forecasts_30mins"
    __table_args__ = (
        UniqueConstraint('ag2_api_call_id', 'ag2_location_id', 'date_id','period_id',
                        name='unique_ag2_api_call_id_location_id_date_id_fcst_30mins'),
    )
    id = Column(Integer, primary_key=True)
    ag2_api_call_id = Column(Integer, ForeignKey('ag2_api_calls.id'), nullable=False, index=True)
    ag2_location_id = Column(Integer, ForeignKey('ag2_locations.id'), nullable=False, index=True)
    date_id = Column(Integer, nullable=False, index=True)
    period_id = Column(Integer, nullable=False, index=True)

    # Forecast data columns
    t2m=Column(Float)
    dewpoint_2m=Column(Float)
    total_precip=Column(Float)
    ws_10m=Column(Float)
    wdir_10m=Column(Float)
    windgust10m=Column(Float)
    total_cloud_cover=Column(Float)
    swdnb=Column(Float)
    swdnbdn=Column(Float)
    snow_total=Column(Float)

    created_at = Column(DateTime, default=datetime.utcnow() + timedelta(hours=9))
    updated_at = Column(DateTime, default=datetime.utcnow() + timedelta(hours=9), onupdate=datetime.utcnow() + timedelta(hours=9))