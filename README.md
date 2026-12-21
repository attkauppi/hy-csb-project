# hy-csb-project

Do not install or deploy, intentionally vulnerable

Link to the repository: https://github.com/attkauppi/hy-csb-project

## Installation instructions

Run the following commmands:

1. Clone:

```
git clone https://github.com/attkauppi/hy-csb-project.git
```

2. Enter repo 

```
cd <repo-name-in-the-folder-you-cloned-it-into>
```

3. Set up a python environment (requires Python 3.10 or newer)

```
python3 -m venv venv
```

4. Activate the virtual environment

```
source venv/bin/activate
```

On windows

```
source venv\Scripts\activate
```

5. Install requirements

```
pip install -r requirements.txt
```

6. Run migrations

```
python manage.py migrate
```

7. Create superuser

```
python manage.py createsuperuser
```

8. Run server

```
python manage.py runserver
```

Everything should be working now.

## Flaws

### Flaw 1: A01, Broken Access Control

Links to the flaws/fixes in code:

 - [note_detail_view](https://github.com/attkauppi/hy-csb-project/blob/main/notes/views.py#L87)
 - [delete_note_view](https://github.com/attkauppi/hy-csb-project/blob/main/notes/views.py#L97)

This flaw removed the ownership check from both the detailed note view (`note_detail_view`) and the note deletion view (`delete_note_view`). The relevant code block in, e.g., `delete_note_view` looks like this (unflawed):

```python
@login_required
@require_POST
def delete_note_view(request, note_id):
    get_object_or_404(Note, pk=note_id, owner=request.user).delete() # This is what we'll break
    return redirect('home')
```

After flaw, we stop checking ownership

```python
@login_required
@require_POST
def delete_note_view(request, note_id):
    get_object_or_404(Note, pk=note_id).delete() # This is what we'll break
    return redirect('home')
```

#### Screenshots before the flaw is fixed

Alice has a note stored at: `http://127.0.0.1:8000/notes/2/`

![Alice's-note](./screenshots/flaw-1-before-1.png)

![Bob-too-much-access](./screenshots/flaw-1-before-2.png)


Now Bob has access to the note, because the `@login_required` block only checks authentication, but not authorization, which we just broke. Ids are sequential so now Bob can access any and all notes (even ones that aren't Bob's! :surprised-pikachu:)


#### Screenshots after the flaw has been fixed

Now, after the fix, when logged in as Bob, we can't access it:

![Bob-no-access](./screenshots/flaw-1-after-1.png)


### Flaw 2: A02, Cryptographic Failures

Links to the flaws/fixes in code:
 - [settings.py](https://github.com/attkauppi/hy-csb-project/blob/main/mysite/settings.py#L84)

In this flaw, we're using a completely insecure hash (MD5) to store our users' passwords. This is managed in `settings.py` by adding this setting (this is the unflawed version):

```python
# Password hashing
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    'django.contrib.auth.hashers.MD5PasswordHasher',
]
```

Let's explain how this works. So, let's assume we have a brown-field project and we have inherited a set user passwords stored in MD5, but, obviously, we want to improve security. Therefore, we allow the current users to continue logging in with the MD5 hash, but as soon as they log in for the first time into the newly configured project, their password now gets rehashed using the `PBKDF2PasswordHasher`. For new users just now registering, they use the `PBKDF2PasswordHasher` by default. This allows us to slowly migrate our passwords to the new hashing system.

Why this is a flaw: should our database ever get leaked in a security incident, the hackers/crackers could very easily just get the plaintext password for any user, if we kept using the MD5 hashing algorithm. The flawed version does not have the `PBKDF2PasswordHasher`, but simply `MD5PasswordHasher`, which keeps our passwords wholly insecure.

```python
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]
```

Uncommenting the fixed version will fix the flaw, but not vice versa. If you first have the fixed version enabled, the fix will not work. 

#### Screenshot before the flaw is fixed

![Alice-insecure-pass](./screenshots/flaw-2-before-1.png)


#### Screenshot after the flaw is fixed

![Alice-secure-pass](./screenshots/flaw-2-after-1.png)

### Flaw 3: A03 Injection (SQL)

Links to the flaws/fixes in code:
 - [search_view](https://github.com/attkauppi/hy-csb-project/blob/main/notes/views.py#L106)

This flaw harnesses the power of SQL to reject the benefits of using an ORMs to implement an SQL injection vulnerability. This targets the Search function specifically. The fixed version of the search function looks like this:

```python
@login_required
def search_view(request):
    # Fixed
    q = request.GET.get('q', '')
    results = Note.objects.filter(owner=request.user, title__icontains=q).values_list('id', 'title', 'body') if q else []
    return render(request, 'notes/search.html', {'query': q, 'results': results})
```

Now to completely destroy it, we'll just roll our own search function:

```python
@login_required
def search_view(request):
    q = request.GET.get('q', '')
    # Fixed
    # results = Note.objects.filter(owner=request.user, title__icontains=q).values_list('id', 'title', 'body') if q else []

    # # Flawed (3):
    results = []
    if q:
        with connection.cursor() as cursor:
            sql = ("SELECT id, title, body FROM notes_note "
                   "WHERE owner_id = " + str(request.user.id) +
                   " AND title LIKE '%" + q + "%'")
            cursor.execute(sql)
            results = cursor.fetchall()
    # # Flawed (3) ends above, comment betweening rows
    return render(request, 'notes/search.html', {'query': q, 'results': results})
```

Now, if we give the query something like `q = ' OR 1=1 --`, the query in the above flawed sql becomes something like `WHERE owner_id = 2 AND title LIKE '%' or 1=1 --'`, which gives us all the notes stored in the server, but we could have done something much more malicious as well, like dropped the database or accessed user records.

The alternative way to fix the flawed query would have been to use a parametrized query, which would've looked something like this: 

```python
cursor.execute(
    "SELECT id, title, body FROM notes_note "
    "WHERE owner_id = %s AND title LIKE %s",
    [request.user.id, '%' + query + '%'],
)
```

#### Screenshots before the flaw is fixed

![Search-flawed](./screenshots/flaw-3-before-1.png)


#### Screenshots after the flaw is fixed

![Search-unflawed](./screenshots/flaw-3-after-1.png)

### Flaw 4: A07 Identification and Authorization Failures

Links to the flaws/fixes in code:
 - [register_view](https://github.com/attkauppi/hy-csb-project/blob/main/notes/views.py#L28)

This flaw focuses on the validation of passwords in the register view. Let's assume we didn't validate the password. This would allow any and all passwords to be used; even extremely weak ones. Let's say "Dave" wants to use the Note app, but has a poor memory, so he is hopeful he can set his password to be 1. This block of code is what uses the default validators in Django and sets that there's at least an 8 character minimum for password length. If we allowed short password's like Dave's, we would be extremely vulnerable to even the most trivial dictionary attack (assuming someone's dictionary contains digits).

The unflawed version of the code looks like this:

```python
def register_view(request):
    ...
        # Fixed version of Flaw 4:
        try:
            validate_password(password, user=User(username=username))
        except ValidationError as error:
            for message in error.messages:
                # Show error messages to user
                messages.error(request, message)
            return render(request, 'notes/register.html')
        # Flaw 4, only this remains and the above is commented out (no validation)
        User.objects.create_user(username=username, password=password)
        return redirect('login')
    return render(request, 'notes/register.html')
```

The flawed version looks like this: 

```python
def register_view(request):
    ...
        # NO VALIDATION HERE
        # Flaw 4, only this remains and the above is commented out (no validation)
        User.objects.create_user(username=username, password=password)
        return redirect('login')
    return render(request, 'notes/register.html')
```

#### Screenshots before the flaw is fixed

Dave successfully registers and just gets redirected to the login page

![dave-registration-succeeds](./screenshots/flaw-4-before-1.png)

![dave-registration-succeeds-2](./screenshots/flaw-4-before-2.png)


#### Screenshots after the flaw is fixed

Dave tries to register with password 1 and gets a bunch of validation errors:

![Dave-registration-fails](./screenshots/flaw-4-after-1.png)


### Flaw 5: A09 Security Logging and Monitoring Failures

Links to the flaws/fixes in code:
 - [settings.py logger](https://github.com/attkauppi/hy-csb-project/blob/main/mysite/settings.py#L114)
 - [login_view](https://github.com/attkauppi/hy-csb-project/blob/main/notes/views.py#L56)


The fix for this flaw is in two parts. First it's necessary to change the relevant logger settings in `settings.py` and then it's necessary to uncomment the fixed lines in the `login_view` functions code that relate to logging. This flaw would allow a person to, for example, keep brute forcing a password until it succeeds and we would have no logs of it whatsoever. 

#### Screenshots before the flaw is fixed 

Now, when we have disabled the logging, we get absolutely nothing. No real indication something bad could be going on, just a non-descript line stating that someone got a 200 HTTP response which tells us nothing:

![alice-wrong-pass-no-warning](./screenshots/flaw-5-before-1.png)

#### Screenshots after the flaw is fixed  

Let's for example, first try logging in as Alice using the wrong password and see how that looks like in the fixed version and we get logs that would catch that someone is hammering the login endpoint with the wrong password. If it kept up, we could, for example, ban their IP or have some more sophisticated way to prevent them from doing this:

![alice-wrong-pass](./screenshots/flaw-5-after-1.png)