import pandas as pd
from datetime import datetime, timedelta, timezone
import os
import json
from application import db
from sqlalchemy import and_, text
from sqlalchemy.dialects.postgresql import insert
from application.models.models_ag2 import AG2Location, AG2ApiCall, AG2WeatherForecast30mins
from application.models.models_openmeteo import OpenMeteoLocation, OpenMeteoApiCall, OpenMeteoWeatherForecastHourly
from application.models.models_owmap import OpenWeatherMapLocation, OpenWeatherMapApiCall, OwmapWeatherForecastHourly
import xarray as xr
import numpy as np

class DatabaseUtils:
    def __init__(self):
        pass
    
    ########################################
    # Session Generation
    ########################################
    @staticmethod
    def generate_session(bind_key):
        engine = db.get_engine(bind=bind_key)
        Session = db.sessionmaker(bind=engine)
        session = Session()
        return session
    
    
#################################################
##              Weather Database               ##
#################################################


# Database Utility Class for local OpenWeatherMap weather data
# Handles: weather stations, weather forecast data

class OpenWeatherMapDatabaseUtils():
    def __init__(self):
        self.locations = self.get_owm_forecast_locations()
        print(f"OpenWeatherMap services initialized with {len(self.locations)} locations: {self.locations['city_name'].tolist()}")
        super().__init__()

    ########################################
    # Query Functions
    ########################################

    @staticmethod
    def get_owm_forecast_locations():
        """
        Fetch OpenWeatherMap weather locations
        Returns a pandas DataFrame with location info.
        """
        engine = db.get_engine(bind='enb_datawarehouse')
        with engine.connect() as conn:
            sql = text("SELECT id, region_id, city_name, latitude, longitude FROM public.owmap_locations")
            result = conn.execute(sql)
            rows = [dict(row._mapping) for row in result]

        df = pd.DataFrame(rows)
        roi = ['Sendai','Tokyo','Nagoya','Osaka','Fukuoka','Hiroshima','Tokushima']
        df = df[df['city_name'].isin(roi)].reset_index(drop=True)

        return df if not df.empty else None
    
    def get_owm_30mins_weather_data_by_date_id(self, dt_date, history):
        print(f"<---Query for OWM weather data with date_id: {dt_date.strftime('%Y%m%d')} - history: {history} - locations count: {len(self.locations)}")
        date_end = dt_date
        date_start = date_end if history == 0 else date_end - timedelta(days=history)
        print(f"date start: {date_start.strftime('%Y%m%d')} - date_end: {date_end.strftime('%Y%m%d')}")

        engine = db.get_engine(bind='enb_datawarehouse')
        with engine.connect() as conn:
            sql = text("""
                SELECT owf.*, owac.apicall_timestamp 
                FROM public.owmap_weather_forecasts_hourly owf
                JOIN public.owmap_api_calls owac ON owf.owmap_api_call_id = owac.id
                WHERE owf.date >= :date_start
                AND owf.date <= :date_end
                AND owf.owmap_location_id IN :location_ids
            """)
            result = conn.execute(sql, {
                "date_start": date_start.strftime('%Y-%m-%d'),
                "date_end": date_end.strftime('%Y-%m-%d'),
                "location_ids": tuple(self.locations['id'].tolist())
            })
            rows = [dict(row._mapping) for row in result]

        df_hourly = pd.DataFrame(rows)
        if df_hourly.empty:
            print("No OWM weather data found for the given date range and locations.")
            return None
        df_30mins = pd.DataFrame()
        df_30mins = df_hourly.copy()
        
        # Keep only 1 day ahead forecast data
        df_30mins['apicall_timestamp'] = pd.to_datetime(df_30mins['apicall_timestamp'], format='%Y-%m-%d %H:%M:%S')
        date_id = pd.to_datetime(df_30mins['date'].astype(str), format='%Y-%m-%d').dt.date
        df_30mins = df_30mins[(date_id - df_30mins['apicall_timestamp'].dt.date) == timedelta(days=1)]
        df_30mins['date_id'] = pd.to_datetime(df_30mins['date'].astype(str), format='%Y-%m-%d').dt.strftime('%Y%m%d').astype(int)
        
        print(f"    Filtered to {len(df_30mins)} rows of 1-day-ahead OWM hourly data")
        
        # Interpolate to 30mins data
        continuous_cols = ['temp', 'feels_like', 'pressure', 'humidity', 'dew_point', 'uvi', 'clouds', 'wind_speed', 'wind_gust', 'wind_deg']
        df_30mins = df_30mins[['owmap_location_id','owmap_api_call_id','date_id','hour'] + continuous_cols + ['apicall_timestamp']]
        df_30mins['datetime'] = pd.to_datetime(df_30mins['date_id'].astype(str), format='%Y%m%d') + pd.to_timedelta(df_30mins['hour'], unit='h')
        df_30mins = df_30mins.set_index(['owmap_location_id', 'owmap_api_call_id', 'datetime'])
        def interpolate_group(group):
            group = group.droplevel([0,1])  # Drop MultiIndex to leave only datetime for resample
            interpolated = group.resample('30min').interpolate('linear').round(3)
            interpolated.loc[interpolated.index[-1] + pd.Timedelta('30 min')] = interpolated.iloc[-1]
            interpolated['period_id'] = interpolated.index.hour * 2 + interpolated.index.minute // 30 + 1
            return interpolated
        df_30mins = (
            df_30mins.groupby(level=['owmap_location_id', 'owmap_api_call_id'], group_keys=True)
            .apply(interpolate_group)
        )
        df_30mins = df_30mins.reset_index()
        df_30mins = df_30mins.drop(columns=['owmap_api_call_id', 'datetime', 'hour'], axis=1)
        # Rearrange columns
        df_30mins['region_id'] = df_30mins['owmap_location_id'].map(self.locations.set_index('id')['region_id'])
        df_30mins = df_30mins[['owmap_location_id', 'region_id', 'date_id', 'period_id', 'apicall_timestamp'] + continuous_cols]
        print(f"    Resampled to {len(df_30mins)} rows of 30-min OWM data")
    
        return df_30mins
    
