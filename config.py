import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))


def _env_flag(name):
    return os.environ.get(name, '').strip().lower() in ('1', 'true', 'yes')


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'you-will-never-guess'
    SERVER_NAME = os.environ.get('SERVER_NAME')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', '').replace(
        'postgres://', 'postgresql://') or \
        'sqlite:///' + os.path.join(basedir, 'app.db')
    LOG_TO_STDOUT = os.environ.get('LOG_TO_STDOUT')
    MAIL_SERVER = os.environ.get('MAIL_SERVER')
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 25)
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS') is not None
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    ADMINS = ['your-email@example.com']
    LANGUAGES = ['en', 'es']
    MS_TRANSLATOR_KEY = os.environ.get('MS_TRANSLATOR_KEY')
    ELASTICSEARCH_URL = os.environ.get('ELASTICSEARCH_URL')
    REDIS_URL = os.environ.get('REDIS_URL') or 'redis://'
    POSTS_PER_PAGE = 25
    # Lab 10: Sentry runtime monitoring. The DSN is read only from the
    # environment (or the git-ignored .env file); Sentry stays disabled
    # when SENTRY_DSN is not set.
    SENTRY_DSN = os.environ.get('SENTRY_DSN')
    SENTRY_ENVIRONMENT = os.environ.get('SENTRY_ENVIRONMENT') or 'lab'
    SENTRY_RELEASE = os.environ.get('SENTRY_RELEASE') or \
        'microblog@v1.0-lab10'
    SENTRY_TRACES_SAMPLE_RATE = float(
        os.environ.get('SENTRY_TRACES_SAMPLE_RATE') or 0.1)
    # Lab 10: /sentry-debug and /lab10/* error routes, disabled by default.
    LAB10_ENABLE_TEST_ROUTES = _env_flag('LAB10_ENABLE_TEST_ROUTES')
