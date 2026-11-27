import os
import sqlite3
from flask import Flask, request, redirect, url_for, flash, render_template_string
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "secret123"

# Saan isi-save yung picture?
UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Anong file lang ang pwede?
ALLOWED_EXTENSIONS = {"jpg", "png", "jpeg"}
ALLOWED_MIME = {"image/jpeg", "image/png"}

# 1. Gawa ng table para sa profile
conn = sqlite3.connect("profiles.db")
conn.execute("""
CREATE TABLE IF NOT EXISTS user_profile (
    user_id INTEGER PRIMARY KEY,
    display_name TEXT,
    image_filename TEXT
)
""")
# Ikaw yung User 1
conn.execute("INSERT OR IGNORE INTO user_profile VALUES (1, 'Mary Grace D. Pena', NULL)")
conn.commit()
conn.close()

# 2. Check kung valid yung file
def allowed_file(filename, mimetype):
    ext = filename.rsplit(".", 1)[-1].lower()
    return ext in ALLOWED_EXTENSIONS and mimetype in ALLOWED_MIME

# 3. Dashboard - dito makikita yung name + picture
@app.route("/dashboard")
def dashboard():
    current_user_id = 1  # kunwari ikaw yung naka-login

    conn = sqlite3.connect("profiles.db")
    conn.row_factory = sqlite3.Row
    user = conn.execute("SELECT * FROM user_profile WHERE user_id = ?", (current_user_id,)).fetchone()
    conn.close()

    return render_template_string("""
    <h2>Dashboard</h2>
    <p>Name: {{ user['display_name'] }}</p>

    {% if user['image_filename'] %}
      <img src="{{ url_for('static', filename='uploads/' + user['image_filename']) }}" width="200">
    {% else %}
      <p>No profile picture yet.</p>
    {% endif %}

    <hr>
    <form action="/update" method="POST" enctype="multipart/form-data">
      Display Name: <input type="text" name="display_name" value="{{ user['display_name'] }}"><br><br>
      Upload Image: <input type="file" name="profile_pic" accept=".jpg,.png,.jpeg"><br><br>
      <button type="submit">Update Profile</button>
    </form>

    {% for m in get_flashed_messages() %}
      <p style="color:green">{{ m }}</p>
    {% endfor %}
    """, user=user)

# 4. Update - dito nasi-save yung bagong name + picture
@app.route("/update", methods=["POST"])
def update():
    current_user_id = 1  # ikaw lang pwede mag-update ng profile mo

    new_name = request.form.get("display_name")
    file = request.files.get("profile_pic")

    conn = sqlite3.connect("profiles.db")

    # Kung may in-upload na picture:
    if file and file.filename != "":
        # Check kung jpg/png/jpeg lang
        if not allowed_file(file.filename, file.mimetype):
            flash("Invalid file! Only .jpg, .png, .jpeg allowed.")
            return redirect(url_for("dashboard"))

        # Gawing safe yung filename, hal. "my pic (1).jpg" -> "my_pic_1.jpg"
        filename = secure_filename(file.filename)
        # Save sa static/uploads/
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
        # Save sa database: bagong name + bagong filename
        conn.execute("UPDATE user_profile SET display_name=?, image_filename=? WHERE user_id=?",
                     (new_name, filename, current_user_id))
    else:
        # Kung name lang pinalitan, walang picture
        conn.execute("UPDATE user_profile SET display_name=? WHERE user_id=?",
                     (new_name, current_user_id))

    conn.commit()
    conn.close()
    flash("Profile updated successfully!")
    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    app.run(debug=True)