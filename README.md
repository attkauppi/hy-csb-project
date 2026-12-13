# hy-csb-project
Do not install or deploy, intentionally vulnerable


## Flaws

### Flaw 1: A01, Broken Access Control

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

#### Screenshots before flaw

Alice has a note stored at: `http://127.0.0.1:8000/notes/2/`

![Alice's-note](./screenshots/flaw-1-before-1-as-alice-alices-note1.png)

When logged in as Bob, we can't access it:

![Bob-no-access](./screenshots/flaw-1-before-1-as-bob-alices-note.png)

#### Screenshots after flaw:

Now Bob has access to the note, because the `@login_required` block only checks authentication, but not authorization, which we just broke. Ids are sequential so now Bob can access any and all notes (even ones that aren't Bob's! :surprised-pikachu:)

![Bob-too-much-access](./screenshots/flaw-1-after-1-as-bob-alices-note.png)


### Flaw 2: A02, Cryptographic Failures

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


#### Screenshot before flaw

![Alice-secure-pass](./screenshots/flaw-2-before-as-alice.png)

#### Screenshot after flaw

![Alice-insecure-pass](./screenshots/flaw-2-after-as-alice.png)

### Flaw 3: A03 SQL Injection

