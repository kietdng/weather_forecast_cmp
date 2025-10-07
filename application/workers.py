import os
from flask import request
from flask_restx import abort


def setup_config():
	from application import application
	try:
		print(f"Setting up config for {os.environ['ENV']} environment...")

		if os.environ['ENV'] == 'dev':
			application.config.from_object("config.DevelopmentConfig")
		elif os.environ['ENV'] == 'stg':
			application.config.from_object("config.StagingConfig")
		elif os.environ['ENV'] == 'prod':
			application.config.from_object("config.ProductionConfig")
		print(f"Successfully set up config for {os.environ['ENV']} environment.")

		root_folder = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
		instance_folder = os.path.join(root_folder, 'instance')
		if not os.path.exists(instance_folder):
			os.makedirs(instance_folder)
			print(f"Created instance folder at {instance_folder}")

		config_file = f"config_{os.environ['ENV']}.py"
		instance_config_filepath = os.path.join(instance_folder, config_file)
		if not os.path.exists(instance_config_filepath):
			print(f"Config file {config_file} not found in instance folder. Downloading from S3 bucket...")
			from .helpers import get_config_files_from_s3, download_data_from_s3
			files = get_config_files_from_s3()
			for file in files:
				filename = file.split('/')[-1]
				local_filepath = os.path.join(instance_folder, filename)
				download_data_from_s3(s3_filepath=file, data_filepath=local_filepath)
				print(f"Downloaded config file {filename} from S3 bucket.")

		application.config.from_pyfile(config_file)
		print(f"Successfully loaded config file {config_file}.")

	except Exception as e:
		raise e


# API key authentication decorator
def api_key_required(func):
	def wrapper(*args, **kwargs):
		key = request.headers.get('API-Key')
		if key:
			key_matches = key == os.environ['API_KEY']
			if key_matches:
				return func(*args, **kwargs)
		abort(401, 'Unauthorized access. Please provide a valid API key.')

	return wrapper

