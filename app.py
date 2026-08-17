import os
import io
import uuid
import sqlite3
from datetime import datetime
from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, session, send_file, abort
)
from werkzeug.security import generate_password_hash, check_password_hash
import qrcode

from utils.database import get_db, init_db

app = Flask(__name__)
app.secret_key = os.urandom(24)

# Initialize database on launch
with app.app_context():
    init_db()

# Helper decorator for login required
def login_required(f):
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

# Helper decorator for organizer role required
def organizer_required(f):
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        if session.get('user_role') != 'organizer':
            flash('Unauthorized access. Organizer credentials required.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

# --- ROUTES ---

@app.route('/')
def index():
    conn = get_db()
    cursor = conn.cursor()
    
    # Query published events with registration count
    cursor.execute('''
        SELECT e.*, u.name as organizer_name,
               (SELECT COUNT(*) FROM registrations r WHERE r.event_id = e.id AND r.status != 'CANCELLED') as registered_count
        FROM events e
        JOIN users u ON e.organizer_id = u.id
        WHERE e.status = 'Published'
        ORDER BY e.date ASC
    ''')
    events = cursor.fetchall()
    conn.close()
    
    return render_template('index.html', events=events)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        if not email or not password:
            flash('Email and password are required.', 'danger')
            return render_template('login.html')

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_email'] = user['email']
            session['user_role'] = user['role']

            flash(f'Welcome back, {user["name"]}!', 'success')
            
            if user['role'] == 'organizer':
                return redirect(url_for('dashboard'))
            else:
                return redirect(url_for('my_events'))
        else:
            flash('Invalid email address or password.', 'danger')

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        role = request.form.get('role', 'participant')
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()

        if not name or not email or not password:
            flash('All required fields must be filled.', 'danger')
            return render_template('register.html')

        if password != confirm_password:
            flash('Passwords do not match. Please re-enter.', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('register.html')

        conn = get_db()
        cursor = conn.cursor()
        
        # Check if email exists
        cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        if cursor.fetchone():
            conn.close()
            flash('An account with this email address already exists.', 'danger')
            return render_template('register.html')

        hashed_pass = generate_password_hash(password)
        try:
            cursor.execute(
                "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                (name, email, hashed_pass, role)
            )
            conn.commit()
            conn.close()

            flash('Account created successfully! Please sign in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            conn.close()
            flash('Database error creating account. Please try again.', 'danger')

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))

@app.route('/event/<int:event_id>')
def view_event(event_id):
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT e.*, u.name as organizer_name
        FROM events e
        JOIN users u ON e.organizer_id = u.id
        WHERE e.id = ?
    ''', (event_id,))
    event = cursor.fetchone()

    if not event:
        conn.close()
        flash('Event not found.', 'danger')
        return redirect(url_for('index'))

    # Count registrations
    cursor.execute('''
        SELECT COUNT(*) FROM registrations WHERE event_id = ? AND status != 'CANCELLED'
    ''', (event_id,))
    registered_count = cursor.fetchone()[0]

    seats_left = max(0, event['capacity'] - registered_count)
    
    # Check registration status for current user
    is_registered = False
    registration_id = None
    if 'user_id' in session:
        cursor.execute('''
            SELECT id FROM registrations WHERE user_id = ? AND event_id = ? AND status != 'CANCELLED'
        ''', (session['user_id'], event_id))
        reg = cursor.fetchone()
        if reg:
            is_registered = True
            registration_id = reg['id']

    conn.close()

    # Check deadline
    today_str = datetime.now().strftime('%Y-%m-%d')
    is_deadline_passed = event['registration_deadline'] < today_str

    return render_template(
        'event.html',
        event=event,
        registered_count=registered_count,
        seats_left=seats_left,
        is_registered=is_registered,
        registration_id=registration_id,
        is_deadline_passed=is_deadline_passed
    )

@app.route('/register-event/<int:event_id>', methods=['POST'])
@login_required
def register_event(event_id):
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()

    # Fetch event details
    cursor.execute("SELECT * FROM events WHERE id = ?", (event_id,))
    event = cursor.fetchone()

    if not event:
        conn.close()
        flash('Event not found.', 'danger')
        return redirect(url_for('index'))

    if event['status'] != 'Published':
        conn.close()
        flash('Registration is not open for this event.', 'warning')
        return redirect(url_for('view_event', event_id=event_id))

    # Deadline validation
    today_str = datetime.now().strftime('%Y-%m-%d')
    if event['registration_deadline'] < today_str:
        conn.close()
        flash('Registration deadline has passed for this event.', 'danger')
        return redirect(url_for('view_event', event_id=event_id))

    # Duplicate registration check
    cursor.execute("SELECT id FROM registrations WHERE user_id = ? AND event_id = ?", (user_id, event_id))
    existing_reg = cursor.fetchone()
    if existing_reg:
        conn.close()
        flash('You are already registered for this event.', 'info')
        return redirect(url_for('ticket', registration_id=existing_reg['id']))

    # Capacity check
    cursor.execute("SELECT COUNT(*) FROM registrations WHERE event_id = ? AND status != 'CANCELLED'", (event_id,))
    current_count = cursor.fetchone()[0]
    if current_count >= event['capacity']:
        conn.close()
        flash('Sorry, this event has reached maximum capacity.', 'danger')
        return redirect(url_for('view_event', event_id=event_id))

    # Generate QR Token
    qr_token = f"EVT-{event_id}-{user_id}-{uuid.uuid4().hex[:8].upper()}"

    cursor.execute('''
        INSERT INTO registrations (user_id, event_id, status, qr_token)
        VALUES (?, ?, 'CONFIRMED', ?)
    ''', (user_id, event_id, qr_token))

    reg_id = cursor.lastrowid
    conn.commit()
    conn.close()

    flash('Registration successful! Here is your digital ticket pass.', 'success')
    return redirect(url_for('ticket', registration_id=reg_id))

@app.route('/my-events')
@login_required
def my_events():
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT r.id as registration_id, r.qr_token, r.status as registration_status,
               r.registration_date, e.id as event_id, e.title, e.category, e.date, e.time, e.venue,
               a.status as attendance_status
        FROM registrations r
        JOIN events e ON r.event_id = e.id
        LEFT JOIN attendance a ON a.registration_id = r.id
        WHERE r.user_id = ?
        ORDER BY r.registration_date DESC
    ''', (user_id,))
    registrations = cursor.fetchall()
    conn.close()

    return render_template('my_events.html', registrations=registrations)

