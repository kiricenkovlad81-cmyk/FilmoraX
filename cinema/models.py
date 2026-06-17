from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator, FileExtensionValidator
from django.db.models import Avg
from django.utils import timezone
from datetime import timedelta
import random
import string


class Genre(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Название')

    class Meta:
        verbose_name = 'Жанр'
        verbose_name_plural = 'Жанры'
        ordering = ['name']

    def __str__(self):
        return self.name


# ── АКТЁРЫ И РЕЖИССЁРЫ ──────────────────────────────
class Person(models.Model):
    ROLE_CHOICES = [('actor', 'Актёр'), ('director', 'Режиссёр'), ('both', 'Актёр и режиссёр')]
    name        = models.CharField(max_length=200, verbose_name='Имя')
    role        = models.CharField(max_length=10, choices=ROLE_CHOICES, default='actor', verbose_name='Роль')
    bio         = models.TextField(blank=True, verbose_name='Биография')
    birth_date  = models.DateField(null=True, blank=True, verbose_name='Дата рождения')
    photo       = models.ImageField(upload_to='persons/', blank=True, null=True, verbose_name='Фото')

    class Meta:
        verbose_name = 'Персона'
        verbose_name_plural = 'Персоны'
        ordering = ['name']

    def __str__(self):
        return self.name


class Movie(models.Model):
    CONTENT_CHOICES = [('film', 'Фильм'), ('series', 'Сериал')]
    MOOD_CHOICES = [
        ('happy', 'Весёлое / поднять настроение'),
        ('sad', 'Грустное / трогательное'),
        ('excited', 'Адреналин / напряжение'),
        ('think', 'Подумать / умное'),
        ('relax', 'Расслабиться / лёгкое'),
        ('scary', 'Страшное / пощекотать нервы'),
        ('romantic', 'Романтическое'),
        ('epic', 'Эпичное / масштабное'),
    ]
    title        = models.CharField(max_length=200, verbose_name='Название')
    content_type = models.CharField(max_length=10, choices=CONTENT_CHOICES, default='film', verbose_name='Тип')
    mood         = models.CharField(max_length=10, choices=MOOD_CHOICES, blank=True, verbose_name='Настроение')
    description  = models.TextField(blank=True, verbose_name='Описание')
    release_year = models.IntegerField(null=True, blank=True, verbose_name='Год выхода',
                       validators=[MinValueValidator(1900), MaxValueValidator(2100)])
    rating       = models.FloatField(default=0.0, verbose_name='Рейтинг')
    poster       = models.ImageField(upload_to='posters/', blank=True, null=True, verbose_name='Постер (файл)')
    poster_url   = models.URLField(blank=True, verbose_name='Ссылка на постер')
    trailer_url  = models.URLField(blank=True, verbose_name='Ссылка на трейлер YouTube')
    video_url    = models.URLField(blank=True, verbose_name='Ссылка на видео (YouTube/embed)')
    video_file   = models.FileField(
                       upload_to='videos/', blank=True, null=True,
                       validators=[FileExtensionValidator(['mp4', 'webm', 'ogg', 'ogv', 'mov', 'mkv', 'avi'])],
                       verbose_name='Видеофайл (загрузить с устройства)',
                       help_text='Загрузите файл фильма или серии. Лучше всего mp4 или webm — они играют прямо в браузере.')
    genres       = models.ManyToManyField(Genre, related_name='movies', blank=True, verbose_name='Жанры')
    actors       = models.ManyToManyField(Person, related_name='movies_as_actor',
                       blank=True, limit_choices_to={'role__in': ['actor','both']}, verbose_name='Актёры')
    directors    = models.ManyToManyField(Person, related_name='movies_as_director',
                       blank=True, limit_choices_to={'role__in': ['director','both']}, verbose_name='Режиссёры')
    added_by     = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                       related_name='added_movies', verbose_name='Добавил пользователь')
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Фильм'
        verbose_name_plural = 'Фильмы'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} ({self.release_year})'

    def get_youtube_embed(self):
        """Преобразует ссылку YouTube трейлера в embed-ссылку"""
        return self._embed(self.trailer_url)

    def get_video_embed(self):
        """Преобразует ссылку YouTube видео в embed-ссылку для просмотра"""
        return self._embed(self.video_url)

    @staticmethod
    def _embed(url):
        if not url:
            return None
        if 'youtu.be/' in url:
            vid = url.split('youtu.be/')[-1].split('?')[0]
        elif 'watch?v=' in url:
            vid = url.split('watch?v=')[-1].split('&')[0]
        elif 'embed/' in url:
            return url
        else:
            return url
        return f'https://www.youtube-nocookie.com/embed/{vid}'

    def get_poster(self):
        """Возвращает постер: файл или ссылку"""
        if self.poster:
            return self.poster.url
        if self.poster_url:
            return self.poster_url
        return None

    def get_video_file(self):
        """URL загруженного видеофайла (если есть)"""
        if self.video_file:
            return self.video_file.url
        return None

    def has_video(self):
        """Есть ли что смотреть: загруженный файл или ссылка"""
        return bool(self.video_file or self.video_url)

    def can_manage(self, user):
        """Может ли пользователь редактировать/удалять: автор или администратор"""
        if not user.is_authenticated:
            return False
        return user.is_staff or self.added_by_id == user.id

    def update_rating(self):
        avg = self.reviews.aggregate(Avg('rating'))['rating__avg']
        self.rating = round(avg, 1) if avg else 0.0
        self.save(update_fields=['rating'])

    def is_favorited_by(self, user):
        if user.is_authenticated:
            return self.favorites.filter(user=user).exists()
        return False

    def get_recommendations(self, limit=6):
        """Похожие фильмы по жанрам"""
        genre_ids = self.genres.values_list('id', flat=True)
        return Movie.objects.filter(genres__in=genre_ids).exclude(pk=self.pk).distinct().order_by('-rating')[:limit]


