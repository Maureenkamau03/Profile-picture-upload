# Lesson: Profile Photo Uploads in Flask (the 2018 way)

In this lesson you will let users personalise their profile: add a bio,
name, website and location, and replace their Gravatar with a photo they
upload using a **"Change photo"** button.

We use the classic 2018 Flask style (as in Miguel Grinberg's *Flask
Mega-Tutorial*): one global `app` object in `app/__init__.py`, with
`routes.py`, `models.py`, `forms.py` and `errors.py` in one package. There
are no blueprints and no application factory.

**What you should already have:** user registration and login with
Flask-Login, a `User` model, and Flask-Migrate set up.

---

## Step 0: How file upload works on the web

Before writing code, understand three facts:

1. A normal form sends text. To send a **file**, the `<form>` must use
   `method="post"` **and** `enctype="multipart/form-data"`. Forget this and
   Flask receives only the filename, never the file.
2. In Flask, uploaded files arrive in `request.files`. With Flask-WTF they
   appear in `form.<field>.data` as a Werkzeug `FileStorage` object, which
   has `.filename` and `.save()`, and can be read like a file.
3. **Never trust the upload.** The filename, size and type all come from the
   user. We will check the extension, limit the size, rename the file and
   resize the image.

---

## Step 1: Install Pillow

Pillow is the image library we use to resize photos.

```bash
(venv) $ pip install pillow
(venv) $ pip freeze > requirements.txt
```

---

## Step 2: Configuration (`config.py`)

Add these settings to the `Config` class:

```python
# Flask rejects any request bigger than this (2 MB) with a 413 error
MAX_CONTENT_LENGTH = 2 * 1024 * 1024
# Where uploaded photos are saved on disk
PROFILE_PICS_FOLDER = os.path.join(basedir, 'app', 'static', 'img', 'profile_pics')
# File types we accept
ALLOWED_IMAGE_EXTENSIONS = ['jpg', 'jpeg', 'png', 'gif']
# Photos are shrunk to fit inside this box (width, height) in pixels
PROFILE_PIC_SIZE = (300, 300)
```

Create the folder and keep it in Git with an empty file, but **don't**
commit the users' photos. In `.gitignore`:

```
app/static/img/profile_pics/*
!app/static/img/profile_pics/.gitkeep
```

> **Why `static/`?** Files in `app/static/` can be served directly with
> `url_for('static', filename=...)`, so we don't need a special route.

---

## Step 3: Profile fields in the model (`app/models.py`)

```python
class User(UserMixin, db.Model):
    # ... id, username, email, password_hash, created_at ...
    first_name = db.Column(db.String(64))
    last_name = db.Column(db.String(64))
    bio = db.Column(db.String(300))
    website = db.Column(db.String(200))
    location = db.Column(db.String(100))
    profile_pic = db.Column(db.String(64))   # filename only; None = use Gravatar
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
```

> **Key idea:** we store only the **filename** in the database, not the
> image itself. The image lives on disk.

Now teach `avatar()` to prefer the uploaded photo:

```python
def avatar(self, size=128):
    # 1. An uploaded photo wins
    if self.profile_pic:
        return url_for('static', filename='img/profile_pics/' + self.profile_pic)
    # 2. Otherwise fall back to Gravatar
    digest = md5(self.email.lower().encode('utf-8')).hexdigest()
    return 'https://www.gravatar.com/avatar/{}?d=identicon&s={}'.format(digest, size)
```

Every template that calls `user.avatar()` now shows the photo automatically.

Create and apply the migration:

```bash
(venv) $ flask db migrate -m "user profile fields and profile_pic"
(venv) $ flask db upgrade
```

---

## Step 4: Track "last seen" (`app/routes.py`)

```python
@app.before_request
def before_request():
    if current_user.is_authenticated:
        current_user.last_seen = datetime.utcnow()
        db.session.commit()
```

---

## Step 5: The edit profile form (`app/forms.py`)

Flask-WTF provides a `FileField` and a `FileAllowed` validator:

