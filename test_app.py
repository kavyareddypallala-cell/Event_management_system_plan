import unittest
import os
import uuid
from app import app
from utils.database import get_db, init_db, DB_PATH

class EventFlowTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test_secret_key'
        self.client = app.test_client()
        
        # Fresh database for test run
        if os.path.exists(DB_PATH):
            try:
                os.remove(DB_PATH)
            except Exception:
                pass
        with app.app_context():
            init_db()

    def test_full_workflow(self):
        print("\n--- STARTING EVENTFLOW VERIFICATION TESTS ---")

        # TEST 1: Open homepage
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Plan. Discover.', res.data)
        print("[SUCCESS] TEST 1 PASSED: Landing page loads successfully.")

        # TEST 2: Register participant
        test_email = f"user_{uuid.uuid4().hex[:6]}@example.com"
        res = self.client.post('/register', data={
            'name': 'New Test User',
            'email': test_email,
            'role': 'participant',
            'password': 'TestPassword123!',
            'confirm_password': 'TestPassword123!'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Account created successfully', res.data)
        print("[SUCCESS] TEST 2 PASSED: Participant registration successful.")

        # TEST 3: Login as participant
        res = self.client.post('/login', data={
            'email': test_email,
            'password': 'TestPassword123!'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'My Registered Events', res.data)
        print("[SUCCESS] TEST 3 PASSED: Participant login successful.")

        # TEST 4: Browse event
        res = self.client.get('/event/1')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'AI Innovation Hackathon', res.data)
        print("[SUCCESS] TEST 4 PASSED: Event detail page loads.")

        # TEST 5: Register for event
        res = self.client.post('/register-event/1', follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Registration successful', res.data)
        self.assertIn(b'EventFlow Pass', res.data)
        print("[SUCCESS] TEST 5 PASSED: Event registration succeeded.")

        # TEST 6: Open My Events
        res = self.client.get('/my-events')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'AI Innovation Hackathon', res.data)
        print("[SUCCESS] TEST 6 PASSED: Registered event appears in My Events.")

        # TEST 7: Open ticket & test QR code route
        res = self.client.get('/ticket/1')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'CONFIRMED PASS', res.data)
        
        # Verify QR route returns image/png
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT qr_token FROM registrations WHERE id = 1")
        qr_token = cursor.fetchone()[0]
        conn.close()

        res_qr = self.client.get(f'/qr/{qr_token}')
        self.assertEqual(res_qr.status_code, 200)
        self.assertEqual(res_qr.mimetype, 'image/png')
        print("[SUCCESS] TEST 7 PASSED: Digital Ticket & QR Code generation verified.")

        # TEST 8: Logout
        res = self.client.get('/logout', follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'logged out', res.data)
        print("[SUCCESS] TEST 8 PASSED: Logout successful.")

        # TEST 9: Login organizer
        res = self.client.post('/login', data={
            'email': 'admin@eventflow.com',
            'password': 'admin123'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Event Overview & Analytics', res.data)
        print("[SUCCESS] TEST 9 PASSED: Organizer login & dashboard load successful.")

        # TEST 10: Create an event
        res = self.client.post('/create-event', data={
            'title': 'Automated Test Hackathon 2026',
            'description': 'Testing creation of new event',
            'category': 'Technology',
            'date': '2026-11-01',
            'time': '10:00',
            'venue': 'Test Tech Park',
            'capacity': 100,
            'registration_deadline': '2026-10-28',
            'status': 'Published',
            'rules': 'Standard test rules',
            'contact_info': 'test@eventflow.com'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Automated Test Hackathon 2026', res.data)
        print("[SUCCESS] TEST 10 PASSED: Organizer event creation successful.")

        # TEST 11: Open attendance page
        res = self.client.get('/attendance/1')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Attendance Roster', res.data)
        print("[SUCCESS] TEST 11 PASSED: Attendance roster loaded.")

        # TEST 12: Check in participant
        res = self.client.post('/checkin/1', follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Checked In', res.data)
        print("[SUCCESS] TEST 12 PASSED: Participant check-in successful.")

        print("\nALL 12 TESTS PASSED SUCCESSFULLY!\n")

if __name__ == '__main__':
    unittest.main()