@app.route('/ticket/<int:registration_id>')
@login_required
def ticket(registration_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT r.id as registration_id, r.qr_token, r.user_id,
               e.title as event_title, e.category, e.date, e.time, e.venue,
               u.name as participant_name, u.email as participant_email
        FROM registrations r
        JOIN events e ON r.event_id = e.id
        JOIN users u ON r.user_id = u.id
        WHERE r.id = ?
    ''', (registration_id,))
    t_data = cursor.fetchone()
    conn.close()

    if not t_data:
        flash('Ticket not found.', 'danger')
        return redirect(url_for('my_events'))

    # Security check: User must be ticket owner or organizer
    if t_data['user_id'] != session['user_id'] and session.get('user_role') != 'organizer':
        flash('Unauthorized ticket access.', 'danger')
        return redirect(url_for('my_events'))

    return render_template('ticket.html', ticket=t_data)

@app.route('/qr/<token>')
def generate_qr(token):
    # Create QR Code dynamic image stream
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(token)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0F172A", back_color="#FFFFFF")

    img_io = io.BytesIO()
    img.save(img_io, 'PNG')
    img_io.seek(0)
    return send_file(img_io, mimetype='image/png')

# --- ORGANIZER ROUTES ---

@app.route('/dashboard')
@organizer_required
def dashboard():
    organizer_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()

    # Total Events
    cursor.execute("SELECT COUNT(*) FROM events WHERE organizer_id = ?", (organizer_id,))
    total_events = cursor.fetchone()[0]

    # Total Registrations across organizer events
    cursor.execute('''
        SELECT COUNT(*) FROM registrations r
        JOIN events e ON r.event_id = e.id
        WHERE e.organizer_id = ? AND r.status != 'CANCELLED'
    ''', (organizer_id,))
    total_registrations = cursor.fetchone()[0]

    # Unique Participants
    cursor.execute('''
        SELECT COUNT(DISTINCT r.user_id) FROM registrations r
        JOIN events e ON r.event_id = e.id
        WHERE e.organizer_id = ?
    ''', (organizer_id,))
    total_participants = cursor.fetchone()[0]

    # Checked-In Attendance
    cursor.execute('''
        SELECT COUNT(*) FROM attendance a
        JOIN registrations r ON a.registration_id = r.id
        JOIN events e ON r.event_id = e.id
        WHERE e.organizer_id = ? AND a.status = 'Checked In'
    ''', (organizer_id,))
    total_attendance = cursor.fetchone()[0]

    # Fetch events list with registration counts
    cursor.execute('''
        SELECT e.*,
               (SELECT COUNT(*) FROM registrations r WHERE r.event_id = e.id AND r.status != 'CANCELLED') as reg_count
        FROM events e
        WHERE e.organizer_id = ?
        ORDER BY e.created_at DESC
    ''', (organizer_id,))
    events = cursor.fetchall()
    conn.close()

    return render_template(
        'dashboard.html',
        total_events=total_events,
        total_registrations=total_registrations,
        total_participants=total_participants,
        total_attendance=total_attendance,
        events=events
    )

@app.route('/create-event', methods=['GET', 'POST'])
@organizer_required
def create_event():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', 'Technology')
        date = request.form.get('date', '').strip()
        time = request.form.get('time', '').strip()
        venue = request.form.get('venue', '').strip()
        capacity = request.form.get('capacity', 50, type=int)
        registration_deadline = request.form.get('registration_deadline', '').strip()
        status = request.form.get('status', 'Published')
        rules = request.form.get('rules', '').strip()
        contact_info = request.form.get('contact_info', '').strip()

        if not title or not description or not date or not time or not venue:
            flash('Please fill in all mandatory fields.', 'danger')
            return render_template('create_event.html')

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO events (title, description, category, date, time, venue, capacity, registration_deadline, organizer_id, status, rules, contact_info)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (title, description, category, date, time, venue, capacity, registration_deadline, session['user_id'], status, rules, contact_info))

        conn.commit()
        conn.close()

        flash(f'Event "{title}" created successfully as {status}!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('create_event.html')

@app.route('/manage-event/<int:event_id>', methods=['GET', 'POST'])
@organizer_required
def manage_event(event_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM events WHERE id = ? AND organizer_id = ?", (event_id, session['user_id']))
    event = cursor.fetchone()

    if not event:
        conn.close()
        flash('Event not found or unauthorized access.', 'danger')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', 'Technology')
        date = request.form.get('date', '').strip()
        time = request.form.get('time', '').strip()
        venue = request.form.get('venue', '').strip()
        capacity = request.form.get('capacity', 50, type=int)
        registration_deadline = request.form.get('registration_deadline', '').strip()
        status = request.form.get('status', 'Published')
        rules = request.form.get('rules', '').strip()
        contact_info = request.form.get('contact_info', '').strip()

        cursor.execute('''
            UPDATE events
            SET title = ?, description = ?, category = ?, date = ?, time = ?, venue = ?,
                capacity = ?, registration_deadline = ?, status = ?, rules = ?, contact_info = ?
            WHERE id = ?
        ''', (title, description, category, date, time, venue, capacity, registration_deadline, status, rules, contact_info, event_id))

        conn.commit()
        conn.close()

        flash('Event details updated successfully.', 'success')
        return redirect(url_for('dashboard'))

    conn.close()
    return render_template('manage_event.html', event=event)

@app.route('/attendance/<int:event_id>')
@organizer_required
def attendance(event_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM events WHERE id = ? AND organizer_id = ?", (event_id, session['user_id']))
    event = cursor.fetchone()

    if not event:
        conn.close()
        flash('Event not found or unauthorized.', 'danger')
        return redirect(url_for('dashboard'))

    cursor.execute('''
        SELECT r.id as registration_id, r.qr_token, r.registration_date,
               u.name as user_name, u.email as user_email,
               a.status as attendance_status, a.check_in_time
        FROM registrations r
        JOIN users u ON r.user_id = u.id
        LEFT JOIN attendance a ON a.registration_id = r.id
        WHERE r.event_id = ? AND r.status != 'CANCELLED'
        ORDER BY r.registration_date ASC
    ''', (event_id,))
    roster = cursor.fetchall()
    conn.close()

    total_registered = len(roster)
    checked_in_count = sum(1 for item in roster if item['attendance_status'] == 'Checked In')
    remaining_count = total_registered - checked_in_count

    return render_template(
        'attendance.html',
        event=event,
        roster=roster,
        total_registered=total_registered,
        checked_in_count=checked_in_count,
        remaining_count=remaining_count
    )

@app.route('/checkin/<int:registration_id>', methods=['POST'])
@organizer_required
def checkin_participant(registration_id):
    conn = get_db()
    cursor = conn.cursor()

    # Verify registration exists
    cursor.execute('''
        SELECT r.event_id, u.name FROM registrations r
        JOIN users u ON r.user_id = u.id
        WHERE r.id = ?
    ''', (registration_id,))
    reg = cursor.fetchone()

    if not reg:
        conn.close()
        flash('Registration record not found.', 'danger')
        return redirect(url_for('dashboard'))

    # Check if already checked in
    cursor.execute("SELECT id FROM attendance WHERE registration_id = ?", (registration_id,))
    if cursor.fetchone():
        conn.close()
        flash('Participant is already checked in.', 'warning')
        return redirect(url_for('attendance', event_id=reg['event_id']))

    # Perform check-in
    cursor.execute("INSERT INTO attendance (registration_id, status) VALUES (?, 'Checked In')", (registration_id,))
    conn.commit()
    conn.close()

    flash(f'Successfully checked in {reg["name"]}!', 'success')
    return redirect(url_for('attendance', event_id=reg['event_id']))

@app.route('/checkin-token/<int:event_id>', methods=['POST'])
@organizer_required
def checkin_by_token(event_id):
    token = request.form.get('token', '').strip()
    if not token:
        flash('Please enter a valid QR token.', 'warning')
        return redirect(url_for('attendance', event_id=event_id))

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT r.id as registration_id, u.name FROM registrations r
        JOIN users u ON r.user_id = u.id
        WHERE r.event_id = ? AND r.qr_token = ?
    ''', (event_id, token))
    reg = cursor.fetchone()

    if not reg:
        conn.close()
        flash('Invalid QR token or token does not match this event.', 'danger')
        return redirect(url_for('attendance', event_id=event_id))

    # Check duplicate
    cursor.execute("SELECT id FROM attendance WHERE registration_id = ?", (reg['registration_id'],))
    if cursor.fetchone():
        conn.close()
        flash(f'{reg["name"]} (Token: {token}) is already checked in.', 'warning')
        return redirect(url_for('attendance', event_id=event_id))

    cursor.execute("INSERT INTO attendance (registration_id, status) VALUES (?, 'Checked In')", (reg['registration_id'],))
    conn.commit()
    conn.close()

    flash(f'Token Verified! Checked in {reg["name"]}.', 'success')
    return redirect(url_for('attendance', event_id=event_id))

