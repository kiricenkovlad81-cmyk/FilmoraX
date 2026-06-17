"""
Умный подборщик фильмов и сериалов по настроению и требованиям.
Работает локально, без интернета — использует систему весов (scoring).
"""
from .models import Movie


# Связь настроения с жанрами (вес соответствия)
MOOD_GENRE_MAP = {
    'happy':    {'Комедия': 3, 'Мелодрама': 1, 'Аниме': 1},
    'sad':      {'Драма': 3, 'Мелодрама': 2},
    'excited':  {'Боевик': 3, 'Триллер': 3, 'Фантастика': 1},
    'think':    {'Драма': 2, 'Триллер': 2, 'Документальный': 3, 'Фантастика': 2},
    'relax':    {'Комедия': 2, 'Мелодрама': 2, 'Аниме': 1},
    'scary':    {'Триллер': 3, 'Боевик': 1},
    'romantic': {'Мелодрама': 3, 'Драма': 1, 'Комедия': 1},
    'epic':     {'Фантастика': 3, 'Боевик': 2, 'Драма': 1},
}


def recommend(mood=None, content_type=None, genre_name=None, min_year=None, min_rating=0, limit=12):
    """
    Подбирает фильмы/сериалы по заданным требованиям.
    Каждому фильму присваивается балл (score), результаты сортируются по баллу.
    """
    queryset = Movie.objects.prefetch_related('genres').all()

    # Жёсткие фильтры
    if content_type:
        queryset = queryset.filter(content_type=content_type)
    if min_year:
        queryset = queryset.filter(release_year__gte=min_year)
    if min_rating:
        queryset = queryset.filter(rating__gte=min_rating)
    if genre_name:
        queryset = queryset.filter(genres__name=genre_name)

    scored = []
    for movie in queryset.distinct():
        score = 0.0

        # 1. Совпадение по настроению (прямое поле mood)
        if mood and movie.mood == mood:
            score += 5

        # 2. Совпадение настроения с жанрами фильма
        if mood and mood in MOOD_GENRE_MAP:
            genre_weights = MOOD_GENRE_MAP[mood]
            for g in movie.genres.all():
                score += genre_weights.get(g.name, 0)

        # 3. Бонус за высокий рейтинг (до +3 баллов)
        score += (movie.rating / 10.0) * 3

        # 4. Небольшой бонус за свежесть
        if movie.release_year and movie.release_year >= 2015:
            score += 0.5

        scored.append((score, movie))

    # Сортировка по баллу (по убыванию)
    scored.sort(key=lambda x: x[0], reverse=True)

    # Возвращаем фильмы с их баллами
    return [(movie, round(score, 1)) for score, movie in scored[:limit]]


def explain_match(movie, mood):
    """Возвращает короткое объяснение, почему фильм подходит"""
    reasons = []
    if mood and movie.mood == mood:
        reasons.append('идеально по настроению')
    if mood and mood in MOOD_GENRE_MAP:
        matched = [g.name for g in movie.genres.all() if g.name in MOOD_GENRE_MAP[mood]]
        if matched:
            reasons.append('жанры: ' + ', '.join(matched))
    if movie.rating >= 8:
        reasons.append(f'высокий рейтинг {movie.rating}')
    return '; '.join(reasons) if reasons else 'хороший вариант'
