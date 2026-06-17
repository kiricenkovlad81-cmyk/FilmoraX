from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('ai/', views.ai_picker, name='ai_picker'),
    path('movie/<int:pk>/', views.movie_detail, name='movie_detail'),
    path('genre/<int:pk>/', views.genre_list, name='genre_list'),
    path('movie/add/', views.movie_add, name='movie_add'),
    path('movie/<int:pk>/edit/', views.movie_edit, name='movie_edit'),
    path('movie/<int:pk>/delete/', views.movie_delete, name='movie_delete'),
    path('review/<int:pk>/delete/', views.review_delete, name='review_delete'),
    path('comment/<int:pk>/delete/', views.comment_delete, name='comment_delete'),
    path('movie/<int:pk>/favorite/', views.toggle_favorite, name='toggle_favorite'),
    path('favorites/', views.favorites, name='favorites'),
    path('recommendations/', views.recommendations, name='recommendations'),
    path('persons/', views.person_list, name='person_list'),
    path('person/<int:pk>/', views.person_detail, name='person_detail'),
    path('person/add/', views.person_add, name='person_add'),
    path('messages/', views.inbox, name='inbox'),
    path('messages/<int:user_id>/', views.conversation, name='conversation'),
    path('messages/<int:user_id>/send/', views.send_message, name='send_message'),
    path('profile/', views.profile, name='profile'),
    path('user/<int:user_id>/', views.user_profile, name='user_profile'),

    # Совместный просмотр
    path('together/', views.rooms, name='rooms'),
    path('together/create/', views.room_create, name='room_create'),
    path('together/create/<int:movie_pk>/', views.room_create, name='room_create_movie'),
    path('together/join/', views.room_join, name='room_join'),
    path('r/<str:code>/', views.room_detail, name='room_detail'),
    path('r/<str:code>/state/', views.room_state, name='room_state'),
    path('r/<str:code>/control/', views.room_control, name='room_control'),
    path('r/<str:code>/chat/', views.room_chat, name='room_chat'),
    path('r/<str:code>/leave/', views.room_leave, name='room_leave'),

    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
]
