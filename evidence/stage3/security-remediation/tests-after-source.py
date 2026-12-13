     1	#!/usr/bin/env python
     2	from datetime import datetime, timezone, timedelta
     3	from base64 import b64encode
     4	import re
     5	import unittest
     6	from unittest.mock import patch
     7	from app import create_app, db
     8	from app.models import User, Post
     9	from config import Config
    10	
    11	
    12	class TestConfig(Config):
    13	    TESTING = True
    14	    SQLALCHEMY_DATABASE_URI = 'sqlite://'
    15	    ELASTICSEARCH_URL = None
    16	
    17	
    18	class UserModelCase(unittest.TestCase):
    19	    def setUp(self):
    20	        self.app = create_app(TestConfig)
    21	        self.app_context = self.app.app_context()
    22	        self.app_context.push()
    23	        db.create_all()
    24	
    25	    def tearDown(self):
    26	        db.session.remove()
    27	        db.drop_all()
    28	        self.app_context.pop()
    29	
    30	    def test_password_hashing(self):
    31	        u = User(username='susan', email='susan@example.com')
    32	        u.set_password('cat')
    33	        self.assertFalse(u.check_password('dog'))
    34	        self.assertTrue(u.check_password('cat'))
    35	
    36	    def test_avatar(self):
    37	        u = User(username='john', email='john@example.com')
    38	        self.assertEqual(u.avatar(128), ('https://www.gravatar.com/avatar/'
    39	                                         'd4c74594d841139328695756648b6bd6'
    40	                                         '?d=identicon&s=128'))
    41	
    42	    def test_follow(self):
    43	        u1 = User(username='john', email='john@example.com')
    44	        u2 = User(username='susan', email='susan@example.com')
    45	        db.session.add(u1)
    46	        db.session.add(u2)
    47	        db.session.commit()
    48	        following = db.session.scalars(u1.following.select()).all()
    49	        followers = db.session.scalars(u2.followers.select()).all()
    50	        self.assertEqual(following, [])
    51	        self.assertEqual(followers, [])
    52	
    53	        u1.follow(u2)
    54	        db.session.commit()
    55	        self.assertTrue(u1.is_following(u2))
    56	        self.assertEqual(u1.following_count(), 1)
    57	        self.assertEqual(u2.followers_count(), 1)
    58	        u1_following = db.session.scalars(u1.following.select()).all()
    59	        u2_followers = db.session.scalars(u2.followers.select()).all()
    60	        self.assertEqual(u1_following[0].username, 'susan')
    61	        self.assertEqual(u2_followers[0].username, 'john')
    62	
    63	        u1.unfollow(u2)
    64	        db.session.commit()
    65	        self.assertFalse(u1.is_following(u2))
    66	        self.assertEqual(u1.following_count(), 0)
    67	        self.assertEqual(u2.followers_count(), 0)
    68	
    69	    def test_follow_posts(self):
    70	        # create four users
    71	        u1 = User(username='john', email='john@example.com')
    72	        u2 = User(username='susan', email='susan@example.com')
    73	        u3 = User(username='mary', email='mary@example.com')
    74	        u4 = User(username='david', email='david@example.com')
    75	        db.session.add_all([u1, u2, u3, u4])
    76	
    77	        # create four posts
    78	        now = datetime.now(timezone.utc)
    79	        p1 = Post(body="post from john", author=u1,
    80	                  timestamp=now + timedelta(seconds=1))
    81	        p2 = Post(body="post from susan", author=u2,
    82	                  timestamp=now + timedelta(seconds=4))
    83	        p3 = Post(body="post from mary", author=u3,
    84	                  timestamp=now + timedelta(seconds=3))
    85	        p4 = Post(body="post from david", author=u4,
    86	                  timestamp=now + timedelta(seconds=2))
    87	        db.session.add_all([p1, p2, p3, p4])
    88	        db.session.commit()
    89	
    90	        # setup the followers
    91	        u1.follow(u2)  # john follows susan
    92	        u1.follow(u4)  # john follows david
    93	        u2.follow(u3)  # susan follows mary
    94	        u3.follow(u4)  # mary follows david
    95	        db.session.commit()
    96	
    97	        # check the following posts of each user
    98	        f1 = db.session.scalars(u1.following_posts()).all()
    99	        f2 = db.session.scalars(u2.following_posts()).all()
   100	        f3 = db.session.scalars(u3.following_posts()).all()
   101	        f4 = db.session.scalars(u4.following_posts()).all()
   102	        self.assertEqual(f1, [p2, p4, p1])
   103	        self.assertEqual(f2, [p2, p3])
   104	        self.assertEqual(f3, [p3, p4])
   105	        self.assertEqual(f4, [p4])
   106	
   107	
   108	class SecurityRouteCase(unittest.TestCase):
   109	    def setUp(self):
   110	        self.app = create_app(TestConfig)
   111	        self.app_context = self.app.app_context()
   112	        self.app_context.push()
   113	        db.create_all()
   114	        user = User(username='susan', email='susan@example.com')
   115	        user.set_password('cat')
   116	        db.session.add(user)
   117	        db.session.commit()
   118	        self.client = self.app.test_client()
   119	
   120	    def tearDown(self):
   121	        db.session.remove()
   122	        db.drop_all()
   123	        self.app_context.pop()
   124	
   125	    def _login(self):
   126	        response = self.client.get('/auth/login')
   127	        csrf_token = re.search(
   128	            r'name="csrf_token" type="hidden" value="([^"]+)"',
   129	            response.text).group(1)
   130	        response = self.client.post('/auth/login', data={
   131	            'username': 'susan',
   132	            'password': 'cat',
   133	            'csrf_token': csrf_token,
   134	        })
   135	        self.assertEqual(response.status_code, 302)
   136	        return csrf_token
   137	
   138	    def test_browser_post_without_csrf_token_is_rejected(self):
   139	        self._login()
   140	        response = self.client.post('/edit_profile', data={
   141	            'username': 'susan',
   142	            'about_me': 'updated',
   143	        })
   144	        self.assertEqual(response.status_code, 400)
   145	
   146	    def test_browser_post_with_csrf_token_succeeds(self):
   147	        csrf_token = self._login()
   148	        response = self.client.post('/edit_profile', data={
   149	            'username': 'susan',
   150	            'about_me': 'updated',
   151	            'csrf_token': csrf_token,
   152	        })
   153	        self.assertEqual(response.status_code, 302)
   154	
   155	    def test_search_get_does_not_require_csrf_token(self):
   156	        self._login()
   157	        response = self.client.get('/search?q=microblog')
   158	        self.assertEqual(response.status_code, 200)
   159	
   160	    @patch('app.main.routes.translate', return_value='Hola')
   161	    def test_translation_requires_and_accepts_csrf_token(self, translate_mock):
   162	        csrf_token = self._login()
   163	        data = {
   164	            'text': 'Hello',
   165	            'source_language': 'en',
   166	            'dest_language': 'es',
   167	        }
   168	        rejected = self.client.post('/translate', json=data)
   169	        self.assertEqual(rejected.status_code, 400)
   170	        accepted = self.client.post('/translate', json=data,
   171	                                    headers={'X-CSRFToken': csrf_token})
   172	        self.assertEqual(accepted.status_code, 200)
   173	        self.assertEqual(accepted.json, {'text': 'Hola'})
   174	        translate_mock.assert_called_once_with('Hello', 'en', 'es')
   175	
   176	    def test_api_user_creation_remains_stateless(self):
   177	        response = self.client.post('/api/users', json={
   178	            'username': 'mary',
   179	            'email': 'mary@example.com',
   180	            'password': 'cat',
   181	        })
   182	        self.assertEqual(response.status_code, 201)
   183	
   184	    def test_token_authenticated_api_remains_available(self):
   185	        credentials = b64encode(b'susan:cat').decode('ascii')
   186	        response = self.client.post('/api/tokens', headers={
   187	            'Authorization': f'Basic {credentials}',
   188	        })
   189	        self.assertEqual(response.status_code, 200)
   190	        token = response.json['token']
   191	        response = self.client.get('/api/users/1', headers={
   192	            'Authorization': f'Bearer {token}',
   193	        })
   194	        self.assertEqual(response.status_code, 200)
   195	        self.assertEqual(response.json['username'], 'susan')
   196	
   197	
   198	if __name__ == '__main__':
   199	    unittest.main(verbosity=2)
