import random
from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.management import call_command
from django.core.paginator import Paginator
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from requests import RequestException

from .feed import TOPICS, decorate, stories, story_page, topic_filter
from .models import Article, Comment, UpcomingGame, GameReview, BugReport


def about_and_support(request):
    if request.method == 'POST':
        fields = [request.POST.get(key, '').strip() for key in ('name', 'email', 'title', 'description')]
        if all(fields):
            name, email, title, description = fields
            BugReport.objects.create(reporter_name=name, email=email, bug_title=title, description=description)
            messages.success(request, 'Thanks, your report has been submitted.')
            return redirect('about_support')
        messages.error(request, 'Please fill in all fields.')
    return render(request, 'news/about.html')


def home(request):
    query = request.GET.get('q', '').strip()
    topic = request.GET.get('topic')
    if topic not in TOPICS:
        topic = None
    popular = request.GET.get('sort') == 'popular' and not topic
    feed = stories().defer('summary')
    if query:
        feed = feed.filter(Q(title__icontains=query) | Q(summary__icontains=query))
    if topic:
        feed = feed.filter(topic_filter(topic))
    if popular:
        feed = feed.order_by('-view_count', '-published_at', '-pk')
    page = story_page(request, feed)
    count = 0
    if page.number == 1 and not (query or topic or popular):
        count = min(3, max(0, len(page) - 1))
    articles = page[count:]
    others = []
    if not (query or topic or popular):
        # Keep unclassified imports available without letting them crowd out gaming news.
        known = [item for item in articles if item.label != 'Uncategorized']
        if known:
            others = [item for item in articles if item.label == 'Uncategorized']
            articles = known
    return render(request, 'news/home.html', {
        'page': page, 'featured': page[:count], 'articles': articles, 'others': others,
        'topics': TOPICS, 'topic': topic, 'query': query, 'popular': popular,
    })


@require_POST
def force_api_refresh(request):
    keywords = ['playstation', 'xbox', 'nintendo', 'cyberpunk', 'gta6', 'esports', 'steam', 'pc-gaming']
    try:
        call_command('fetch_news', keyword=random.choice(keywords))
    except RequestException:
        messages.error(request, 'The news service is unavailable. Try again later.')
    return redirect('home')


def article_detail(request, slug):
    article = get_object_or_404(Article.objects.select_related('category'), slug=slug)
    if request.method == 'POST' and request.user.is_authenticated:
        text = request.POST.get('comment_text', '').strip()
        if text:
            Comment.objects.create(article=article, user=request.user, text=text)
            return redirect('article_detail', slug=slug)
    if request.method == 'GET':
        Article.objects.filter(pk=article.pk).update(view_count=F('view_count') + 1)
        article.view_count += 1
    comments = article.comments.select_related('user').order_by('-created_at')
    page = Paginator(comments, 25).get_page(request.GET.get('page'))
    return render(request, 'news/article_detail.html', {
        'article': decorate(article), 'page': page,
        'is_bookmarked': request.user.is_authenticated and article.bookmarks.filter(pk=request.user.pk).exists(),
    })


@login_required
@require_POST
def toggle_bookmark(request, slug):
    article = get_object_or_404(Article, slug=slug)
    if article.bookmarks.filter(pk=request.user.pk).exists():
        article.bookmarks.remove(request.user)
    else:
        article.bookmarks.add(request.user)
    return redirect('article_detail', slug=slug)


def calendar_view(request):
    today = date.today()
    games = UpcomingGame.objects.filter(release_date__gte=today).order_by('release_date', 'pk')
    page = Paginator(games, 20).get_page(request.GET.get('page'))
    for game in page:
        game.days_remaining = (game.release_date - today).days
    return render(request, 'news/calendar.html', {'page': page})


def review_list(request):
    reviews = GameReview.objects.only('game_name', 'slug', 'rating', 'cover_image_url', 'summary').order_by('-created_at')
    return render(request, 'news/review_list.html', {
        'page': Paginator(reviews, 12).get_page(request.GET.get('page'))
    })


def review_detail(request, slug):
    review = get_object_or_404(GameReview, slug=slug)
    return render(request, 'news/review_detail.html', {'review': review})