@app.route('/event-feedback/<int:event_id>', methods=['GET', 'POST'])
@login_required
def event_feedback(event_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM events WHERE id = ?", (event_id,))
    event = cursor.fetchone()

    if not event:
        conn.close()
        flash('Event not found.', 'danger')
        return redirect(url_for('index'))

    if request.method == 'POST':
        if session.get('user_role') != 'participant':
            flash('Only participants can submit event feedback.', 'warning')
            return redirect(url_for('event_feedback', event_id=event_id))

        rating = request.form.get('rating', 5, type=int)
        comment = request.form.get('comment', '').strip()

        cursor.execute('''
            INSERT INTO feedback (user_id, event_id, rating, comment)
            VALUES (?, ?, ?, ?)
        ''', (session['user_id'], event_id, rating, comment))
        conn.commit()

        flash('Thank you! Your feedback has been submitted.', 'success')
        return redirect(url_for('event_feedback', event_id=event_id))

    # Fetch feedback list
    cursor.execute('''
        SELECT f.*, u.name as user_name
        FROM feedback f
        JOIN users u ON f.user_id = u.id
        WHERE f.event_id = ?
        ORDER BY f.created_at DESC
    ''', (event_id,))
    feedback_list = cursor.fetchall()

    # Calculate average rating
    cursor.execute("SELECT AVG(rating), COUNT(*) FROM feedback WHERE event_id = ?", (event_id,))
    avg_data = cursor.fetchone()
    avg_rating = round(avg_data[0], 1) if avg_data[0] else 0.0
    total_responses = avg_data[1]

    conn.close()

    return render_template(
        'feedback.html',
        event=event,
        feedback_list=feedback_list,
        avg_rating=avg_rating,
        total_responses=total_responses
    )

# Error Handlers
@app.errorhandler(404)
def page_not_found(e):
    return render_template('base.html', content='<div style="text-align: center; padding: 4rem;"><h2>404 - Page Not Found</h2><p>The requested page could not be located.</p><a href="/" class="btn btn-primary" style="margin-top: 1rem;">Back Home</a></div>'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('base.html', content='<div style="text-align: center; padding: 4rem;"><h2>500 - Internal Error</h2><p>An unexpected server error occurred. Please try again.</p><a href="/" class="btn btn-primary" style="margin-top: 1rem;">Back Home</a></div>'), 500

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