class Review(models.Model):
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews', verbose_name='Пользователь')
    movie      = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='reviews', verbose_name='Фильм')
    rating     = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(10)], verbose_name='Оценка')
    text       = models.TextField(verbose_name='Текст отзыва')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-created_at']
        unique_together = ('user', 'movie')

    def __str__(self):
        return f'{self.user.username} → {self.movie.title} [{self.rating}/10]'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.movie.update_rating()

    def delete(self, *args, **kwargs):
        movie = self.movie
        super().delete(*args, **kwargs)
        movie.update_rating()


class Favorite(models.Model):
    user     = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites')
    movie    = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='favorites')
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Избранное'
        verbose_name_plural = 'Избранное'
        unique_together = ('user', 'movie')

    def __str__(self):
        return f'{self.user.username} ♥ {self.movie.title}'


# ── ЧАТ / КОММЕНТАРИИ ───────────────────────────────
class Comment(models.Model):
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments')
    movie      = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='comments')
    text       = models.TextField(verbose_name='Комментарий')
    created_at = models.DateTimeField(auto_now_add=True)
    parent     = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, related_name='replies')

    class Meta:
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.user.username}: {self.text[:40]}'


# ── ЛИЧНЫЕ СООБЩЕНИЯ ────────────────────────────────
class Message(models.Model):
    sender     = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiver   = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    text       = models.TextField(verbose_name='Сообщение')
    created_at = models.DateTimeField(auto_now_add=True)
    is_read    = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Сообщение'
        verbose_name_plural = 'Сообщения'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.sender} → {self.receiver}: {self.text[:30]}'


# ── СОВМЕСТНЫЙ ПРОСМОТР (WATCH TOGETHER) ─────────────
def generate_room_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))


class WatchRoom(models.Model):
    """Комната, где несколько человек смотрят один фильм синхронно."""
    code       = models.CharField(max_length=12, unique=True, db_index=True, blank=True, verbose_name='Код комнаты')
    name       = models.CharField(max_length=120, blank=True, verbose_name='Название')
    movie      = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='watch_rooms', verbose_name='Фильм')
    host       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hosted_rooms', verbose_name='Создатель')
    is_playing = models.BooleanField(default=False, verbose_name='Воспроизводится')
    position   = models.FloatField(default=0.0, verbose_name='Позиция, сек')
    is_active  = models.BooleanField(default=True, verbose_name='Активна')
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Комната совместного просмотра'
        verbose_name_plural = 'Комнаты совместного просмотра'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.code} — {self.movie.title}'

    def save(self, *args, **kwargs):
        if not self.code:
            code = generate_room_code()
            while WatchRoom.objects.filter(code=code).exists():
                code = generate_room_code()
            self.code = code
        super().save(*args, **kwargs)

    def current_position(self):
        """Позиция с учётом прошедшего времени, если идёт воспроизведение."""
        if self.is_playing:
            delta = (timezone.now() - self.updated_at).total_seconds()
            return self.position + max(0.0, delta)
        return self.position

    def active_members(self, seconds=15):
        """Кто сейчас в комнате (был активен за последние N секунд)."""
        threshold = timezone.now() - timedelta(seconds=seconds)
        return self.memberships.filter(last_seen__gte=threshold).select_related('user')


class RoomMembership(models.Model):
    """Присутствие пользователя в комнате (для списка «кто смотрит»)."""
    room      = models.ForeignKey(WatchRoom, on_delete=models.CASCADE, related_name='memberships')
    user      = models.ForeignKey(User, on_delete=models.CASCADE, related_name='room_memberships')
    last_seen = models.DateTimeField(auto_now=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Участник комнаты'
        verbose_name_plural = 'Участники комнат'
        unique_together = ('room', 'user')

    def __str__(self):
        return f'{self.user.username} @ {self.room.code}'


class RoomMessage(models.Model):
    """Сообщение в чате комнаты."""
    room       = models.ForeignKey(WatchRoom, on_delete=models.CASCADE, related_name='messages')
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='room_messages')
    text       = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Сообщение в комнате'
        verbose_name_plural = 'Сообщения в комнатах'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.user.username}: {self.text[:30]}'
