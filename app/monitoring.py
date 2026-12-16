"""Lab 10: Sentry runtime monitoring for the microblog application.

Everything Sentry-related lives here so the rest of the application only
calls three small helpers:

* ``init_sentry(app)`` - initialise the SDK from configuration (no-op when
  ``SENTRY_DSN`` is not configured).
* ``register_request_context(app)`` - per-request user context and a
  navigation breadcrumb.
* ``capture_custom_event(...)`` - send a tagged custom message event.
"""
import sentry_sdk
from flask import current_app, request
from flask_login import current_user
from sentry_sdk.integrations.flask import FlaskIntegration

LAB10_VERSION_TAG = 'v1.0-lab10'


def init_sentry(app):
    """Initialise Sentry for ``app``; return True when Sentry is enabled.

    The DSN is never logged or printed. When it is missing the application
    starts normally with monitoring disabled.
    """
    dsn = app.config.get('SENTRY_DSN')
    if not dsn:
        app.logger.debug('Sentry disabled: SENTRY_DSN is not configured')
        return False

    transport = app.config.get('SENTRY_TRANSPORT')
    client = sentry_sdk.get_client()
    if client.is_active() and transport is None and \
            client.options.get('dsn') == dsn:
        # The app factory can run more than once in one process (CLI,
        # workers); keep the existing client instead of re-initialising.
        return True

    sentry_sdk.init(
        dsn=dsn,
        integrations=[FlaskIntegration()],
        environment=app.config.get('SENTRY_ENVIRONMENT', 'lab'),
        release=app.config.get('SENTRY_RELEASE'),
        traces_sample_rate=app.config.get('SENTRY_TRACES_SAMPLE_RATE', 0.1),
        # Privacy: no automatic IP/user info, no request bodies (login and
        # registration forms contain passwords) and no SQL parameter values
        # (they would contain the submitted username).
        data_collection={'user_info': False, 'http_bodies': [],
                         'database_query_data': False},
        # SDK 3.x attaches a stack trace (with local variables) to every
        # message by default; custom message events do not need one.
        attach_stacktrace=False,
        transport=transport,
    )
    return True


def _current_user_context():
    if current_user.is_authenticated:
        return {'id': str(current_user.id)}
    return {'id': 'anonymous'}


def add_request_context():
    """Attach user context and a navigation breadcrumb to this request."""
    sentry_sdk.set_user(_current_user_context())
    sentry_sdk.add_breadcrumb(
        category='navigation',
        message=f'Accessing {request.path}',
        level='info',
        data={'method': request.method},
    )


def register_request_context(app):
    """Run ``add_request_context`` before every request of ``app``."""
    app.before_request(add_request_context)


def capture_custom_event(message, level, event_type, **extra_tags):
    """Capture a custom message event with event-scoped tags.

    The tags are applied only to this event (via ``scope_kwargs``), so
    unrelated events are not modified. Never pass passwords or tokens.
    """
    tags = {
        'version': LAB10_VERSION_TAG,
        'environment': current_app.config.get('SENTRY_ENVIRONMENT', 'lab'),
        'event_type': event_type,
    }
    tags.update(extra_tags)
    return sentry_sdk.capture_message(message, level=level, tags=tags)
