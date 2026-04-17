from flask import Blueprint, render_template
import os

views_bp = Blueprint('views', __name__)

@views_bp.route('/')
def index():
    return render_template('login.html')

@views_bp.route('/dashboard')
def dashboard():
    images_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "frontend", "static", "images", "images")
    )
    hero_images = []

    allowed_extensions = (".jpg", ".jpeg", ".png", ".webp")

    if os.path.isdir(images_dir):
        for filename in sorted(os.listdir(images_dir)):
            lower_name = filename.lower()
            if lower_name.endswith(allowed_extensions):
                hero_images.append(f"/static/images/images/{filename}")

    return render_template('dashboard.html', hero_images=hero_images)

@views_bp.route('/ai-alumni-match')
def ai_alumni_match():
    return render_template('ai-alumni-match.html')

@views_bp.route('/register')
def register_page():
    return render_template('register.html')

@views_bp.route('/jobs')
def jobs():
    return render_template('jobs.html')

@views_bp.route('/settings')
def settings():
    return render_template('settings.html')

@views_bp.route('/profile-view')
def profile_view():
    return render_template('profile-view.html')

@views_bp.route('/profile-detail')
def profile_detail():
    return render_template('profile-detail.html')

@views_bp.route('/document')
def document():
    return render_template('document.html')
