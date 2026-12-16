#!/usr/bin/env python
"""Lab 10: automated checks for the Sentry integration.

Every test uses an in-memory transport, so no event ever leaves the machine
and nothing reaches a real Sentry project. The DSN below is a syntactically
valid placeholder on the reserved ``.invalid`` domain.
"""
import json
import re
import unittest
from unittest.mock import patch
import sentry_sdk
from sentry_sdk.transport import Transport
import sqlalchemy as sa
from app import create_app, db
from app.models import User
from app.monitoring import init_sentry
from tests import TestConfig

FAKE_DSN = 'https://public@example.invalid/1'


class CapturingTransport(Transport):
    """Collects error/message events in memory instead of sending them."""

    def __init__(self, options=None):
        super().__init__(options)
        self.events = []

    def capture_envelope(self, envelope):
        for item in envelope.items:
            if item.type == 'event':
                self.events.append(item.payload.json)


def reset_sentry():
    """Close the client and replace it with a non-recording one."""
    sentry_sdk.get_client().close()
    sentry_sdk.get_global_scope().set_client(None)


class SentryTestCase(unittest.TestCase):
    lab_routes = True
    environment = 'lab'

    def setUp(self):
        self.transport = CapturingTransport()

        class Cfg(TestConfig):
            SENTRY_DSN = FAKE_DSN
            SENTRY_TRANSPORT = self.transport
            SENTRY_ENVIRONMENT = self.environment
            LAB10_ENABLE_TEST_ROUTES = self.lab_routes
            PROPAGATE_EXCEPTIONS = False  # like a deployed app: HTTP 500

        self.app = create_app(Cfg)
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        user = User(username='susan', email='susan@example.com')
        user.set_password('cat')
        db.session.add(user)
        db.session.commit()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
        reset_sentry()

    def events(self):
        sentry_sdk.flush()
        return self.transport.events

    def only_event(self):
        events = self.events()
        self.assertEqual(len(events), 1, events)
        return events[0]

    def _csrf_token(self):
        response = self.client.get('/auth/login')
        return re.search(r'name="csrf_token" type="hidden" value="([^"]+)"',
                         response.text).group(1)

    def _login(self, password='cat'):
        token = self._csrf_token()
        self.client.post('/auth/login', data={
            'username': 'susan', 'password': password, 'csrf_token': token})
        return token

    @staticmethod
    def exception_of(event):
        return event['exception']['values'][-1]

    @staticmethod
    def top_frame(event):
        return event['exception']['values'][-1]['stacktrace']['frames'][-1]


class SentryDisabledCase(unittest.TestCase):
    def setUp(self):
        reset_sentry()

    def test_app_starts_without_dsn(self):
        app = create_app(TestConfig)
        self.assertFalse(init_sentry(app))
        self.assertFalse(sentry_sdk.is_initialized())
        with app.app_context():
            db.create_all()
            self.assertEqual(app.test_client().get('/auth/login').status_code,
                             200)
            db.drop_all()

    def test_lab_routes_disabled_by_default(self):
        app = create_app(TestConfig)
        self.assertFalse(app.config['LAB10_ENABLE_TEST_ROUTES'])
        client = app.test_client()
        for path in ('/sentry-debug', '/lab10/missing-field',
                     '/lab10/integrity-error', '/lab10/custom-error',
                     '/lab10/post/1'):
            with self.subTest(path=path):
                self.assertNotIn('lab10', app.blueprints)
                with app.app_context():
                    self.assertEqual(client.get(path).status_code, 404)


class ProductionGuardCase(SentryTestCase):
    environment = 'production'

    def test_lab_routes_never_registered_in_production(self):
        self.assertNotIn('lab10', self.app.blueprints)
        self.assertEqual(self.client.get('/sentry-debug').status_code, 404)


class SentryInitCase(SentryTestCase):
    def test_sentry_initialised_with_lab_options(self):
        self.assertTrue(sentry_sdk.is_initialized())
        options = sentry_sdk.get_client().options
        self.assertEqual(options['environment'], 'lab')
        self.assertEqual(options['release'], 'microblog@v1.0-lab10')
        self.assertEqual(options['traces_sample_rate'], 0.1)
        self.assertEqual(options['data_collection']['http_bodies'], [])
        self.assertFalse(options['data_collection']['database_query_data'])
        self.assertFalse(options['attach_stacktrace'])

    def test_repeated_factory_call_does_not_reinitialise(self):
        # A second app with the same DSN must reuse the active client.
        self.app.config['SENTRY_TRANSPORT'] = None
        with patch('app.monitoring.sentry_sdk.init') as init_mock:
            self.assertTrue(init_sentry(self.app))
        init_mock.assert_not_called()


