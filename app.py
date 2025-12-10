"""
Simple Flask web application for user management
"""
import sqlite3
from flask import Flask, request, jsonify, session
import hashlib
import os

app = Flask(__name__)
app.secret_key = "super_secret_key_123"  # Hard-coded secret key

DATABASE = 'users.db'

def get_db_connection():
    """Create database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize the database"""
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            email TEXT NOT NULL,
            role TEXT DEFAULT 'user'
        )
    ''')
    conn.commit()
    conn.close()

@app.route('/login', methods=['POST'])
def login():
    """User login endpoint"""
    username = request.json.get('username')
    password = request.json.get('password')
    
    # FIXED: Using parameterized query to prevent SQL injection
    conn = get_db_connection()
    query = "SELECT * FROM users WHERE username = ? AND password = ?"
    user = conn.execute(query, (username, password)).fetchone()
    conn.close()
    
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        return jsonify({"message": "Login successful", "user": user['username']})
    return jsonify({"error": "Invalid credentials"}), 401

@app.route('/users', methods=['GET'])
def get_users():
    """Get all users - optimized with pagination"""
    conn = get_db_connection()
    
    # FIXED: Added pagination to limit data loading
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    offset = (page - 1) * per_page
    
    # Single query with LIMIT and OFFSET for pagination
    query = 'SELECT id, username, email, role FROM users LIMIT ? OFFSET ?'
    all_users = conn.execute(query, (per_page, offset)).fetchall()
    
    # FIXED: Removed N+1 query problem - role is already in the result
    users = [dict(user) for user in all_users]
    
    # Get total count for pagination metadata
    total_count = conn.execute('SELECT COUNT(*) as count FROM users').fetchone()['count']
    
    conn.close()
    return jsonify({
        "users": users,
        "page": page,
        "per_page": per_page,
        "total": total_count,
        "total_pages": (total_count + per_page - 1) // per_page
    })

@app.route('/calculate_discount', methods=['POST'])
def calculate_discount():
    """Calculate discount for a purchase"""
    price = float(request.json.get('price', 0))
    discount_percent = float(request.json.get('discount', 0))
    
    # FIXED: Proper discount calculation and input validation
    # Validate inputs
    if price < 0:
        return jsonify({"error": "Price cannot be negative"}), 400
    if discount_percent < 0 or discount_percent > 100:
        return jsonify({"error": "Discount must be between 0 and 100"}), 400
    
    # Calculate the discount amount as a percentage of the price
    discount_amount = price * (discount_percent / 100)
    final_price = price - discount_amount
    
    return jsonify({
        "original_price": price,
        "discount_percent": discount_percent,
        "discount_amount": discount_amount,
        "final_price": final_price
    })

@app.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    username = request.json.get('username')
    password = request.json.get('password')
    email = request.json.get('email')
    
    # Hash password (at least this is done correctly)
    hashed_password = hashlib.sha256(password.encode()).hexdigest()
    
    conn = get_db_connection()
    try:
        conn.execute(
            'INSERT INTO users (username, password, email) VALUES (?, ?, ?)',
            (username, hashed_password, email)
        )
        conn.commit()
        conn.close()
        return jsonify({"message": "User registered successfully"}), 201
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "Username already exists"}), 400

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