```python
from flask_wtf.file import FileField, FileAllowed

class EditProfileForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=64)])
    first_name = StringField('First name', validators=[Optional(), Length(max=64)])
    last_name = StringField('Last name', validators=[Optional(), Length(max=64)])
    bio = TextAreaField('Bio', validators=[Optional(), Length(max=300)])
    website = StringField('Website', validators=[Optional(), URL(), Length(max=200)])
    location = StringField('Location', validators=[Optional(), Length(max=100)])
    photo = FileField('Profile photo', validators=[
        FileAllowed(app.config['ALLOWED_IMAGE_EXTENSIONS'],
                    'Images only (jpg, jpeg, png, gif).')])
    submit = SubmitField('Save changes')

    def __init__(self, original_username, *args, **kwargs):
        super(EditProfileForm, self).__init__(*args, **kwargs)
        self.original_username = original_username

    def validate_username(self, username):
        if username.data != self.original_username:
            if User.query.filter_by(username=username.data).first() is not None:
                raise ValidationError('Please use a different username.')
```

Points to discuss:
- The photo is **optional**, so there is no `FileRequired()`. A user can save
  their bio without uploading anything.
- `FileAllowed` checks the **extension**.
- We pass in `original_username` so a user can keep their own username
  without seeing a "username taken" error.

---

## Step 6: Saving the photo (`app/routes.py`)

```python
import os
import secrets
from PIL import Image

def save_profile_picture(form_picture):
    '''Resize an uploaded photo, save it with a random name and return that name.'''
    _, ext = os.path.splitext(form_picture.filename)
    filename = secrets.token_hex(8) + ext.lower()
    path = os.path.join(app.config['PROFILE_PICS_FOLDER'], filename)

    image = Image.open(form_picture)
    image.thumbnail(app.config['PROFILE_PIC_SIZE'])

    os.makedirs(app.config['PROFILE_PICS_FOLDER'], exist_ok=True)
    image.save(path)
    return filename


def delete_profile_picture(filename):
    '''Remove an old uploaded photo from disk, if there is one.'''
    if filename:
        path = os.path.join(app.config['PROFILE_PICS_FOLDER'], filename)
        if os.path.exists(path):
            os.remove(path)
```

Why each line matters:

| Line | Reason |
|---|---|
| `secrets.token_hex(8) + ext` | A random name avoids clashes (two users uploading `me.jpg`) and never uses the user's filename on disk. That is safer even than `secure_filename()`. |
| `Image.open(...)` | Pillow fails if the file isn't really an image, which gives an extra check beyond the extension. |
| `image.thumbnail(...)` | Shrinks big phone photos (often 4000px and 5 MB) to at most 300×300 while keeping the aspect ratio. |
| `delete_profile_picture(old)` | Without it, every change leaves an orphan file on disk. |

---

## Step 7: The view function (`app/routes.py`)

```python
@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    form = EditProfileForm(current_user.username)
    if form.validate_on_submit():
        if form.photo.data:
            old_picture = current_user.profile_pic
            current_user.profile_pic = save_profile_picture(form.photo.data)
            delete_profile_picture(old_picture)
        current_user.username = form.username.data
        current_user.first_name = form.first_name.data
        current_user.last_name = form.last_name.data
        current_user.bio = form.bio.data
        current_user.website = form.website.data
        current_user.location = form.location.data
        db.session.commit()
        flash('Your changes have been saved.', 'success')
        return redirect(url_for('user', username=current_user.username))
    elif request.method == 'GET':
        form.username.data = current_user.username
        form.first_name.data = current_user.first_name
        form.last_name.data = current_user.last_name
        form.bio.data = current_user.bio
        form.website.data = current_user.website
        form.location.data = current_user.location
    return render_template('edit_profile.html', title='Edit Profile', form=form)
```

- **POST and valid:** save the photo (if one was chosen), update the
  fields, commit, then redirect. This is the *Post/Redirect/Get* pattern.
- **GET:** pre-fill the form with the user's current values.
- We redirect to the profile using the **new** username, in case it changed.

Also add a profile page and a way to go back to Gravatar:

```python
@app.route('/user/<username>')
@login_required
def user(username):
    user = User.query.filter_by(username=username).first_or_404()
    return render_template('profile.html', title='Profile', user=user)


@app.route('/remove_photo', methods=['POST'])
@login_required
def remove_photo():
    delete_profile_picture(current_user.profile_pic)
    current_user.profile_pic = None
    db.session.commit()
    flash('Your photo was removed. Your Gravatar is shown instead.', 'info')
    return redirect(url_for('edit_profile'))
```

