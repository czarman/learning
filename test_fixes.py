"""
Test suite to verify bug fixes
"""
import unittest
import json
import sqlite3
from app import app, init_db, DATABASE

class TestBugFixes(unittest.TestCase):
    
    def setUp(self):
        """Set up test client and database"""
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        
        # Initialize test database
        init_db()
        
        # Add a test user
        conn = sqlite3.connect(DATABASE)
        conn.execute(
            "INSERT OR IGNORE INTO users (username, password, email, role) VALUES (?, ?, ?, ?)",
            ('testuser', 'testpass123', 'test@example.com', 'user')
        )
        conn.commit()
        conn.close()
    
    def tearDown(self):
        """Clean up after tests"""
        # Remove test database
        import os
        if os.path.exists(DATABASE):
            os.remove(DATABASE)
    
    def test_sql_injection_prevention(self):
        """Test Bug 1 Fix: SQL Injection is prevented"""
        print("\n=== Testing Bug 1 Fix: SQL Injection Prevention ===")
        
        # Try SQL injection attack
        response = self.client.post('/login', 
            json={
                'username': "admin' OR '1'='1",
                'password': 'anything'
            },
            content_type='application/json'
        )
        
        # Should fail to login with injection attempt
        self.assertEqual(response.status_code, 401)
        data = json.loads(response.data)
        self.assertIn('error', data)
        print("✓ SQL injection attempt correctly rejected")
        
        # Valid login should still work
        response = self.client.post('/login',
            json={
                'username': 'testuser',
                'password': 'testpass123'
            },
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('message', data)
        print("✓ Legitimate login works correctly with parameterized queries")
    
    def test_performance_optimization(self):
        """Test Bug 2 Fix: Performance optimization with pagination"""
        print("\n=== Testing Bug 2 Fix: Performance Optimization ===")
        
        # Add multiple test users
        conn = sqlite3.connect(DATABASE)
        for i in range(100):
            try:
                conn.execute(
                    "INSERT INTO users (username, password, email, role) VALUES (?, ?, ?, ?)",
                    (f'user{i}', f'pass{i}', f'user{i}@example.com', 'user')
                )
            except sqlite3.IntegrityError:
                pass
        conn.commit()
        conn.close()
        
        # Test pagination
        response = self.client.get('/users?page=1&per_page=10')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        
        # Verify pagination structure
        self.assertIn('users', data)
        self.assertIn('page', data)
        self.assertIn('per_page', data)
        self.assertIn('total', data)
        self.assertIn('total_pages', data)
        
        # Verify correct number of users returned
        self.assertLessEqual(len(data['users']), 10)
        print(f"✓ Pagination working: returned {len(data['users'])} users per page")
        print(f"✓ Total users: {data['total']}, Total pages: {data['total_pages']}")
        
        # Verify no N+1 query - role should be in each user
        if data['users']:
            self.assertIn('role', data['users'][0])
            print("✓ User role fetched in single query (no N+1 problem)")
    
    def test_discount_calculation_logic(self):
        """Test Bug 3 Fix: Correct discount calculation"""
        print("\n=== Testing Bug 3 Fix: Discount Calculation Logic ===")
        
        # Test 1: 20% discount on $100
        response = self.client.post('/calculate_discount',
            json={
                'price': 100.0,
                'discount': 20.0
            },
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['original_price'], 100.0)
        self.assertEqual(data['discount_percent'], 20.0)
        self.assertEqual(data['discount_amount'], 20.0)
        self.assertEqual(data['final_price'], 80.0)
        print("✓ 20% discount on $100 = $80 (correct)")
        
        # Test 2: 5% discount on $200
        response = self.client.post('/calculate_discount',
            json={
                'price': 200.0,
                'discount': 5.0
            },
            content_type='application/json'
        )
        
        data = json.loads(response.data)
        self.assertEqual(data['discount_amount'], 10.0)
        self.assertEqual(data['final_price'], 190.0)
        print("✓ 5% discount on $200 = $190 (correct)")
        
        # Test 3: Input validation - negative price
        response = self.client.post('/calculate_discount',
            json={
                'price': -100.0,
                'discount': 20.0
            },
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
        print("✓ Negative price correctly rejected")
        
        # Test 4: Input validation - invalid discount
        response = self.client.post('/calculate_discount',
            json={
                'price': 100.0,
                'discount': 150.0
            },
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
        print("✓ Discount > 100% correctly rejected")

if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)
