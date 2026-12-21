import logging

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.db import connection
from .models import Note
# pyright: ignore[reportAttributeAccessIssue]

logger = logging.getLogger('security')

def client_ip(request):
    return request.META.get('REMOTE_ADDR', 'unknown')

def register_view(request):
    if request.method == "POST":
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')

        if not username or User.objects.filter(username=username).exists():
            messages.error(request, 'Invalid username or already in use, please try another one')
            return render(request, 'notes/register.html')
        # Fixed version of Flaw 4:
        # try:
        #     validate_password(password, user=User(username=username))
        # except ValidationError as error:
        #     for message in error.messages:
        #         # Show error messages to user
        #         messages.error(request, message)
        #     return render(request, 'notes/register.html')
        # Flaw 4, only this remains and the above is commented out (no validation)
        User.objects.create_user(username=username, password=password)
        return redirect('login')
    return render(request, 'notes/register.html')

def login_view(request):
    if request.method == "POST":
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)

            # Flaw 5,  Fixed version:
            # logger.info("Successful login: user=%r, ip=%s", username, client_ip(request))
            return redirect('home')
        
        # Flaw 5, fixed version:
        # logger.warning('FAILED login: user=%r, ip=%s', username, client_ip(request))
        messages.error(request, 'Invalid username or password. Please try again.')
    
    return render(request, 'notes/login.html')

@require_POST
def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def home_view(request):
    notes = Note.objects.filter(owner=request.user).order_by('-created_at')
    return render(request, 'notes/home.html', { 'notes': notes })

@login_required
@require_POST
def add_note_view(request):
    Note.objects.create(
        owner=request.user,
        title=request.POST['title'],
        body=request.POST['body']
    )
    return redirect('home')

@login_required
def note_detail_view(request, note_id):
    # Fixed version for flaw 1
    # note = get_object_or_404(Note, pk=note_id, owner=request.user)
    # Flawed (1)
    note = get_object_or_404(Note, pk=note_id)
    # Flawed (1) ends above
    return render(request, 'notes/note_detail.html', { 'note': note })

@login_required
@require_POST
def delete_note_view(request, note_id):
    # Fixed version
    # get_object_or_404(Note, pk=note_id, owner=request.user).delete()
    # Flawed (1)
    get_object_or_404(Note, pk=note_id).delete()
    # flawed (1) ends above, comment betweening rows
    return redirect('home')

@login_required
def search_view(request):
    q = request.GET.get('q', '')
    # Fixed
    results = Note.objects.filter(owner=request.user, title__icontains=q).values_list('id', 'title', 'body') if q else []

    # # # Flawed (3):
    # results = []
    # if q:
    #     with connection.cursor() as cursor:
    #         sql = ("SELECT id, title, body FROM notes_note "
    #                "WHERE owner_id = " + str(request.user.id) +
    #                " AND title LIKE '%" + q + "%'")
    #         cursor.execute(sql)
    #         results = cursor.results = []
    # if q:
    #     with connection.cursor() as cursor:
    #         sql = ("SELECT id, title, body FROM notes_note "
    #                "WHERE owner_id = " + str(request.user.id) +
    #                " AND title LIKE '%" + q + "%'")
    #         cursor.execute(sql)
    #         results = cursor.fefetchall()
    # Flawed (3) ends above, comment betweening rows
    return render(request, 'notes/search.html', {'query': q, 'results': results})