class RuntimeErrorScenarioCase(SentryTestCase):
    def test_1_sentry_debug_zero_division(self):
        response = self.client.get('/sentry-debug')
        self.assertEqual(response.status_code, 500)
        event = self.only_event()
        exc = self.exception_of(event)
        self.assertEqual(exc['type'], 'ZeroDivisionError')
        self.assertEqual(exc['value'], 'division by zero')
        self.assertEqual(self.top_frame(event)['function'], 'trigger_error')
        self.assertEqual(event['request']['method'], 'GET')
        self.assertTrue(event['request']['url'].endswith('/sentry-debug'))
        self.assertEqual(event['environment'], 'lab')
        self.assertEqual(event['release'], 'microblog@v1.0-lab10')

    def test_2_missing_form_field_key_error(self):
        response = self.client.get('/lab10/missing-field')
        self.assertEqual(response.status_code, 500)
        exc = self.exception_of(self.only_event())
        self.assertEqual(exc['type'], 'KeyError')
        self.assertEqual(exc['value'], "'username'")

    def test_2_fixed_missing_field_returns_400_and_warning(self):
        response = self.client.get('/lab10/missing-field-fixed')
        self.assertEqual(response.status_code, 400)
        event = self.only_event()
        self.assertNotIn('exception', event)
        self.assertEqual(event['level'], 'warning')
        self.assertEqual(event['tags']['event_type'], 'missing_field')

    def test_3_integrity_error_is_captured_and_rolled_back(self):
        users_before = db.session.scalar(sa.select(sa.func.count(User.id)))
        response = self.client.get('/lab10/integrity-error')
        self.assertEqual(response.status_code, 409)
        exc = self.exception_of(self.only_event())
        self.assertEqual(exc['type'], 'IntegrityError')
        self.assertIn('UNIQUE constraint failed: user.username', exc['value'])
        db.session.remove()
        users_after = db.session.scalar(sa.select(sa.func.count(User.id)))
        self.assertEqual(users_before, users_after)
        self.assertIsNone(db.session.scalar(sa.select(User).where(
            User.username == 'lab10-duplicate-user')))

    def test_4_custom_application_exception(self):
        response = self.client.get('/lab10/custom-error')
        self.assertEqual(response.status_code, 500)
        exc = self.exception_of(self.only_event())
        self.assertEqual(exc['type'], 'Lab10CustomError')
        self.assertIn('simulated business-rule violation', exc['value'])

    def test_5_missing_resource_attribute_error(self):
        response = self.client.get('/lab10/post/999999')
        self.assertEqual(response.status_code, 500)
        event = self.only_event()
        exc = self.exception_of(event)
        self.assertEqual(exc['type'], 'AttributeError')
        self.assertIn("'NoneType' object has no attribute 'id'", exc['value'])
        messages = [b.get('message') for b in
                    event['breadcrumbs']['values']]
        self.assertIn('Looked up post 999999', messages)

    def test_5_fixed_missing_resource_is_plain_404(self):
        response = self.client.get('/lab10/post-fixed/999999')
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.events(), [])


class BreadcrumbAndUserContextCase(SentryTestCase):
    def test_navigation_breadcrumb_and_anonymous_user(self):
        self.client.get('/sentry-debug')
        event = self.only_event()
        crumbs = [b for b in event['breadcrumbs']['values']
                  if b.get('category') == 'navigation']
        self.assertEqual(len(crumbs), 1)
        self.assertEqual(crumbs[0]['message'], 'Accessing /sentry-debug')
        self.assertEqual(crumbs[0]['level'], 'info')
        self.assertEqual(event['user'], {'id': 'anonymous'})

    def test_authenticated_user_id_is_attached(self):
        self._login()
        self.client.get('/sentry-debug')
        event = self.only_event()
        self.assertEqual(event['user'], {'id': '1'})


class CustomEventCase(SentryTestCase):
    def test_invalid_login_warning_event_with_tags(self):
        self._login(password='not-the-right-password')
        event = self.only_event()
        self.assertEqual(event['message'],
                         'Custom event: user attempted invalid login')
        self.assertEqual(event['level'], 'warning')
        self.assertEqual(event['tags']['version'], 'v1.0-lab10')
        self.assertEqual(event['tags']['environment'], 'lab')
        self.assertEqual(event['tags']['event_type'], 'invalid_login')
        self.assertEqual(event['tags']['flow'], 'auth.login')
        raw = json.dumps(event)
        self.assertNotIn('not-the-right-password', raw)
        self.assertNotIn('susan', raw)

    def test_successful_login_sends_no_event(self):
        self._login()
        self.assertEqual(self.events(), [])

    def test_suspicious_page_parameter_info_event(self):
        self._login()
        response = self.client.get('/explore?page=-1')
        self.assertEqual(response.status_code, 200)
        event = self.only_event()
        self.assertEqual(event['message'],
                         'Custom event: suspicious page parameter')
        self.assertEqual(event['level'], 'info')
        self.assertEqual(event['tags']['version'], 'v1.0-lab10')
        self.assertEqual(event['tags']['event_type'], 'suspicious_parameter')
        self.assertEqual(event['tags']['parameter'], 'page')

    def test_valid_page_parameter_sends_no_event(self):
        self._login()
        self.assertEqual(self.client.get('/explore?page=2').status_code, 200)
        self.assertEqual(self.events(), [])

    def test_custom_tags_do_not_leak_into_later_events(self):
        self._login(password='wrong')
        self.client.get('/sentry-debug')
        events = self.events()
        self.assertEqual(len(events), 2)
        self.assertNotIn('event_type', events[1].get('tags', {}))


class TranslateFixCase(SentryTestCase):
    def test_translate_missing_keys_returns_400_not_500(self):
        token = self._login()
        response = self.client.post('/translate', json={'text': 'Hello'},
                                    headers={'X-CSRFToken': token})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.events(), [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