class OpenMeteoDatabaseUtils(DatabaseUtils):
    def __init__(self):
        self.locations = self.get_open_meteo_forecast_locations()
        print(f"OpenMeteo services initialized with {len(self.locations)} locations: {self.locations['city_name'].tolist()}")
        super().__init__()

    #######################################
    # Query Functions
    ########################################

    @staticmethod
    def get_open_meteo_forecast_locations():
        session = DatabaseUtils.generate_session(bind_key="solar_fcst_prod")
        locations = session.query(
            OpenMeteoLocation.id,
            OpenMeteoLocation.region_id,
            OpenMeteoLocation.city_name,
            OpenMeteoLocation.latitude,
            OpenMeteoLocation.longitude
        ).all()
        session.close()

        if not locations:
            return None
        df = pd.DataFrame(locations)
        roi = ['Sendai','Tokyo','Nagoya','Osaka','Fukuoka','Hiroshima','Tokushima']
        df = df[df['city_name'].isin(roi)].reset_index(drop=True)

        return df if not df.empty else None
    
    def get_open_meteo_30mins_weather_data_by_date_id(self, dt_date, history):
        print(f"<---Query for OpenMeteo weather data with date_id: {dt_date.strftime('%Y%m%d')} - history: {history} - locations count: {len(self.locations)}")
        
        date_end = dt_date
        date_start = date_end if history == 0 else date_end - timedelta(days=history)
        print(f"    Date start: {date_start.strftime('%Y%m%d')} - date_end: {date_end.strftime('%Y%m%d')}")
        
        session = DatabaseUtils.generate_session(bind_key="solar_fcst_prod")
        data = session.query(
            OpenMeteoWeatherForecastHourly.openmeteo_api_call_id,
            OpenMeteoWeatherForecastHourly.openmeteo_location_id,
            OpenMeteoWeatherForecastHourly.date_id,
            OpenMeteoWeatherForecastHourly.hour,
            OpenMeteoWeatherForecastHourly.temperature_2m,
            OpenMeteoWeatherForecastHourly.relative_humidity_2m,
            OpenMeteoWeatherForecastHourly.cloud_cover,
            OpenMeteoWeatherForecastHourly.shortwave_radiation,
            OpenMeteoWeatherForecastHourly.direct_radiation,
            OpenMeteoWeatherForecastHourly.direct_normal_irradiance,
            OpenMeteoWeatherForecastHourly.diffuse_radiation,
            OpenMeteoWeatherForecastHourly.weather_code,
            OpenMeteoApiCall.apicall_timestamp # join apicall_timestamp
        ).join(
            OpenMeteoApiCall,
            OpenMeteoWeatherForecastHourly.openmeteo_api_call_id == OpenMeteoApiCall.id
        ).filter(
            OpenMeteoWeatherForecastHourly.date_id >= date_start.strftime('%Y%m%d'),
            OpenMeteoWeatherForecastHourly.date_id <= date_end.strftime('%Y%m%d'),
            OpenMeteoWeatherForecastHourly.openmeteo_location_id.in_(self.locations['id'].tolist())
        ).all()
        session.close()
        if not data:
            return None
        df_data = pd.DataFrame(data)
        print(f"    Retrieved {len(df_data)} rows of OpenMeteo hourly data from DB")
        if df_data.empty:
            print("Warning: No data retrieved from the database query. Skipping CSV save.")
            return None

        # Keep only 1 day ahead forecast data
        df_data['apicall_timestamp'] = pd.to_datetime(df_data['apicall_timestamp'], format='%Y-%m-%d %H:%M:%S')
        date_id = pd.to_datetime(df_data['date_id'].astype(str), format='%Y%m%d').dt.date
        df_data = df_data[(date_id - df_data['apicall_timestamp'].dt.date) == timedelta(days=1)]
        print(f"    Filtered to {len(df_data)} rows of 1-day-ahead OpenMeteo hourly data")


        # Interpolate to 30mins data
        continuous_cols = ['temperature_2m', 'relative_humidity_2m', 'cloud_cover', 'shortwave_radiation', 'direct_radiation', 'direct_normal_irradiance', 'diffuse_radiation']
        df_data['datetime'] = pd.to_datetime(df_data['date_id'].astype(str), format='%Y%m%d') + pd.to_timedelta(df_data['hour'], unit='h')
        df_data = df_data.set_index(['openmeteo_location_id', 'openmeteo_api_call_id', 'datetime'])
        def interpolate_group(group):
            group = group.droplevel([0,1])  # Drop MultiIndex to leave only datetime for resample
            interpolated = group.resample('30min').interpolate('linear').round(3)
            interpolated.loc[interpolated.index[-1] + pd.Timedelta('30 min')] = interpolated.iloc[-1]
            interpolated['period_id'] = interpolated.index.hour * 2 + interpolated.index.minute // 30 + 1
            return interpolated
        df_30min = (
            df_data.groupby(level=['openmeteo_location_id', 'openmeteo_api_call_id'], group_keys=True)
            .apply(interpolate_group)
        )
        df_30min = df_30min.reset_index()
        df_30min = df_30min.drop(columns=['openmeteo_api_call_id', 'datetime', 'hour'], axis=1)
        df_30min['region_id'] = df_30min['openmeteo_location_id'].map(self.locations.set_index('id')['region_id'])
        # Rearrange columns
        df_30min = df_30min[['openmeteo_location_id', 'region_id', 'date_id', 'period_id', 'apicall_timestamp'] + continuous_cols + ['weather_code']]
        print(f"    Resampled to {len(df_30min)} rows of 30-min OpenMeteo data")

        return df_30min
    
