from django.core.paginator import Paginator
from django.db.models import Q
from django.templatetags.static import static

from .models import Article


TOPICS = {
    'Esports': ('esports', 'valorant', 'prx', 'paper rex', 'zywoo', 'lgd gaming',
                'counter-strike', 'dota', 'iem ', 'lck ', 'vitality', 'league of legends'),
    'PC': ('pc', 'steam', 'nvidia', 'geforce'),
    'PlayStation': ('playstation', 'ps5', 'ps4'),
    'Xbox': ('xbox', 'game pass'),
    'Nintendo': ('nintendo', 'switch'),
}


def stories():
    return Article.objects.exclude(slug='').select_related('category').defer(
        'content', 'source_api_id', 'url', 'created_at'
    ).order_by('-published_at', '-pk')


def topic_filter(topic):
    match = Q(category__name__iexact=topic)
    for word in TOPICS[topic]:
        match |= Q(title__icontains=word)
    return match


def decorate(article):
    title = article.title.lower()
    topic = next((name for name, words in TOPICS.items()
                  if any(word in title for word in words)), 'Gaming')
    if topic == 'Gaming' and not any(key in title for key in (
        'game', 'gaming', 'gta', 'elden ring', 'cyberpunk', 'minecraft', 'fortnite',
        'pokemon', 'zelda', 'mario', 'call of duty', 'warcraft', 'roblox', 'diablo',
    )):
        topic = 'Uncategorized'
    article.label = article.category.name if article.category else topic
    art = None
    if any(key in title for key in ('valorant', 'prx', 'paper rex')):
        art = 'valorant'
    elif any(key in title for key in ('zywoo', 'counter-strike', 'iem cologne', 'cs2')):
        art = 'strike'
    elif 'dota' in title or 'the international 2026' in title:
        art = 'fantasy'
    elif topic == 'Esports':
        art = 'arena'
    article.art = static(art + '.webp') if art else article.image_url
    return article


def story_page(request, queryset):
    page = Paginator(queryset, 12).get_page(request.GET.get('page'))
    page.object_list = [decorate(item) for item in page]
    return page
