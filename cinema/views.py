from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q, Count
from django.utils import timezone
from django.views.decorators.http import require_POST
import json

from .models import Movie, Genre, Review, Favorite, Person, Comment, Message, WatchRoom, RoomMembership, RoomMessage
from .forms import RegisterForm, MovieForm, ReviewForm, CommentForm, MessageForm, PersonForm
from . import ai_recommender


# ── ИИ-ПОДБОР ПО НАСТРОЕНИЮ ──────────────────────────
def ai_picker(request):
    results = None
    mood = request.GET.get('mood', '')
    content_type = request.GET.get('content_type', '')
    genre_name = request.GET.get('genre_name', '')
    min_rating = request.GET.get('min_rating', '')
    min_year = request.GET.get('min_year', '')

    if mood or content_type or genre_name or min_rating or min_year:
        raw = ai_recommender.recommend(
            mood=mood or None,
            content_type=content_type or None,
            genre_name=genre_name or None,
            min_year=int(min_year) if min_year else None,
            min_rating=float(min_rating) if min_rating else 0,
        )
        results = [(m, score, ai_recommender.explain_match(m, mood)) for m, score in raw]

    return render(request, 'cinema/ai_picker.html', {
        'results': results,
        'moods': Movie.MOOD_CHOICES,
        'genres': Genre.objects.all(),
        'selected_mood': mood,
        'selected_type': content_type,
        'selected_genre': genre_name,
        'selected_rating': min_rating,
        'selected_year': min_year,
    })


# ── ГЛАВНАЯ ──────────────────────────────────────────
def index(request):
    movies = Movie.objects.prefetch_related('genres').all()
    q = request.GET.get('q', '').strip()
    genre_id = request.GET.get('genre')
    ctype = request.GET.get('type', '')
    if q:
        movies = movies.filter(Q(title__icontains=q) | Q(description__icontains=q))
    if genre_id:
        movies = movies.filter(genres__id=genre_id)
    if ctype:
        movies = movies.filter(content_type=ctype)
    genres = Genre.objects.all()
    top_movies = Movie.objects.order_by('-rating')[:5]
    return render(request, 'cinema/index.html', {
        'movies': movies, 'genres': genres,
        'q': q, 'selected_genre': genre_id, 'top_movies': top_movies,
        'selected_type': ctype,
    })


# ── ФИЛЬМ ────────────────────────────────────────────
def movie_detail(request, pk):
    movie = get_object_or_404(Movie, pk=pk)
    reviews = movie.reviews.select_related('user').all()
    comments = movie.comments.filter(parent=None).select_related('user').prefetch_related('replies__user')
    is_favorited = movie.is_favorited_by(request.user)
    user_review = reviews.filter(user=request.user).first() if request.user.is_authenticated else None
    recommendations = movie.get_recommendations()
    embed_url = movie.get_youtube_embed()
    video_embed = movie.get_video_embed()

    review_form = ReviewForm()
    comment_form = CommentForm()

    if request.method == 'POST' and request.user.is_authenticated:
        if 'review_submit' in request.POST:
            if user_review:
                messages.warning(request, 'Вы уже оставили отзыв.')
            else:
                review_form = ReviewForm(request.POST)
                if review_form.is_valid():
                    r = review_form.save(commit=False)
                    r.user = request.user; r.movie = movie; r.save()
                    messages.success(request, 'Отзыв добавлен!')
                    return redirect('movie_detail', pk=pk)

        elif 'comment_submit' in request.POST:
            comment_form = CommentForm(request.POST)
            if comment_form.is_valid():
                c = comment_form.save(commit=False)
                c.user = request.user; c.movie = movie
                parent_id = request.POST.get('parent_id')
                if parent_id:
                    c.parent = get_object_or_404(Comment, pk=parent_id)
                c.save()
                messages.success(request, 'Комментарий добавлен!')
                return redirect('movie_detail', pk=pk)

    return render(request, 'cinema/movie_detail.html', {
        'movie': movie, 'reviews': reviews, 'comments': comments,
        'review_form': review_form, 'comment_form': comment_form,
        'is_favorited': is_favorited, 'user_review': user_review,
        'recommendations': recommendations, 'embed_url': embed_url, 'video_embed': video_embed,
        'can_manage': movie.can_manage(request.user),
    })