class AG2DatabaseUtils(DatabaseUtils):
    def __init__(self):
        self.locations = self.get_ag2_forecast_locations()
        print(f"AG2 services initialized with {len(self.locations)} locations: {self.locations['city_name'].tolist()}")
        super().__init__()

    ########################################
    # Query Functions
    ########################################

    @staticmethod
    def get_ag2_forecast_locations():
        session = DatabaseUtils.generate_session(bind_key="remote_ag2")
        locations = session.query(
            AG2Location.id,
            AG2Location.region_id,
            AG2Location.city_name,
            AG2Location.latitude,
            AG2Location.longitude
        ).all()
        session.close()

        if not locations:
            return None
        df = pd.DataFrame(locations)
        roi = ['Sendai','Tokyo','Nagoya','Osaka','Fukuoka','Hiroshima','Tokushima']
        df = df[df['city_name'].isin(roi)].reset_index(drop=True)

        return df if not df.empty else None
    
    
    def load_netcdf_from_local(self, D_date_id, H_hour_id):
        local_dir = "F:\\Workspace\\qenest\\ag2_NetCDF\\download-data"
        file_name = f"extracted_graflr_4km_data_DT{D_date_id}_IH{H_hour_id}.nc"
        
        ftp_list_files = os.listdir(local_dir)
        if file_name not in ftp_list_files:
            print(f"    File {file_name} not found in {local_dir}!")
            prev_even_H_hour_id = int(H_hour_id) - 2
            # find the nearest available file
            while prev_even_H_hour_id >= 0:
                alt_file_name = f"extracted_graflr_4km_data_DT{D_date_id}_IH{prev_even_H_hour_id:02d}.nc"
                if alt_file_name in ftp_list_files:
                    file_name = alt_file_name
                    print(f"    Using nearest available file {file_name} instead.")
                    break
                prev_even_H_hour_id -= 2
            else:
                print(f"    No suitable alternative file found for date {D_date_id} and hour {H_hour_id}.")
                return None
        
        try:
            print(f"    Loading NetCDF file {file_name} from {local_dir}...")
            ds = xr.open_dataset(f"{local_dir}/{file_name}")
            return ds
        except Exception as e:
            print(f"Error loading NetCDF file {file_name}: {e}")
            return None
        
    def find_nearest_site(self, xr_data, target_lat, target_lon):
        # Get site coordinates
        lats = xr_data['lat_site'].values
        lons = xr_data['lon_site'].values
        # Option to choose distance method
        def euclidean(lat1, lon1, lat2, lon2):
            return np.sqrt((lat2 - lat1)**2 + (lon2 - lon1)**2)

        def haversine(lat1, lon1, lat2, lon2):
            R = 6371.0  # Earth radius in km
            lat1_rad = np.radians(lat1)
            lon1_rad = np.radians(lon1)
            lat2_rad = np.radians(lat2)
            lon2_rad = np.radians(lon2)
            dlat = lat2_rad - lat1_rad
            dlon = lon2_rad - lon1_rad
            a = np.sin(dlat / 2.0)**2 + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon / 2.0)**2
            c = 2 * np.arcsin(np.sqrt(a))
            return R * c

        # Default method is 'euclidean', can be changed to 'haversine'
        method = 'haversine'  # Change to 'haversine' if needed

        if method == 'haversine':
            distances = haversine(target_lat, target_lon, lats, lons)
        else:
            distances = euclidean(target_lat, target_lon, lats, lons)
        
        # Find the index of minimum distance
        site_index = np.argmin(distances)
        min_distance = distances[site_index]
        
        actual_lat = lats[site_index]
        actual_lon = lons[site_index]
        
        return site_index, min_distance, actual_lat, actual_lon
    
    def _extract_single_site_data(self, xr_data, target_lat, target_lon, city_name=None):
        # Find nearest site
        site_idx, distance, actual_lat, actual_lon = self.find_nearest_site(xr_data, target_lat, target_lon)
        print(f"   {'City: ' + city_name if city_name else 'Location'}")
        print(f"   Target coordinates: lat={target_lat:.4f}, lon={target_lon:.4f}")
        print(f"   Nearest site index: {site_idx} with coordinates: lat={actual_lat:.4f}, lon={actual_lon:.4f}")
        
        # Extract time stamps
        time_data = xr_data['time'].values

        # Extract weather variables for this site
        site_data = {
            'city_name': city_name,
            'site_index': site_idx,
            'target_lat': target_lat,
            'target_lon': target_lon,
            'actual_lat': actual_lat,
            'actual_lon': actual_lon,
            'distance_deg': distance,
            'distance_km': distance * 111,  # Rough conversion
            'time_data': time_data
        }
        
        # Extract all weather variables
        weather_vars = ['t2m', 'dewpoint_2m', 'total_precip', 'ws_10m', 'wdir_10m', 
                'windgust10m', 'total_cloud_cover', 'swdnb', 'swdnbdn', 'snow_total']
        
        for var_name in weather_vars:
            if var_name in xr_data.variables:
                var_data = xr_data[var_name][:, site_idx].values
                site_data[var_name] = var_data
                
                # Add units if available
                if hasattr(xr_data[var_name], 'units'):
                    site_data[f'{var_name}_units'] = xr_data[var_name].units
                    
        print(f"   Forcast start {site_data['time_data'][0]} - end {site_data['time_data'][-1]} with {len(site_data['time_data'])} steps")
        
        return site_data
    
    # Extract data for all locations
    def extract_all_locations_data(self, xr_data, locations_df):
        all_locations_data = []

        print("=" * 50)
        print("EXTRACTING DATA FOR ALL LOCATIONS:")
        print("=" * 50)

        for idx, loc_row in locations_df.iterrows():
            print(f"\n  Extracting {loc_row['city_name']}...")

            loc_data = self._extract_single_site_data(
                xr_data,
                loc_row['latitude'], 
                loc_row['longitude'],
                loc_row['city_name']
            )

            all_locations_data.append(loc_data)

        return all_locations_data    

    def postprocessing_ag2_data(self, all_locations_data, locations_df):
        master_df = pd.DataFrame()

        for loc_data in all_locations_data:
            df = pd.DataFrame(loc_data)

            weather_vars = ['t2m', 'dewpoint_2m', 'total_precip', 'ws_10m', 'wdir_10m', 
                'windgust10m', 'total_cloud_cover', 'swdnb', 'swdnbdn', 'snow_total']

            # Convert temperature from Kelvin to Celsius
            if 't2m' in df.columns:
                df['t2m'] = df['t2m'] - 273.15
            if 'dewpoint_2m' in df.columns:
                df['dewpoint_2m'] = df['dewpoint_2m'] - 273.15
            # round to 3 decimal places
            df[weather_vars] = df[weather_vars].round(3)
            

            # Decode bytes to string before converting to datetime
            df['time_data'] = pd.to_datetime(df['time_data'].apply(lambda x: x.decode('utf-8').strip() if isinstance(x, bytes) else x))
            # Add 9 hours to convert UTC to JST
            df['time_data_JST'] = df['time_data'] + pd.Timedelta(hours=9)
            df['date_id'] = df['time_data_JST'].dt.strftime('%Y%m%d')
            # Create period_id as 1-48 for each 30min interval in a day
            df['period_id'] = ((df['time_data_JST'].dt.hour * 60 + df['time_data_JST'].dt.minute) // 30 + 1).astype(int)

            # Map city_name_x to ag2_location_id using locations_df
            city_to_id = dict(zip(locations_df['city_name'], locations_df['id']))
            df['ag2_location_id'] = df['city_name'].map(city_to_id)

            df['region_id'] = df['ag2_location_id'].map(self.locations.set_index('id')['region_id'])
            # Reorder columns
            desired_order = ['ag2_location_id','region_id','date_id','period_id'] + weather_vars

            master_df = pd.concat([master_df, df[desired_order]], ignore_index=True)

        return master_df

    def get_ag2_30mins_weather_data_by_date_id(self, dt_date, history, forecast_hour='06'):
        print(f"<---Query for AG2 weather data with date_id: {dt_date.strftime('%Y%m%d')} - history: {history} - locations count: {len(self.locations)}")
        
        if forecast_hour not in ['06', '14', '17']:
            print(f"Error: Invalid forecast_hour {forecast_hour}. Must be one of '06', '14', '17'.")
            return None
        
        # #Convert H_hour_id from JST to UTC
        # if forecast_hour == '06':
        #     H_hour_id = '18'
        # elif forecast_hour == '14':
        #     H_hour_id = '02'
        # elif forecast_hour == '17':
        #     H_hour_id = '04'
            
        forecast_hours = ['06', '14', '17']
        H_hour_ids = ['18', '02', '04']
        
        master_df = pd.DataFrame()
        
        date_end = dt_date
        date_start  = dt_date if history == 0 else dt_date - timedelta(days=history)
        
        for H_hour_id in H_hour_ids:
            for date in pd.date_range(start=date_start, end=date_end):
                if H_hour_id == '18':
                    D_date_id = (date - timedelta(days=2)).strftime('%Y%m%d')
                else:
                    D_date_id = (date - timedelta(days=1)).strftime('%Y%m%d')
                # file_name = f"AG2_{D_date_id}_{H_hour_id}00_000.nc"
                # print(f"Processing file: {file_name}")
                xr_data = self.load_netcdf_from_local(D_date_id, H_hour_id)
                
                # Check if NetCDF data was successfully loaded
                if xr_data is not None:
                    all_locations_data = self.extract_all_locations_data(xr_data, self.locations)
                    df_processed = self.postprocessing_ag2_data(all_locations_data, self.locations)
                    #filter for the 1-day ahead forecast only
                    df_processed = df_processed[df_processed['date_id'] == date.strftime('%Y%m%d')]
                    print(f"    Processed {len(df_processed)} rows of AG2 data for date {date.strftime('%Y%m%d')}")
                    if H_hour_id == '18':
                        df_processed['apicall_hour_id'] = '06'
                    elif H_hour_id == '02':
                        df_processed['apicall_hour_id'] = '14'
                    elif H_hour_id == '04':
                        df_processed['apicall_hour_id'] = '17'
                    master_df = pd.concat([master_df, df_processed], ignore_index=True)
                else:
                    print(f"    Skipping date {D_date_id} - NetCDF file not available")
        
        
        
        if master_df.empty:
            print("No AG2 data was processed - all NetCDF files were missing")
            return None
            
        return master_df
    
#################################################
##             Generation Database             ##
#################################################

class GenerationDatabaseUtils():
    def __init__(self):
        print(f"Generation data services initialized")
        super().__init__()


    def get_generation_data_by_customer_type_id(self, dt_date, history, customer_type_id):
        print(f"<---Query for generation data with start_date: {dt_date.strftime('%Y%m%d')} - history: {history} - customer_type_id: {customer_type_id}")
        date_end = dt_date
        date_start = date_end if history == 0 else date_end - timedelta(days=history)
        print(f"date start: {date_start.strftime('%Y%m%d')} - date_end: {date_end.strftime('%Y%m%d')}")
        
        engine = db.get_engine(bind='solar_fcst_prod')
        with engine.connect() as conn:
            sql = text("""
                SELECT * 
                FROM public.solar_generations_aggregated
                WHERE date_id >= :date_start
                AND date_id <= :date_end
                AND customer_type_id = :customer_type_id
            """)
            result = conn.execute(sql, {
                "date_start": date_start.strftime('%Y%m%d'),
                "date_end": date_end.strftime('%Y%m%d'),
                "customer_type_id": customer_type_id
            })
            rows = [dict(row._mapping) for row in result]

        if not rows:
            print("No generation data found for the given date range and customer_type_id.")
            return None
        df_generation = pd.DataFrame(rows)
        return df_generation
