from django.urls import path
from . import views

app_name = 'movies'

urlpatterns = [
    # Переводим на CBV с помощью .as_view()
    path('movies/', views.MovieListView.as_view(), name='movie_list'),
    path('movies/add/', views.MovieCreateView.as_view(), name='movie_create'),
    path('movies/<int:pk>/', views.MovieDetailView.as_view(), name='movie_detail'),

    path('sessions/', views.session_list, name='session_list'),
    path('tickets/create/', views.ticket_create, name='ticket_create'),
]