> `remove_photo` only accepts **POST** because it changes data. A GET link
> could be triggered by accident, for example by a browser prefetch.

---

## Step 8: The template (`app/templates/edit_profile.html`)

The important part:

```html
<form method="post" enctype="multipart/form-data" novalidate>
  {{ form.hidden_tag() }}

  <img id="photo-preview" src="{{ current_user.avatar(128) }}" class="rounded-circle avatar-lg">

  {{ form.photo(class_='d-none', accept='image/*') }}
  <button type="button" id="change-photo-btn" class="btn btn-outline-primary">Change photo</button>
  {% for error in form.photo.errors %}
    <div class="text-danger small">{{ error }}</div>
  {% endfor %}

  <!-- first_name, last_name, username, bio, website, location ... -->

  {{ form.submit(class_='btn btn-primary') }}
</form>
```

- `enctype="multipart/form-data"`: **the line students most often forget.**
- The real `<input type="file">` is hidden (`d-none`). The pretty
  **Change photo** button opens it.
- `accept='image/*'` makes the file picker show only images. This is a
  convenience, not security, since the server still validates.

See the full file for the field layout and the separate "Remove photo" form.

---

## Step 9: The "Change photo" button (`app/static/js/dashboard.js`)

```javascript
document.addEventListener('DOMContentLoaded', () => {
  const button = document.getElementById('change-photo-btn');
  const input = document.getElementById('photo');
  const preview = document.getElementById('photo-preview');
  const filename = document.getElementById('photo-filename');

  if (!button || !input) return;

  button.addEventListener('click', () => input.click());

  input.addEventListener('change', () => {
    const file = input.files[0];
    if (!file) return;
    preview.src = URL.createObjectURL(file);
    filename.textContent = file.name + ' (click "Save changes" to upload)';
  });
});
```

The preview happens **in the browser only**. Nothing is uploaded until the
user clicks **Save changes**.

To keep non-square photos looking round, `dashboard.css` uses `object-fit: cover`:

```css
.avatar-lg { width: 128px; height: 128px; object-fit: cover; }
```

---

## Step 10: Handling files that are too big (`app/errors.py`)

Because of `MAX_CONTENT_LENGTH`, Flask itself rejects uploads over 2 MB with
a **413 Request Entity Too Large** error. Turn it into a friendly message:

```python
@app.errorhandler(413)
def file_too_large(error):
    flash('That file is too large. The maximum size is 2 MB.', 'danger')
    return redirect(request.referrer or url_for('index'))
```

> The Flask development server sometimes resets the connection instead of
> showing the 413 page. This is a known quirk of the dev server. It works
> properly behind a production server such as Gunicorn.

---

## Step 11: Try it

```bash
(venv) $ pip install -r requirements.txt
(venv) $ flask db upgrade
(venv) $ flask run
```

1. Register and sign in. You'll see your Gravatar (an identicon if your email
   has no Gravatar).
2. Click **Profile → Edit profile**.
3. Click **Change photo**, pick an image, and see the preview.
4. Fill in your bio, names, website and location, then click **Save changes**.
5. Look in `app/static/img/profile_pics/`. There's a new file with a random name.
6. Change your photo again. The old file is deleted.
7. Click **Remove photo**. You're back to Gravatar.

---

## Exercises for the student

1. Try uploading a `.txt` file renamed to `.png`. What stops it? (Hint: Pillow.)
   Wrap `Image.open` in `try/except` and flash a friendly error.
2. Crop photos to a **square** before resizing, so every avatar is the same shape.
3. Show a 32px avatar next to each user's name elsewhere in the app.
4. Count the characters left in the bio (300 max) with JavaScript.
5. Bonus: store uploads outside `static/` and serve them with
   `send_from_directory()`. Why might a real app prefer this?

---

## Note: 2018 vs today

| 2018 style (this lesson) | Modern style |
|---|---|
| Global `app = Flask(__name__)` | `create_app()` application factory |
| Everything in `routes.py` | Blueprints per feature |
| `User.query.get(id)` | `db.session.get(User, id)` |
| `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| Files on local disk | Object storage (S3, Cloudinary) for multi-server apps |

One small modern change was required: `werkzeug.urls.url_parse` (used for
the login `next` page in 2018) was removed in Werkzeug 3, so `routes.py`
uses `urllib.parse.urlsplit` instead. It does the same job.