def genre_list(request, pk):
    genre = get_object_or_404(Genre, pk=pk)
    movies = genre.movies.prefetch_related('genres').all()
    return render(request, 'cinema/genre_list.html', {'genre': genre, 'movies': movies})


# ── CRUD ФИЛЬМОВ ─────────────────────────────────────
@login_required
def movie_add(request):
    form = MovieForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        movie = form.save(commit=False)
        movie.added_by = request.user
        movie.save()
        form.save_m2m()
        messages.success(request, f'«{movie.title}» добавлен!')
        return redirect('movie_detail', pk=movie.pk)
    return render(request, 'cinema/movie_form.html', {'form': form, 'title': 'Добавить фильм или сериал'})


@login_required
def movie_edit(request, pk):
    movie = get_object_or_404(Movie, pk=pk)
    if not movie.can_manage(request.user):
        messages.error(request, 'Вы можете редактировать только то, что добавили сами.')
        return redirect('movie_detail', pk=pk)
    form = MovieForm(request.POST or None, request.FILES or None, instance=movie)
    if form.is_valid():
        form.save()
        messages.success(request, 'Фильм обновлён!')
        return redirect('movie_detail', pk=movie.pk)
    return render(request, 'cinema/movie_form.html', {'form': form, 'title': 'Редактировать', 'movie': movie})


@login_required
def movie_delete(request, pk):
    movie = get_object_or_404(Movie, pk=pk)
    if not movie.can_manage(request.user):
        messages.error(request, 'Вы можете удалять только то, что добавили сами.')
        return redirect('movie_detail', pk=pk)
    if request.method == 'POST':
        movie.delete()
        messages.success(request, 'Фильм удалён.')
        return redirect('index')
    return render(request, 'cinema/movie_confirm_delete.html', {'movie': movie})


# ── ОТЗЫВЫ ───────────────────────────────────────────
@login_required
def review_delete(request, pk):
    review = get_object_or_404(Review, pk=pk, user=request.user)
    movie_pk = review.movie.pk
    review.delete()
    messages.success(request, 'Отзыв удалён.')
    return redirect('movie_detail', pk=movie_pk)


# ── КОММЕНТАРИИ ──────────────────────────────────────
@login_required
def comment_delete(request, pk):
    comment = get_object_or_404(Comment, pk=pk, user=request.user)
    movie_pk = comment.movie.pk
    comment.delete()
    return redirect('movie_detail', pk=movie_pk)


# ── ИЗБРАННОЕ ────────────────────────────────────────
@login_required
def toggle_favorite(request, pk):
    movie = get_object_or_404(Movie, pk=pk)
    fav, created = Favorite.objects.get_or_create(user=request.user, movie=movie)
    if not created:
        fav.delete()
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'added': created})
    return redirect('movie_detail', pk=pk)


@login_required
def favorites(request):
    fav_movies = Movie.objects.filter(favorites__user=request.user).prefetch_related('genres')
    return render(request, 'cinema/favorites.html', {'movies': fav_movies})


# ── РЕКОМЕНДАЦИИ ─────────────────────────────────────
@login_required
def recommendations(request):
    fav_genres = Genre.objects.filter(movies__favorites__user=request.user)
    reviewed_ids = request.user.reviews.values_list('movie_id', flat=True)
    fav_ids = request.user.favorites.values_list('movie_id', flat=True)
    movies = Movie.objects.filter(genres__in=fav_genres)\
        .exclude(id__in=list(reviewed_ids) + list(fav_ids))\
        .distinct().order_by('-rating')[:12]
    if not movies:
        movies = Movie.objects.order_by('-rating')[:12]
    return render(request, 'cinema/recommendations.html', {'movies': movies})


# ── АКТЁРЫ / РЕЖИССЁРЫ ───────────────────────────────
def person_list(request):
    role = request.GET.get('role', '')
    persons = Person.objects.all()
    if role:
        persons = persons.filter(role__in=[role, 'both'])
    return render(request, 'cinema/person_list.html', {'persons': persons, 'role': role})


