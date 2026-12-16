"""Lab 10: send the scenario events to the real Sentry project and verify them.

    python scripts/lab10_live_check.py send     # needs SENTRY_DSN
    python scripts/lab10_live_check.py verify   # needs SENTRY_AUTH_TOKEN,
                                                # SENTRY_ORG (+ SENTRY_PROJECT)

``send`` exercises the real application code and the real Sentry SDK (real
HTTP transport) through Flask's test client, using a throw-away SQLite
database so the development ``app.db`` is never touched. It records the
event id and timestamp of every event handed to the SDK in
``evidence/lab10/live-events.json``. That only proves the SDK sent the
events; ``verify`` (or the dashboard) proves Sentry received them.

``verify`` reads each recorded event back through the Sentry REST API with a
read-only auth token and records what Sentry stored (issue, timestamps,
request, user, tags, breadcrumbs) in ``evidence/lab10/live-verification.txt``.

Neither command ever prints the DSN or the auth token.
"""
import json
import os
import re
import secrets
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVIDENCE = os.path.join(ROOT, 'evidence', 'lab10')
EVENTS_JSON = os.path.join(EVIDENCE, 'live-events.json')
SEND_TXT = os.path.join(EVIDENCE, 'live-send.txt')
VERIFY_TXT = os.path.join(EVIDENCE, 'live-verification.txt')
TEST_USERNAME = 'lab10-tester'

SCENARIOS = [
    # (id, label, method, path, needs_login)
    ('E1', 'ZeroDivisionError', 'get', '/sentry-debug', False),
    ('E2', 'KeyError (missing field)', 'get', '/lab10/missing-field', False),
    ('E3', 'IntegrityError (rolled back)', 'get', '/lab10/integrity-error',
     False),
    ('E4', 'Lab10CustomError', 'get', '/lab10/custom-error', False),
    ('E5', 'AttributeError (missing post)', 'get', '/lab10/post/999999',
     False),
    ('C1', 'Custom event: invalid login', 'login-wrong', '/auth/login', False),
    ('C2', 'Custom event: suspicious page parameter', 'get',
     '/explore?page=-1', True),
    ('B1', 'Breadcrumbs + user context (logged in)', 'get',
     '/lab10/post/999999', True),
]


DELIVERY = {}  # event_id -> 'HTTP <status>' or failure reason


def _recording_transport():
    """The SDK's real HttpTransport, also recording each send's outcome."""
    from sentry_sdk.transport import HttpTransport  # pylint: disable=C0415

    def _event_id(envelope):
        return (getattr(envelope, 'headers', None) or {}).get('event_id')

    class RecordingHttpTransport(HttpTransport):
        """Sends exactly like HttpTransport; remembers the HTTP result."""

        def _handle_response(self, response, envelope):
            if _event_id(envelope):
                DELIVERY[_event_id(envelope)] = f'HTTP {response.status}'
            return super()._handle_response(response=response,
                                            envelope=envelope)

        def _handle_request_error(self, envelope, *args, **kwargs):
            if _event_id(envelope):
                DELIVERY[_event_id(envelope)] = 'send failed (network error)'
            return super()._handle_request_error(envelope, *args, **kwargs)

    return RecordingHttpTransport


def _write(path, lines):
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(lines) + '\n')


