# Bug Analysis and Fixes

## Bug 1: SQL Injection Vulnerability (Security Issue)
**Location:** `app.py`, lines 40-42 in the `/login` endpoint
**Severity:** CRITICAL

### Description
The login endpoint constructs SQL queries using string formatting with user-supplied input, making it vulnerable to SQL injection attacks.

```python
query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
```

### Exploitation Example
An attacker could login without valid credentials by entering:
- Username: `admin' OR '1'='1`
- Password: `anything`

This would create the query:
```sql
SELECT * FROM users WHERE username = 'admin' OR '1'='1' AND password = 'anything'
```

Since `'1'='1'` is always true, the attacker bypasses authentication.

### Impact
- Unauthorized access to user accounts
- Potential data theft
- Complete database compromise

---

## Bug 2: Performance Issue - N+1 Query Problem
**Location:** `app.py`, lines 58-68 in the `/users` endpoint
**Severity:** HIGH

### Description
The endpoint fetches all users and then makes an additional database query for each user to fetch their role, even though the role is already available in the original query result.

```python
for user in all_users:
    user_dict = dict(user)
    role_query = f"SELECT role FROM users WHERE id = {user['id']}"
    role_result = conn.execute(role_query).fetchone()
    user_dict['role'] = role_result['role'] if role_result else 'unknown'
```

### Impact
- If there are 1000 users, this makes 1001 database queries (1 + 1000)
- Severe performance degradation as user count grows
- Increased database load and response time
- Poor scalability

---

## Bug 3: Logic Error in Discount Calculation
**Location:** `app.py`, lines 79-81 in the `/calculate_discount` endpoint
**Severity:** MEDIUM

### Description
The discount calculation incorrectly subtracts the discount percentage directly from the price instead of calculating the percentage of the price.

```python
final_price = price - discount_percent
```

### Example
- Original price: $100
- Discount: 20 (meaning 20%)
- Current result: $100 - 20 = $80 (accidentally correct, but logic is wrong)
- What if discount is 5%: $100 - 5 = $95 (should be $95, accidentally works)
- What if discount is 0.2 (as decimal): $100 - 0.2 = $99.80 (should be $80)

The bug manifests when:
- Discount percentage is less than 1
- Discount exceeds 100 (would result in negative price)
- No input validation exists

### Impact
- Incorrect pricing calculations
- Potential financial losses
- Customer dissatisfaction