def person_detail(request, pk):
    person = get_object_or_404(Person, pk=pk)
    movies_acted = person.movies_as_actor.all()
    movies_directed = person.movies_as_director.all()
    return render(request, 'cinema/person_detail.html', {
        'person': person, 'movies_acted': movies_acted, 'movies_directed': movies_directed
    })


@login_required
def person_add(request):
    if not request.user.is_staff:
        return redirect('person_list')
    form = PersonForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        p = form.save()
        messages.success(request, f'{p.name} добавлен!')
        return redirect('person_detail', pk=p.pk)
    return render(request, 'cinema/person_form.html', {'form': form, 'title': 'Добавить персону'})


# ── ЛИЧНЫЕ СООБЩЕНИЯ ─────────────────────────────────
@login_required
def inbox(request):
    conversations = User.objects.filter(
        Q(sent_messages__receiver=request.user) | Q(received_messages__sender=request.user)
    ).exclude(pk=request.user.pk).distinct()
    unread_count = Message.objects.filter(receiver=request.user, is_read=False).count()
    return render(request, 'cinema/inbox.html', {
        'conversations': conversations, 'unread_count': unread_count
    })


@login_required
def conversation(request, user_id):
    other = get_object_or_404(User, pk=user_id)
    msgs = Message.objects.filter(
        Q(sender=request.user, receiver=other) | Q(sender=other, receiver=request.user)
    ).order_by('created_at')
    msgs.filter(receiver=request.user, is_read=False).update(is_read=True)
    form = MessageForm(request.POST or None)
    if form.is_valid():
        m = form.save(commit=False)
        m.sender = request.user; m.receiver = other; m.save()
        return redirect('conversation', user_id=user_id)
    return render(request, 'cinema/conversation.html', {'other': other, 'msgs': msgs, 'form': form})


@login_required
def send_message(request, user_id):
    other = get_object_or_404(User, pk=user_id)
    form = MessageForm(request.POST or None)
    if form.is_valid():
        m = form.save(commit=False)
        m.sender = request.user; m.receiver = other; m.save()
        messages.success(request, 'Сообщение отправлено!')
        return redirect('conversation', user_id=user_id)
    return render(request, 'cinema/send_message.html', {'other': other, 'form': form})


# ── ПРОФИЛЬ ──────────────────────────────────────────
@login_required
def profile(request):
    user_reviews = request.user.reviews.select_related('movie').all()
    fav_movies = Movie.objects.filter(favorites__user=request.user)
    unread = Message.objects.filter(receiver=request.user, is_read=False).count()
    return render(request, 'cinema/profile.html', {
        'user_reviews': user_reviews, 'fav_movies': fav_movies, 'unread': unread
    })


def user_profile(request, user_id):
    other = get_object_or_404(User, pk=user_id)
    user_reviews = other.reviews.select_related('movie').all()
    return render(request, 'cinema/user_profile.html', {'other': other, 'user_reviews': user_reviews})


