from __future__ import annotations
import os

from dotenv import load_dotenv


load_dotenv()


class Defaults:
    '''
    Default values for environment variables that used for configuration.
    '''
    LOGGING_LEVEL = 'INFO'
    LOG_TO_FILE = 'no'


LOGGING_LEVEL = os.getenv(
    'LOGGING_LEVEL', Defaults.LOGGING_LEVEL
).upper()
# LOG_TO_FILE = True if os.getenv('LOG_TO_FILE', Defaults.LOG_TO_FILE) == 'yes' else False