def send():
    """Run every scenario against the real Sentry project."""
    dsn = os.environ.get('SENTRY_DSN')
    if not dsn:
        print('SENTRY_DSN is not set. Add it as a Codespaces secret (or to '
              'the git-ignored .env) and try again.')
        return 2
    tmpdir = tempfile.mkdtemp(prefix='lab10-live-')
    os.environ['DATABASE_URL'] = 'sqlite:///' + os.path.join(tmpdir, 'l.db')
    os.environ['LAB10_ENABLE_TEST_ROUTES'] = '1'
    os.environ.pop('ELASTICSEARCH_URL', None)
    sys.path.insert(0, ROOT)

    import sentry_sdk  # pylint: disable=import-outside-toplevel
    from app import create_app, db  # pylint: disable=import-outside-toplevel
    from app.models import User  # pylint: disable=import-outside-toplevel
    from config import Config  # pylint: disable=import-outside-toplevel

    class LiveConfig(Config):  # pylint: disable=too-few-public-methods
        """Normal configuration plus the delivery-recording transport."""
        SENTRY_TRANSPORT = _recording_transport()

    sent = []

    def record(event, _hint):
        if event.get('type') == 'transaction':
            return event
        exc = (event.get('exception') or {}).get('values') or [{}]
        sent.append({
            'event_id': event.get('event_id'),
            'timestamp': str(event.get('timestamp')),
            'level': event.get('level'),
            'exception_type': exc[-1].get('type'),
            'exception_value': exc[-1].get('value'),
            'message': event.get('message') or (
                event.get('logentry') or {}).get('message'),
            'url': (event.get('request') or {}).get('url'),
            'method': (event.get('request') or {}).get('method'),
            'user': event.get('user'),
            'tags': event.get('tags', {}),
        })
        return event

    app = create_app(LiveConfig)
    if not sentry_sdk.is_initialized():
        print('Sentry did not initialise; check SENTRY_DSN.')
        return 1
    sentry_sdk.get_global_scope().add_event_processor(record)
    password = secrets.token_urlsafe(16)  # random, never printed
    results = []
    with app.app_context():
        db.create_all()
        user = User(username=TEST_USERNAME, email='lab10@example.invalid')
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        client = app.test_client()

        def csrf():
            page = client.get('/auth/login').text
            return re.search(r'name="csrf_token" type="hidden" '
                             r'value="([^"]+)"', page).group(1)

        logged_in = False
        for sid, label, method, path, needs_login in SCENARIOS:
            if needs_login and not logged_in:
                client.post('/auth/login', data={
                    'username': TEST_USERNAME, 'password': password,
                    'csrf_token': csrf()})
                client.get('/index')  # navigate before the error
                logged_in = True
            before = len(sent)
            if method == 'login-wrong':
                response = client.post('/auth/login', data={
                    'username': TEST_USERNAME,
                    'password': 'wrong-' + secrets.token_hex(4),
                    'csrf_token': csrf()})
            else:
                response = client.get(path)
            sentry_sdk.flush(timeout=5)
            events = sent[before:]
            results.append({'id': sid, 'label': label,
                            'request': ('POST ' if method == 'login-wrong'
                                        else 'GET ') + path,
                            'http_status': response.status_code,
                            'events': events})
        leftovers = db.session.scalar(db.select(db.func.count(User.id)).where(
            User.username == 'lab10-duplicate-user'))
        db.session.remove()
    sentry_sdk.flush(timeout=15)
    failed = 0
    for res in results:
        for ev in res['events']:
            ev['delivery'] = DELIVERY.get(ev['event_id'], 'no response yet')
            failed += ev['delivery'] != 'HTTP 200'

    run_at = datetime.now(timezone.utc).isoformat(timespec='seconds')
    with open(EVENTS_JSON, 'w', encoding='utf-8') as fh:
        json.dump({'run_at_utc': run_at, 'results': results,
                   'duplicate_rows_after_integrity_error': leftovers},
                  fh, indent=2)
    lines = [f'# Lab 10 live send - {run_at} (UTC)',
             '# "delivery" is the HTTP status Sentry\'s ingest endpoint '
             'returned to the SDK',
             '# (HTTP 200 = accepted). Processing into issues is confirmed '
             'by `verify` or the dashboard.', '']
    for res in results:
        lines.append(f"{res['id']}  {res['label']}")
        lines.append(f"    {res['request']} -> HTTP {res['http_status']}")
        for ev in res['events']:
            what = ev['exception_type'] and \
                f"{ev['exception_type']}: {ev['exception_value']}" or \
                ev['message']
            lines.append(f"    event_id={ev['event_id']}  {ev['timestamp']}"
                         f"  delivery={ev['delivery']}")
            lines.append(f"    {ev['level']}: {str(what).splitlines()[0]}")
            if ev['tags']:
                lines.append(f"    tags={ev['tags']}")
            lines.append(f"    user={ev['user']}")
        if not res['events']:
            lines.append('    (no event produced)')
    lines += ['', f'Duplicate lab rows after IntegrityError: {leftovers}',
              f'Events not accepted with HTTP 200: {failed}']
    _write(SEND_TXT, lines)
    print('\n'.join(lines))
    return 1 if failed else 0


