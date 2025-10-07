import os

if not os.getenv('ENV'):
	from dotenv import load_dotenv
	load_dotenv()

from application import application


if __name__ == '__main__':
	application.run(host='127.0.0.1', port=8000)

