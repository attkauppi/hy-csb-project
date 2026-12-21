LINK: https://github.com/attkauppi/hy-csb-project

FLAW 1: A01, Broken Access Control

Links to the flaws/fixes in code:

 - note_detail_view: https://github.com/attkauppi/hy-csb-project/blob/main/notes/views.py#L87)
 - delete_note_view: https://github.com/attkauppi/hy-csb-project/blob/main/notes/views.py#L97)

Description of flaw:

This flaw removed the ownership check from both the detailed note view (`note_detail_view`) and the note deletion view (`delete_note_view`). The relevant code block in, e.g., `delete_note_view` looks like this (unflawed):

@login_required
@require_POST
def delete_note_view(request, note_id):
    get_object_or_404(Note, pk=note_id, owner=request.user).delete() # This is what we'll break
    return redirect('home')

After flaw, we stop checking ownership

@login_required
@require_POST
def delete_note_view(request, note_id):
    get_object_or_404(Note, pk=note_id).delete() # This is what we'll break
    return redirect('home')

How to fix:

We restore checking the ownership by uncommenting the lines marked as Fixed and commenting the lines marked as flawed.


FLAW 2: A02, Cryptographic Failures

Links to the flaws/fixes in code:
 - settings.py: https://github.com/attkauppi/hy-csb-project/blob/main/mysite/settings.py#L84

 Description of the flaw:

 In this flaw, we're using a completely insecure hash (MD5) to store our users' passwords. This is managed in `settings.py` by adding this setting (this is the unflawed version):

# Password hashing
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    'django.contrib.auth.hashers.MD5PasswordHasher',
]

Let's explain how this works. So, let's assume we have a brown-field project and we have inherited a set user passwords stored in MD5, but, obviously, we want to improve security. Therefore, we allow the current users to continue logging in with the MD5 hash, but as soon as they log in for the first time into the newly configured project, their password now gets rehashed using the `PBKDF2PasswordHasher`. For new users just now registering, they use the `PBKDF2PasswordHasher` by default. This allows us to slowly migrate our passwords to the new hashing system.

Why this is a flaw: should our database ever get leaked in a security incident, the hackers/crackers could very easily just get the plaintext password for any user, if we kept using the MD5 hashing algorithm. The flawed version does not have the `PBKDF2PasswordHasher`, but simply `MD5PasswordHasher`, which keeps our passwords wholly insecure.

PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]

How to fix the flaw:

Uncommenting the fixed version will fix the flaw, but not vice versa. If you first have the fixed version enabled, the fix will not work. Note that you must also comment the lines marked as Flawed.


FLAW 3: A03 Injection (SQL)

Links to the flaws/fixes in code:
 - search_view: https://github.com/attkauppi/hy-csb-project/blob/main/notes/views.py#L108

Description of the flaw:

This flaw harnesses the power of SQL to reject the benefits of using an ORMs to implement an SQL injection vulnerability. This targets the Search function specifically. The fixed version of the search function looks like this:

@login_required
def search_view(request):
    # Fixed
    q = request.GET.get('q', '')
    results = Note.objects.filter(owner=request.user, title__icontains=q).values_list('id', 'title', 'body') if q else []
    return render(request, 'notes/search.html', {'query': q, 'results': results})

Now to completely destroy it, we'll just roll our own search function:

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

Now, if we give the query something like `q = ' OR 1=1 --`, the query in the above flawed sql becomes something like `WHERE owner_id = 2 AND title LIKE '%' or 1=1 --'`, which gives us all the notes stored in the server, but we could have done something much more malicious as well, like dropped the database or accessed user records.

How to fix the flaw:

Uncomment the lines marked as Fixed and comment the lines marked as flawed.

The alternative way to fix the flawed query would have been to use a parametrized query, which would've looked something like this:

cursor.execute(
    "SELECT id, title, body FROM notes_note "
    "WHERE owner_id = %s AND title LIKE %s",
    [request.user.id, '%' + query + '%'],
)


FLAW 4: A07 Identification and Authorization Failures

Links to the flaws/fixes in code:
 - register_view: https://github.com/attkauppi/hy-csb-project/blob/main/notes/views.py#L28

Description of the flaw:

This flaw focuses on the validation of passwords in the register view. Let's assume we didn't validate the password. This would allow any and all passwords to be used; even extremely weak ones. Let's say "Dave" wants to use the Note app, but has a poor memory, so he is hopeful he can set his password to be 1. This block of code is what uses the default validators in Django and sets that there's at least an 8 character minimum for password length. If we allowed short password's like Dave's, we would be extremely vulnerable to even the most trivial dictionary attack (assuming someone's dictionary contains digits).

The unflawed version of the code looks like this:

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

The flawed version looks like this: 

def register_view(request):
    ...
        # NO VALIDATION HERE
        # Flaw 4, only this remains and the above is commented out (no validation)
        User.objects.create_user(username=username, password=password)
        return redirect('login')
    return render(request, 'notes/register.html')

How to fix the flaw:

Uncomment the lines marked as fixed and comment the lines marked as flawed.


FLAW 5: A09 Security Logging and Monitoring Failures

Links to the flaws/fixes in code:
 - settings.py logger: https://github.com/attkauppi/hy-csb-project/blob/main/mysite/settings.py#L114
 - login_view: https://github.com/attkauppi/hy-csb-project/blob/main/notes/views.py#L56

Description of the flaw:

The fix for this flaw is in two parts. First it's necessary to change the relevant logger settings in `settings.py` and then it's necessary to uncomment the fixed lines in the `login_view` functions code that relate to logging. This flaw would allow a person to, for example, keep brute forcing a password until it succeeds and we would have no logs of it whatsoever. 

If we for example tried logging in as Alice using the wrong password, we'd get a warning in the logs of this Note app running telling us that something malicious might be going on. Especially, if we get repeated wrong password attempts from the same user.

Without the logging enabled, we would have absolutely not indication that there's someone hammering away at our login endpoint, which would allow someone to brute force Alice's or anyone else's endpoint. With the logging enabled, we could take action and, for example, ban the bad actor's IP address or have some more sophisticated way of dealing with them.



AI USE:

No AI was used.
