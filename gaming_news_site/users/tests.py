from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from news.models import Article


class ReaderTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('reader')
        for i in range(15):
            Article.objects.create(
                title=f'Xbox gaming update {i}', slug=f'update-{i}',
                published_at=timezone.now(), summary='match', content='Article body',
                view_count=15 - i,
            )

    def test_bounded_feed(self):
        with self.assertNumQueries(2):
            response = self.client.get('/')
        self.assertEqual(len(response.context['page']), 12)
        self.assertEqual(response.context['featured'][0].slug, 'update-14')
        self.assertNotContains(response, 'Article body')
        self.assertEqual(self.client.get('/?sort=popular').context['articles'][0].slug, 'update-0')

    def test_search_and_filter(self):
        response = self.client.get('/?topic=Xbox&q=match&page=2')
        self.assertEqual(len(response.context['articles']), 3)
        self.assertContains(response, 'Xbox gaming update 0')
        self.assertContains(self.client.get('/?topic=Nintendo'), 'No stories found')

    def test_reader_actions(self):
        self.client.force_login(self.user)
        url = '/news/update-2/'
        self.assertEqual(self.client.get(url + 'bookmark/').status_code, 405)
        self.client.post(url + 'bookmark/')
        self.assertContains(self.client.get('/profile/'), 'Xbox gaming update 2')
        self.assertRedirects(self.client.post(url, {'comment_text': 'Nice story'}), url)
        self.assertContains(self.client.get(url), 'Nice story')
        self.client.post(url + 'bookmark/')
        self.assertNotContains(self.client.get('/profile/'), 'Xbox gaming update 2')
        self.assertRedirects(self.client.post('/logout/'), '/')
        self.assertRedirects(self.client.get('/profile/'), '/login/?next=/profile/')