# ── АУТЕНТИФИКАЦИЯ ───────────────────────────────────
def register_view(request):
    if request.user.is_authenticated:
        return redirect('index')
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'Добро пожаловать, {user.username}!')
        return redirect('index')
    return render(request, 'cinema/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('index')
    form = AuthenticationForm(data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        return redirect(request.GET.get('next', 'index'))
    return render(request, 'cinema/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('index')


# ── СОВМЕСТНЫЙ ПРОСМОТР (WATCH TOGETHER) ─────────────
def _yt_id_from_embed(embed):
    if embed and 'embed/' in embed:
        return embed.split('embed/')[-1].split('?')[0]
    return None


@login_required
def rooms(request):
    """Список активных комнат + создание/вход по коду."""
    active = (WatchRoom.objects.filter(is_active=True)
              .select_related('movie', 'host')
              .order_by('-created_at')[:30])
    watchable = [m for m in Movie.objects.all()[:200] if m.has_video()]
    return render(request, 'cinema/rooms.html', {'rooms': active, 'watchable': watchable})


@login_required
@require_POST
def room_create(request, movie_pk=None):
    if movie_pk:
        movie = get_object_or_404(Movie, pk=movie_pk)
    else:
        movie = get_object_or_404(Movie, pk=request.POST.get('movie'))
    if not movie.has_video():
        messages.error(request, 'У этого фильма нет видео для совместного просмотра.')
        return redirect('movie_detail', pk=movie.pk)
    name = request.POST.get('name', '').strip()
    room = WatchRoom.objects.create(
        movie=movie, host=request.user,
        name=name or f'Комната {request.user.username}',
    )
    RoomMembership.objects.update_or_create(room=room, user=request.user)
    return redirect('room_detail', code=room.code)


@login_required
@require_POST
def room_join(request):
    code = request.POST.get('code', '').strip().upper()
    room = WatchRoom.objects.filter(code=code, is_active=True).first()
    if not room:
        messages.error(request, 'Комната не найдена — проверьте код.')
        return redirect('rooms')
    return redirect('room_detail', code=room.code)


@login_required
def room_detail(request, code):
    room = get_object_or_404(WatchRoom, code=code, is_active=True)
    RoomMembership.objects.update_or_create(room=room, user=request.user)
    recent = list(room.messages.select_related('user').order_by('-created_at')[:50])[::-1]
    last_msg_id = max((m.id for m in recent), default=0)
    embed = room.movie.get_video_embed()
    return render(request, 'cinema/room.html', {
        'room': room, 'movie': room.movie,
        'recent_messages': recent, 'last_msg_id': last_msg_id,
        'yt_id': _yt_id_from_embed(embed) if not room.movie.video_file else None,
        'video_embed': embed,
        'is_host': room.host_id == request.user.id,
    })


@login_required
def room_state(request, code):
    """JSON: состояние плеера + участники + новые сообщения. Также heartbeat."""
    room = get_object_or_404(WatchRoom, code=code, is_active=True)
    RoomMembership.objects.update_or_create(room=room, user=request.user)

    msgs_qs = room.messages.select_related('user').all()
    after = request.GET.get('after')
    if after:
        try:
            msgs_qs = msgs_qs.filter(id__gt=int(after))
        except (ValueError, TypeError):
            pass
    msgs = [{
        'id': m.id, 'user': m.user.username, 'text': m.text,
        'mine': m.user_id == request.user.id,
        'time': timezone.localtime(m.created_at).strftime('%H:%M'),
    } for m in msgs_qs]

    members = [{
        'name': mem.user.username,
        'host': mem.user_id == room.host_id,
        'me': mem.user_id == request.user.id,
    } for mem in room.active_members()]

    return JsonResponse({
        'is_playing': room.is_playing,
        'position': round(room.current_position(), 2),
        'members': members,
        'member_count': len(members),
        'messages': msgs,
        'host': room.host.username,
    })


@login_required
@require_POST
def room_control(request, code):
    """Кто-то нажал play/pause/перемотал — обновляем общее состояние."""
    room = get_object_or_404(WatchRoom, code=code, is_active=True)
    try:
        data = json.loads(request.body or b'{}')
    except (json.JSONDecodeError, ValueError):
        data = {}
    pos = data.get('position')
    if pos is not None:
        try:
            room.position = max(0.0, float(pos))
        except (ValueError, TypeError):
            pass
    action = data.get('action')
    if action == 'play':
        room.is_playing = True
    elif action == 'pause':
        room.is_playing = False
    RoomMembership.objects.update_or_create(room=room, user=request.user)
    room.save()
    return JsonResponse({'ok': True, 'is_playing': room.is_playing,
                         'position': round(room.current_position(), 2)})


@login_required
@require_POST
def room_chat(request, code):
    room = get_object_or_404(WatchRoom, code=code, is_active=True)
    try:
        data = json.loads(request.body or b'{}')
    except (json.JSONDecodeError, ValueError):
        data = {}
    text = (data.get('text') or '').strip()
    if not text:
        return JsonResponse({'ok': False}, status=400)
    RoomMembership.objects.update_or_create(room=room, user=request.user)
    m = RoomMessage.objects.create(room=room, user=request.user, text=text[:1000])
    return JsonResponse({'ok': True, 'id': m.id})


@login_required
@require_POST
def room_leave(request, code):
    room = get_object_or_404(WatchRoom, code=code)
    RoomMembership.objects.filter(room=room, user=request.user).delete()
    if room.host_id == request.user.id and request.POST.get('close') == '1':
        room.is_active = False
        room.save(update_fields=['is_active'])
    return JsonResponse({'ok': True})
