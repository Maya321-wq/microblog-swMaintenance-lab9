#!/usr/bin/env python
from datetime import datetime, timezone, timedelta
from base64 import b64encode
import re
import unittest
from unittest.mock import patch
from app import create_app, db
from app.models import User, Post
from config import Config


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite://'
    ELASTICSEARCH_URL = None
    SENTRY_DSN = None  # never send test events to a real Sentry project


class UserModelCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_password_hashing(self):
        u = User(username='susan', email='susan@example.com')
        u.set_password('cat')
        self.assertFalse(u.check_password('dog'))
        self.assertTrue(u.check_password('cat'))

    def test_avatar(self):
        u = User(username='john', email='john@example.com')
        self.assertEqual(u.avatar(128), ('https://www.gravatar.com/avatar/'
                                         'd4c74594d841139328695756648b6bd6'
                                         '?d=identicon&s=128'))

    def test_follow(self):
        u1 = User(username='john', email='john@example.com')
        u2 = User(username='susan', email='susan@example.com')
        db.session.add(u1)
        db.session.add(u2)
        db.session.commit()
        following = db.session.scalars(u1.following.select()).all()
        followers = db.session.scalars(u2.followers.select()).all()
        self.assertEqual(following, [])
        self.assertEqual(followers, [])

        u1.follow(u2)
        db.session.commit()
        self.assertTrue(u1.is_following(u2))
        self.assertEqual(u1.following_count(), 1)
        self.assertEqual(u2.followers_count(), 1)
        u1_following = db.session.scalars(u1.following.select()).all()
        u2_followers = db.session.scalars(u2.followers.select()).all()
        self.assertEqual(u1_following[0].username, 'susan')
        self.assertEqual(u2_followers[0].username, 'john')

        u1.unfollow(u2)
        db.session.commit()
        self.assertFalse(u1.is_following(u2))
        self.assertEqual(u1.following_count(), 0)
        self.assertEqual(u2.followers_count(), 0)

    def test_follow_posts(self):
        # create four users
        u1 = User(username='john', email='john@example.com')
        u2 = User(username='susan', email='susan@example.com')
        u3 = User(username='mary', email='mary@example.com')
        u4 = User(username='david', email='david@example.com')
        db.session.add_all([u1, u2, u3, u4])

        # create four posts
        now = datetime.now(timezone.utc)
        p1 = Post(body="post from john", author=u1,
                  timestamp=now + timedelta(seconds=1))
        p2 = Post(body="post from susan", author=u2,
                  timestamp=now + timedelta(seconds=4))
        p3 = Post(body="post from mary", author=u3,
                  timestamp=now + timedelta(seconds=3))
        p4 = Post(body="post from david", author=u4,
                  timestamp=now + timedelta(seconds=2))
        db.session.add_all([p1, p2, p3, p4])
        db.session.commit()

        # setup the followers
        u1.follow(u2)  # john follows susan
        u1.follow(u4)  # john follows david
        u2.follow(u3)  # susan follows mary
        u3.follow(u4)  # mary follows david
        db.session.commit()

        # check the following posts of each user
        f1 = db.session.scalars(u1.following_posts()).all()
        f2 = db.session.scalars(u2.following_posts()).all()
        f3 = db.session.scalars(u3.following_posts()).all()
        f4 = db.session.scalars(u4.following_posts()).all()
        self.assertEqual(f1, [p2, p4, p1])
        self.assertEqual(f2, [p2, p3])
        self.assertEqual(f3, [p3, p4])
        self.assertEqual(f4, [p4])


class SecurityRouteCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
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

    def _login(self):
        response = self.client.get('/auth/login')
        csrf_token = re.search(
            r'name="csrf_token" type="hidden" value="([^"]+)"',
            response.text).group(1)
        response = self.client.post('/auth/login', data={
            'username': 'susan',
            'password': 'cat',
            'csrf_token': csrf_token,
        })
        self.assertEqual(response.status_code, 302)
        return csrf_token

    def test_browser_post_without_csrf_token_is_rejected(self):
        self._login()
        response = self.client.post('/edit_profile', data={
            'username': 'susan',
            'about_me': 'updated',
        })
        self.assertEqual(response.status_code, 400)

    def test_browser_post_with_csrf_token_succeeds(self):
        csrf_token = self._login()
        response = self.client.post('/edit_profile', data={
            'username': 'susan',
            'about_me': 'updated',
            'csrf_token': csrf_token,
        })
        self.assertEqual(response.status_code, 302)

    def test_search_get_does_not_require_csrf_token(self):
        self._login()
        response = self.client.get('/search?q=microblog')
        self.assertEqual(response.status_code, 200)

    @patch('app.main.routes.translate', return_value='Hola')
    def test_translation_requires_and_accepts_csrf_token(self, translate_mock):
        csrf_token = self._login()
        data = {
            'text': 'Hello',
            'source_language': 'en',
            'dest_language': 'es',
        }
        rejected = self.client.post('/translate', json=data)
        self.assertEqual(rejected.status_code, 400)
        accepted = self.client.post('/translate', json=data,
                                    headers={'X-CSRFToken': csrf_token})
        self.assertEqual(accepted.status_code, 200)
        self.assertEqual(accepted.json, {'text': 'Hola'})
        translate_mock.assert_called_once_with('Hello', 'en', 'es')

    def test_api_user_creation_remains_stateless(self):
        response = self.client.post('/api/users', json={
            'username': 'mary',
            'email': 'mary@example.com',
            'password': 'cat',
        })
        self.assertEqual(response.status_code, 201)

    def test_token_authenticated_api_remains_available(self):
        credentials = b64encode(b'susan:cat').decode('ascii')
        response = self.client.post('/api/tokens', headers={
            'Authorization': f'Basic {credentials}',
        })
        self.assertEqual(response.status_code, 200)
        token = response.json['token']
        response = self.client.get('/api/users/1', headers={
            'Authorization': f'Bearer {token}',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['username'], 'susan')

    def test_get_logout_is_not_accepted(self):
        self._login()
        response = self.client.get('/auth/logout')
        self.assertEqual(response.status_code, 405)
        self.assertEqual(self.client.get('/auth/login').status_code, 302)

    def test_logout_without_csrf_token_is_rejected(self):
        self._login()
        response = self.client.post('/auth/logout')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get('/auth/login').status_code, 302)

    def test_logout_with_csrf_token_ends_session(self):
        csrf_token = self._login()
        response = self.client.post('/auth/logout', data={
            'csrf_token': csrf_token,
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, '/index')
        self.assertEqual(self.client.get('/auth/login').status_code, 200)


if __name__ == '__main__':
    unittest.main(verbosity=2)
