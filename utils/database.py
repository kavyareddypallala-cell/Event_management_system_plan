import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'database', 'event_management.db')

def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # Create USERS table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('participant', 'organizer')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Create EVENTS table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            venue TEXT NOT NULL,
            capacity INTEGER NOT NULL,
            registration_deadline TEXT NOT NULL,
            organizer_id INTEGER NOT NULL,
            status TEXT DEFAULT 'Published',
            rules TEXT,
            contact_info TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (organizer_id) REFERENCES users (id) ON DELETE CASCADE
        )
    ''')

    # Create REGISTRATIONS table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            event_id INTEGER NOT NULL,
            registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'CONFIRMED',
            qr_token TEXT UNIQUE NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (event_id) REFERENCES events (id) ON DELETE CASCADE,
            UNIQUE(user_id, event_id)
        )
    ''')

    # Create ATTENDANCE table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            registration_id INTEGER UNIQUE NOT NULL,
            check_in_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'Checked In',
            FOREIGN KEY (registration_id) REFERENCES registrations (id) ON DELETE CASCADE
        )
    ''')

    # Create FEEDBACK table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            event_id INTEGER NOT NULL,
            rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
            comment TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (event_id) REFERENCES events (id) ON DELETE CASCADE
        )
    ''')

    conn.commit()

    # Seed initial data if users table is empty
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        # Create Demo Organizer
        admin_pass = generate_password_hash("admin123")
        cursor.execute(
            "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
            ("EventFlow Admin", "admin@eventflow.com", admin_pass, "organizer")
        )
        organizer_id = cursor.lastrowid

        # Create Demo Participant
        test_pass = generate_password_hash("Test123!")
        cursor.execute(
            "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
            ("Test User", "test@example.com", test_pass, "participant")
        )

        # Seed Sample Events
        sample_events = [
            (
                "AI Innovation Hackathon",
                "Join tech enthusiasts, engineers, and creators for an epic 24-hour hackathon building cutting-edge AI solutions. Prizes, mentorship, and tech talks included!",
                "Technology",
                "2026-09-15",
                "09:00 AM",
                "Innovation Hub - Tech Park, Hall A",
                100,
                "2026-09-10",
                organizer_id,
                "Published",
                "1. Teams of 1-4 members.\n2. Original code built during hackathon.\n3. Laptops required.",
                "hackathon@eventflow.com"
            ),
            (
                "Future of Robotics Workshop",
                "Hands-on workshop covering ROS2, autonomous navigation, and robotic vision systems for beginners and intermediate developers.",
                "Workshop",
                "2026-09-20",
                "10:00 AM",
                "Engineering Block 4, Robotics Lab",
                40,
                "2026-09-18",
                organizer_id,
                "Published",
                "1. Basic Python knowledge recommended.\n2. Hardware provided on site.",
                "robotics@eventflow.com"
            ),
            (
                "Tech Career Summit 2026",
                "Network with industry leaders, hiring managers, and tech innovators. Keynotes on Cloud, AI, Cybersecurity, and Software Architecture.",
                "Conference",
                "2026-10-05",
                "08:30 AM",
                "Grand Convention Center, Main Auditorium",
                250,
                "2026-09-30",
                organizer_id,
                "Published",
                "1. Business casual attire.\n2. QR badge required at entrance.",
                "careers@eventflow.com"
            ),
            (
                "Design Thinking Bootcamp",
                "Learn user-centric problem solving, rapid prototyping, and product design methodologies from expert UX strategists.",
                "Workshop",
                "2026-10-12",
                "01:00 PM",
                "Creative Studio, Suite 302",
                30,
                "2026-10-10",
                organizer_id,
                "Published",
                "1. Bring notebook and design laptop.",
                "design@eventflow.com"
            ),
            (
                "Cultural Fusion Night",
                "A vibrant evening celebrating music, dance, food, and art from diverse cultures across the globe. Live performances and food stalls!",
                "Cultural",
                "2026-10-25",
                "06:00 PM",
                "Open Air Amphitheater",
                500,
                "2026-10-24",
                organizer_id,
                "Published",
                "1. Family friendly event.\n2. Digital ticket required for entry.",
                "cultural@eventflow.com"
            )
        ]

        cursor.executemany('''
            INSERT INTO events (title, description, category, date, time, venue, capacity, registration_deadline, organizer_id, status, rules, contact_info)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_events)

        conn.commit()

    conn.close()