def _api_base():
    dsn = os.environ.get('SENTRY_DSN', '')
    host = urllib.parse.urlsplit(dsn).hostname or ''
    default = 'https://de.sentry.io' if '.de.' in host else 'https://sentry.io'
    return os.environ.get('SENTRY_API_BASE', default).rstrip('/')


def _api_get(path, token):
    req = urllib.request.Request(_api_base() + path, headers={
        'Authorization': f'Bearer {token}'})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def _summarise(api_event):
    out = {'issue_id': api_event.get('groupID'),
           'date_created': api_event.get('dateCreated'),
           'date_received': api_event.get('dateReceived'),
           'title': api_event.get('title'),
           'tags': {t['key']: t['value'] for t in api_event.get('tags', [])},
           'user': api_event.get('user')}
    for entry in api_event.get('entries', []):
        data = entry.get('data') or {}
        if entry.get('type') == 'request':
            out['request'] = f"{data.get('method')} {data.get('url')}"
        elif entry.get('type') == 'breadcrumbs':
            out['breadcrumbs'] = [
                f"[{b.get('level')}] {b.get('category')}: "
                f"{(b.get('message') or '')[:70]}"
                for b in data.get('values', [])]
        elif entry.get('type') == 'exception':
            frames = data['values'][-1].get('stacktrace', {}).get('frames', [])
            app_frames = [f for f in frames if f.get('inApp')]
            if app_frames:
                top = app_frames[-1]
                out['top_frame'] = (
                    f"{top.get('module')}.{top.get('function')} "
                    f"line {top.get('lineNo')}")
    return out


def verify():
    """Read every recorded event back from the Sentry API."""
    token = os.environ.get('SENTRY_AUTH_TOKEN')
    org = os.environ.get('SENTRY_ORG')
    project = os.environ.get('SENTRY_PROJECT', 'microblog-lab10')
    if not token or not org:
        print('Set SENTRY_AUTH_TOKEN (read-only: project:read, event:read) '
              'and SENTRY_ORG (organization slug) first.')
        return 2
    with open(EVENTS_JSON, encoding='utf-8') as fh:
        run = json.load(fh)
    lines = [f"# Lab 10 dashboard-side verification via the Sentry API "
             f"({datetime.now(timezone.utc).isoformat(timespec='seconds')})",
             f"# Project: {org}/{project}; events from the send run at "
             f"{run['run_at_utc']}", '']
    missing = 0
    for res in run['results']:
        lines.append(f"{res['id']}  {res['label']}  ({res['request']} -> "
                     f"HTTP {res['http_status']})")
        for ev in res['events']:
            path = (f"/api/0/projects/{org}/{project}/events/"
                    f"{ev['event_id']}/")
            try:
                info = _summarise(_api_get(path, token))
            except urllib.error.HTTPError as exc:
                missing += 1
                lines.append(f"    event_id={ev['event_id']}: NOT FOUND "
                             f"(HTTP {exc.code})")
                continue
            lines.append(f"    event_id={ev['event_id']}  RECEIVED by Sentry")
            for key in ('title', 'issue_id', 'date_created', 'date_received',
                        'request', 'top_frame', 'user', 'tags'):
                if info.get(key) is not None:
                    lines.append(f"    {key}: {info[key]}")
            for crumb in info.get('breadcrumbs', []):
                lines.append(f"    breadcrumb {crumb}")
        lines.append('')
    lines.append(f'Events not found: {missing}')
    _write(VERIFY_TXT, lines)
    print('\n'.join(lines))
    return 1 if missing else 0


if __name__ == '__main__':
    # Same source as the application: the git-ignored .env file (real
    # environment variables, e.g. Codespaces secrets, take precedence).
    from dotenv import load_dotenv  # pylint: disable=import-outside-toplevel
    load_dotenv(os.path.join(ROOT, '.env'))
    COMMANDS = {'send': send, 'verify': verify}
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    sys.exit(COMMANDS[sys.argv[1]]())
