from django.contrib import admin
from .models import Genre, Movie, Review, Favorite, Person, Comment, Message, WatchRoom, RoomMembership, RoomMessage

@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ['id', 'name']

@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'role', 'birth_date']
    list_filter = ['role']
    search_fields = ['name']

@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'content_type', 'release_year', 'rating', 'added_by']
    list_filter = ['content_type', 'genres']
    search_fields = ['title']
    filter_horizontal = ['genres', 'actors', 'directors']

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'movie', 'rating', 'created_at']

@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'movie']

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'movie', 'text', 'created_at']

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['id', 'sender', 'receiver', 'is_read', 'created_at']

@admin.register(WatchRoom)
class WatchRoomAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'movie', 'host', 'is_playing', 'is_active', 'created_at']
    list_filter = ['is_active', 'is_playing']
    search_fields = ['code', 'name', 'movie__title', 'host__username']

@admin.register(RoomMembership)
class RoomMembershipAdmin(admin.ModelAdmin):
    list_display = ['room', 'user', 'last_seen']

@admin.register(RoomMessage)
class RoomMessageAdmin(admin.ModelAdmin):
    list_display = ['room', 'user', 'text', 'created_at']
