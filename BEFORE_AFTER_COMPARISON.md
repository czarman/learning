# Before & After Code Comparison

This document shows the exact code changes made to fix each bug.

---

## Bug #1: SQL Injection Vulnerability

### ❌ BEFORE (Vulnerable)

```python
@app.route('/login', methods=['POST'])
def login():
    """User login endpoint"""
    username = request.json.get('username')
    password = request.json.get('password')
    
    # BUG: SQL Injection vulnerability
    conn = get_db_connection()
    query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
    user = conn.execute(query).fetchone()
    conn.close()
    
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        return jsonify({"message": "Login successful", "user": user['username']})
    return jsonify({"error": "Invalid credentials"}), 401
```

**Problem:** Using f-string formatting directly embeds user input into SQL query.

**Attack Example:**
```
Username: admin' OR '1'='1' --
Password: anything
```

### ✅ AFTER (Fixed)

```python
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
```

**Fix:** Parameterized queries separate SQL code from data, preventing injection attacks.

---

## Bug #2: N+1 Query Problem & Missing Pagination

### ❌ BEFORE (Slow & Inefficient)

```python
@app.route('/users', methods=['GET'])
def get_users():
    """Get all users - with performance issue"""
    conn = get_db_connection()
    
    # BUG 2: Performance issue - loading all data without pagination
    users = []
    all_users = conn.execute('SELECT * FROM users').fetchall()
    
    # Additional unnecessary loop that creates performance issue
    for user in all_users:
        # Making individual database calls in a loop (N+1 problem)
        user_dict = dict(user)
        role_query = f"SELECT role FROM users WHERE id = {user['id']}"
        role_result = conn.execute(role_query).fetchone()
        user_dict['role'] = role_result['role'] if role_result else 'unknown'
        users.append(user_dict)
    
    conn.close()
    return jsonify(users)
```

**Problems:**
1. Loads ALL users (no pagination)
2. Makes N+1 queries (1 + one per user)
3. Role was already in the first query!

**Performance:** 1,001 queries for 1,000 users

### ✅ AFTER (Optimized)

```python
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
```

**Improvements:**
1. Pagination limits memory usage
2. Single query fetches all needed data
3. Consistent performance regardless of total users

**Performance:** 2 queries regardless of user count

---

## Bug #3: Discount Calculation Logic Error

### ❌ BEFORE (Wrong Math)

```python
@app.route('/calculate_discount', methods=['POST'])
def calculate_discount():
    """Calculate discount for a purchase"""
    price = float(request.json.get('price', 0))
    discount_percent = float(request.json.get('discount', 0))
    
    # BUG 3: Logic error in discount calculation
    # The discount is subtracted instead of the discounted amount
    final_price = price - discount_percent
    
    return jsonify({
        "original_price": price,
        "discount": discount_percent,
        "final_price": final_price
    })
```

**Problems:**
1. Subtracts percentage value directly from price
2. No input validation
3. Works "correctly" by accident in some cases

**Examples:**
- $100 - 20% = $80 (accidentally correct)
- $50 - 75% = -$25 (WRONG!)

### ✅ AFTER (Correct Math)

```python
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
```

**Improvements:**
1. Correct percentage calculation
2. Input validation prevents invalid data
3. Clear response shows all values

**Examples:**
- $100 with 20% discount: $100 - ($100 × 0.20) = $80 ✓
- $50 with 75% discount: $50 - ($50 × 0.75) = $12.50 ✓

---

## Summary of Changes

| Bug | Type | Lines Changed | Severity | Status |
|-----|------|---------------|----------|--------|
| SQL Injection | Security | 35-44 | CRITICAL | ✅ Fixed |
| N+1 Query | Performance | 53-80 | HIGH | ✅ Fixed |
| Discount Logic | Logic Error | 82-104 | MEDIUM | ✅ Fixed |

## Testing Status

All bugs have been fixed and verified with automated tests:

```
✓ SQL injection attempts are blocked
✓ Legitimate logins work correctly
✓ Pagination returns correct results
✓ No N+1 query problem
✓ Discount calculations are accurate
✓ Input validation prevents invalid data
```

**Test Command:** `python3 test_fixes.py`

**Result:** All 3 test cases passed ✓
