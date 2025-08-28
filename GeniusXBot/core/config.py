from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import os
import re

from dotenv import load_dotenv

from core.logging import logger


load_dotenv()


class Defaults:
    '''
    Default values for environment variables that used for configuration.
    '''
    REDIS_URL = 'redis://redis:6379'
    DEV = 'no'  # Remove
    DEBUG = 'no'  # Remove
    ENABLE_BLACKLIST = 'no'
    ENABLE_WHITELIST = 'no'
    LEGAL_DOCS = '[Пусто](https://drive.google.com)'


@dataclass
class Hyperlink:
    url: str
    caption: str = 'Тык'

    @staticmethod
    def from_md(markdown_link: str) -> Hyperlink | None:
        '''
        Converts Markdown link to this class' link instance
        
        :param markdown_link: A Markdown link (str)
        '''
        
        match = re.match(r'\[(.+)\]\((.+)\)', markdown_link)
        if match is None:
            return None
        caption, url = match.group(1, 2)
        instance = __class__(caption=caption, url=url)
        return instance


# Settings

# Переделать тернарные операторы на обычный if-else ради повышения
# читаемости кода
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

BOT_TOKEN = os.getenv('BOT_TOKEN')
if BOT_TOKEN is None:
    logger.critical('Bot token not specified')
    raise RuntimeError('Bot token not specified')

REDIS_URL = os.getenv('REDIS_URL', Defaults.REDIS_URL)

# LEGAL_DOCS = os.getenv('LEGAL_DOCS').split(', ')  # type: ignore
_hyperlinks = re.split(', ?', os.getenv('LEGAL_DOCS', Defaults.LEGAL_DOCS))
LEGAL_DOCS = list(map(
    lambda markdown_link: Hyperlink.from_md(markdown_link),
    _hyperlinks
))

ENABLE_BLACKLIST = True if \
    os.getenv('ENABLE_BLACKLIST', Defaults.ENABLE_BLACKLIST) == 'yes' \
        else False
try:
    BLACKLIST = list(map(int, os.getenv('BLACKLIST').split(', ')))  # type: ignore
except AttributeError:
    logger.warning('Failed to read configuration propetry `BLACKLIST`')
    BLACKLIST = []

ENABLE_WHITELIST = True if \
    os.getenv('ENABLE_WHITELIST', Defaults.ENABLE_WHITELIST) == 'yes' \
        else False
# if WL_ENABLED:
#     WHITELIST = list(map(int, os.getenv('WHITELIST').split(', ')))  # type: ignore
# else:
#     WHITELIST = []
try:
    WHITELIST = list(map(int, os.getenv('WHITELIST').split(', ')))  # type: ignore
except AttributeError:
    logger.warning('Failed to read configuration propetry `WHITELIST`')
    WHITELIST = []
# if WHITELIST is None or len(WHITELIST) == 0:
    # raise RuntimeError('Bad configuration')

DB_URL = os.getenv('DB_URL')
if DB_URL is None:
    raise RuntimeError('Database URL not specified')

DEV = True if os.getenv('DEV') == 'yes' else False
if DEV:
    DEBUG = True if os.getenv('DEBUG') == 'yes' else False
else:
    DEBUG = __debug__
if DEBUG is None or DEV is None:
    raise RuntimeError('Bad configuration')

LOCATION_TOKEN = os.getenv('LOCATION_TOKEN')

LOCALES_DIR = PROJECT_ROOT / 'locales'
I18N_DOMAIN = 'messages'
DEFAULT_LOCALE = 'ru'
