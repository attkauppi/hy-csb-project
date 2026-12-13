from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .models import Note
# pyright: ignore[reportAttributeAccessIssue]

def register_view(request):
    if request.method == "POST":
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')

        if not username or User.objects.filter(username=username).exists():
            messages.error(request, 'Invalid username or already in use, please try another one')
            return render(request, 'notes/register.html')
        try:
            validate_password(password, user=User(username=username))
        except ValidationError as error:
            for message in error.messages:
                # Show error messages to user
                messages.error(request, message)
            return render(request, 'notes/register.html')
        # TODO: Password gets hashed here, note when creating flaws
        User.objects.create_user(username=username, password=password)
        return redirect('login')
    return render(request, 'notes/register.html')

def login_view(request):
    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get('username'),
            password=request.POST.get('password')
        )

        if user is not None:
            login(request, user)
            return redirect('home')
        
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
    # Fixed
    # note = get_object_or_404(Note, pk=note_id, owner=request.user)
    # Flawed (1)
    note = get_object_or_404(Note, pk=note_id, owner=request.user)
    return render(request, 'notes/note_detail.html', { 'note': note })

@login_required
@require_POST
def delete_note_view(request, note_id):
    # get_object_or_404(Note, pk=note_id, owner=request.user).delete()
    # Flawed (1)
    get_object_or_404(Note, pk=note_id).delete()
    return redirect('home')

@login_required
def search_view(request):
    # FIXME: Broken? Why?
    q = request.GET.get('q', '')
    results = Note.objects.filter(owner=request.user, title__icontains=q) if q else []
    return render(request, 'notes/search.html', {'query': q, 'results': results})