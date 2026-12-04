from django.shortcuts import render, redirect
from django.views.generic import ListView, DetailView, CreateView
from django.urls import reverse_lazy
from django.utils import timezone
from django.db import transaction
from .models import Movie, Session, Ticket


# 1. Список фильмов (CBV)
class MovieListView(ListView):
    model = Movie
    template_name = 'movies/movie_list.html'
    context_object_name = 'movies'
    paginate_by = 5

    def get_queryset(self):
        qs = super().get_queryset()
        genre = self.request.GET.get('genre', '').strip()
        if genre:
            qs = qs.filter(genre__icontains=genre)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['genre'] = self.request.GET.get('genre', '')
        return context


# 2. Карточка фильма (CBV)
class MovieDetailView(DetailView):
    model = Movie
    template_name = 'movies/movie_detail.html'
    context_object_name = 'movie'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['sessions'] = self.object.sessions.select_related('hall').order_by('date', 'time')
        return context


# 3. Добавление фильма (CBV)
class MovieCreateView(CreateView):
    model = Movie
    template_name = 'movies/movie_form.html'
    fields = ['title', 'genre', 'duration', 'rating', 'description']
    success_url = reverse_lazy('movies:movie_list')


# 4. Список сеансов (остался FBV, как и было)
def session_list(request):
    """Сеансы на дату (?date=YYYY-MM-DD) или все будущие"""
    date_str = request.GET.get('date')
    sessions = Session.objects.select_related('movie', 'hall')

    if date_str:
        sessions = sessions.filter(date=date_str)
    else:
        sessions = sessions.filter(date__gte=timezone.now().date())

    sessions = sessions.order_by('date', 'time')

    return render(request, 'movies/session_list.html', {
        'sessions': sessions,
        'date': date_str,
    })


# 5. Покупка билета (FBV с валидацией)
def ticket_create(request):
    if request.method == 'POST':
        session_id = request.POST.get('session')
        seat_row = request.POST.get('seat_row')
        seat = request.POST.get('seat')

        errors = {}
        try:
            session = Session.objects.get(pk=session_id)
        except Session.DoesNotExist:
            errors['session'] = 'Сеанс не найден'

        if not seat_row or not seat_row.isdigit() or int(seat_row) < 1:
            errors['seat_row'] = 'Укажите корректный ряд'
        if not seat or not seat.isdigit() or int(seat) < 1:
            errors['seat'] = 'Укажите корректное место'

        if not errors:
            with transaction.atomic():
                ticket, created = Ticket.objects.get_or_create(
                    session=session, seat_row=int(seat_row), seat=int(seat),
                    defaults={'status': 'продан'}
                )
                if not created:
                    if ticket.status == 'продан':
                        errors['general'] = 'Это место уже занято!'
                    else:
                        ticket.status = 'продан'
                        ticket.save()

            if not errors:
                return redirect('movies:movie_detail', pk=session.movie.pk)

        # Если есть ошибки, показываем форму заново
        sessions = Session.objects.select_related('movie', 'hall').filter(date__gte=timezone.now().date())
        return render(request, 'movies/ticket_form.html', {
            'sessions': sessions,
            'errors': errors,
            'values': request.POST
        })

    # GET запрос
    sessions = Session.objects.select_related('movie', 'hall').filter(date__gte=timezone.now().date())
    return render(request, 'movies/ticket_form.html', {'sessions': sessions})