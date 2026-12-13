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


