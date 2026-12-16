"""Lab 10: lab-only routes that deliberately produce runtime errors.

These routes exist only to demonstrate Sentry error capture. The blueprint
is registered only when ``LAB10_ENABLE_TEST_ROUTES`` is enabled and the
Sentry environment is not ``production`` (see ``app.create_app``), so the
routes return 404 in a normal deployment.

Scenario overview (expected exception -> HTTP status):

1. /sentry-debug                 ZeroDivisionError        -> 500 (captured)
2. /lab10/missing-field          KeyError: 'username'     -> 500 (captured)
3. /lab10/integrity-error        sqlalchemy IntegrityError -> 409 (handled,
                                 rolled back, captured with capture_exception)
4. /lab10/custom-error           Lab10CustomError         -> 500 (captured)
5. /lab10/post/<id>              AttributeError on None   -> 500 (captured)

Fixed counterparts: /lab10/missing-field-fixed (400 + warning message) and
/lab10/post-fixed/<id> (404, not an exception event).
"""
import sentry_sdk
from flask import Blueprint, request
from sqlalchemy.exc import IntegrityError
from app import db
from app.models import Post, User
from app.monitoring import capture_custom_event

bp = Blueprint('lab10', __name__)

LAB10_DUPLICATE_USERNAME = 'lab10-duplicate-user'


class Lab10CustomError(Exception):
    """Custom application exception used by scenario 4."""


@bp.route('/sentry-debug')
def trigger_error():
    """Scenario 1: deliberately raise ZeroDivisionError."""
    division_by_zero = 1 / 0
    return str(division_by_zero)


@bp.route('/lab10/missing-field')
def missing_field():
    """Scenario 2: index a required field that was not submitted."""
    submitted = request.args.to_dict()
    username = submitted['username']  # defect: no check for missing input
    return {'username_length': len(username)}


@bp.route('/lab10/missing-field-fixed')
def missing_field_fixed():
    """Fixed version of scenario 2: validate and report a warning."""
    username = request.args.get('username')
    if not username:
        capture_custom_event('Lab 10: request with missing username field',
                             'warning', 'missing_field',
                             route='lab10.missing_field_fixed')
        return {'error': 'Missing required field: username'}, 400
    return {'username_length': len(username)}


@bp.route('/lab10/integrity-error')
def integrity_error():
    """Scenario 3: violate the UNIQUE constraint on User.username.

    Nothing is committed: the transaction is always rolled back.
    """
    sentry_sdk.add_breadcrumb(
        category='lab10', level='info',
        message='Inserting two users with the same username')
    db.session.add_all([
        User(username=LAB10_DUPLICATE_USERNAME,
             email='lab10-first@example.invalid'),
        User(username=LAB10_DUPLICATE_USERNAME,
             email='lab10-second@example.invalid'),
    ])
    try:
        db.session.flush()
    except IntegrityError as exc:
        db.session.rollback()
        sentry_sdk.capture_exception(exc)
        return {'error': 'Conflict: duplicate username (rolled back)'}, 409
    db.session.rollback()
    return {'error': 'Expected IntegrityError was not raised'}, 500


@bp.route('/lab10/custom-error')
def custom_error():
    """Scenario 4: raise a custom application exception."""
    raise Lab10CustomError(
        'Lab 10 custom exception: simulated business-rule violation')


@bp.route('/lab10/post/<int:post_id>')
def post_detail(post_id):
    """Scenario 5: use a missing database row without a None check."""
    post = db.session.get(Post, post_id)
    sentry_sdk.add_breadcrumb(
        category='lab10', level='info',
        message=f'Looked up post {post_id}',
        data={'found': post is not None})
    return {'id': post.id, 'body': post.body}  # defect: post may be None


@bp.route('/lab10/post-fixed/<int:post_id>')
def post_detail_fixed(post_id):
    """Fixed version of scenario 5: missing rows become a 404 response."""
    post = db.get_or_404(Post, post_id)
    return {'id': post.id, 'body': post.body}
