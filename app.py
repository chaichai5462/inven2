from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
import sqlite3
from datetime import datetime, timedelta
import os
import hashlib
import secrets
from functools import wraps

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False  # Set to True in production with HTTPS
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)

# Configure CORS properly
CORS(app, supports_credentials=True, origins=['http://localhost:5000', 'http://127.0.0.1:5000'])

DATABASE = 'inventory.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

def init_db():
    conn = get_db()
    c = conn.cursor()
    
    c.executescript('''
        DROP TABLE IF EXISTS activity_logs;
        DROP TABLE IF EXISTS sales_order_items;
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS warehouses;
        DROP TABLE IF EXISTS customers;
        DROP TABLE IF EXISTS suppliers;
        DROP TABLE IF EXISTS sales_orders;
        DROP TABLE IF EXISTS purchase_orders;
        DROP TABLE IF EXISTS inventory_movements;
        DROP TABLE IF EXISTS users;
        
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            first_name TEXT,
            last_name TEXT,
            role TEXT DEFAULT 'user',
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            last_login TEXT,
            failed_attempts INTEGER DEFAULT 0,
            locked_until TEXT
        );
        
        CREATE TABLE warehouses (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            code TEXT UNIQUE,
            address TEXT,
            city TEXT,
            manager_id INTEGER,
            FOREIGN KEY(manager_id) REFERENCES users(id)
        );
        
        CREATE TABLE customers (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            city TEXT,
            address TEXT,
            created_by INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(created_by) REFERENCES users(id)
        );
        
        CREATE TABLE suppliers (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            city TEXT,
            created_by INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(created_by) REFERENCES users(id)
        );
        
        CREATE TABLE products (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            sku TEXT UNIQUE NOT NULL,
            cost_price REAL NOT NULL,
            unit_price REAL NOT NULL,
            stock INTEGER DEFAULT 0,
            reorder_level INTEGER DEFAULT 10,
            warehouse_id INTEGER,
            created_by INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(warehouse_id) REFERENCES warehouses(id),
            FOREIGN KEY(created_by) REFERENCES users(id)
        );
        
        CREATE TABLE sales_orders (
            id INTEGER PRIMARY KEY,
            order_number TEXT UNIQUE,
            customer_id INTEGER,
            total REAL,
            status TEXT DEFAULT 'Pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            created_by INTEGER,
            FOREIGN KEY(customer_id) REFERENCES customers(id),
            FOREIGN KEY(created_by) REFERENCES users(id)
        );
        
        CREATE TABLE sales_order_items (
            id INTEGER PRIMARY KEY,
            order_id INTEGER,
            product_id INTEGER,
            quantity INTEGER,
            unit_price REAL,
            total REAL,
            FOREIGN KEY(order_id) REFERENCES sales_orders(id),
            FOREIGN KEY(product_id) REFERENCES products(id)
        );
        
        CREATE TABLE purchase_orders (
            id INTEGER PRIMARY KEY,
            order_number TEXT UNIQUE,
            supplier_id INTEGER,
            total REAL,
            status TEXT DEFAULT 'Pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            created_by INTEGER,
            FOREIGN KEY(supplier_id) REFERENCES suppliers(id),
            FOREIGN KEY(created_by) REFERENCES users(id)
        );
        
        CREATE TABLE inventory_movements (
            id INTEGER PRIMARY KEY,
            product_id INTEGER,
            quantity INTEGER,
            type TEXT,
            reference_type TEXT,
            reference_id INTEGER,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            created_by INTEGER,
            FOREIGN KEY(product_id) REFERENCES products(id),
            FOREIGN KEY(created_by) REFERENCES users(id)
        );
        
        CREATE TABLE activity_logs (
            id INTEGER PRIMARY KEY,
            user_id INTEGER,
            action TEXT,
            details TEXT,
            ip_address TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        
        -- Default admin user (password: admin123)
        INSERT INTO users (username, email, password, first_name, last_name, role) 
        VALUES ('admin', 'admin@inventory.com', 
                '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9',
                'System', 'Admin', 'admin');
        
        INSERT INTO warehouses VALUES (1, 'Main Warehouse', 'WH-001', '123 Main St', 'New York', 1);
        INSERT INTO warehouses VALUES (2, 'West Coast DC', 'WH-002', '456 Harbor Ave', 'Los Angeles', 1);
        
        INSERT INTO customers VALUES (1, 'ABC Corp', 'abc@corp.com', '555-0001', 'Chicago', '100 Business Park', 1, CURRENT_TIMESTAMP);
        INSERT INTO customers VALUES (2, 'XYZ Retail', 'xyz@retail.com', '555-0002', 'LA', '200 Shopping Center', 1, CURRENT_TIMESTAMP);
        
        INSERT INTO suppliers VALUES (1, 'Tech Supplies', 'tech@supply.com', '555-0101', 'Silicon Valley', 1, CURRENT_TIMESTAMP);
        INSERT INTO suppliers VALUES (2, 'Global Electronics', 'global@elec.com', '555-0102', 'New York', 1, CURRENT_TIMESTAMP);
        
        INSERT INTO products VALUES (1, 'Wireless Mouse', 'WM-001', 15.00, 29.99, 150, 50, 1, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        INSERT INTO products VALUES (2, 'Keyboard', 'KB-001', 45.00, 89.99, 75, 30, 1, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        INSERT INTO products VALUES (3, 'USB Hub', 'HUB-001', 25.00, 49.99, 100, 40, 1, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        INSERT INTO products VALUES (4, 'Webcam', 'WC-001', 40.00, 79.99, 60, 35, 1, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        INSERT INTO products VALUES (5, 'HDMI Cable', 'HDMI-06', 8.00, 15.99, 150, 75, 1, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
    ''')
    
    conn.commit()
    conn.close()

def log_activity(user_id, action, details='', ip=''):
    conn = get_db()
    c = conn.cursor()
    c.execute('''INSERT INTO activity_logs (user_id, action, details, ip_address)
                 VALUES (?, ?, ?, ?)''', (user_id, action, details, ip))
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return app.send_static_file('index.html')

@app.route('/api/init-db', methods=['POST'])
def initialize_database():
    """Manual database initialization endpoint"""
    try:
        init_db()
        return jsonify({'success': True, 'message': 'Database initialized successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Authentication Routes
@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.json
    
    if not all(k in data for k in ['username', 'email', 'password', 'first_name', 'last_name']):
        return jsonify({'success': False, 'error': 'Missing required fields'}), 400
    
    if len(data['password']) < 6:
        return jsonify({'success': False, 'error': 'Password must be at least 6 characters'}), 400
    
    conn = get_db()
    c = conn.cursor()
    
    try:
        hashed_pwd = hash_password(data['password'])
        c.execute('''INSERT INTO users (username, email, password, first_name, last_name, role)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                  (data['username'], data['email'], hashed_pwd, 
                   data['first_name'], data['last_name'], 'user'))
        conn.commit()
        user_id = c.lastrowid
        
        log_activity(user_id, 'USER_REGISTERED', f"New user: {data['username']}", request.remote_addr)
        
        conn.close()
        return jsonify({'success': True, 'message': 'Registration successful! Please login.'}), 201
    except sqlite3.IntegrityError as e:
        conn.close()
        if 'username' in str(e):
            return jsonify({'success': False, 'error': 'Username already exists'}), 400
        elif 'email' in str(e):
            return jsonify({'success': False, 'error': 'Email already exists'}), 400
        return jsonify({'success': False, 'error': 'Registration failed'}), 400

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.json
    
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400
    
    if not all(k in data for k in ['username', 'password']):
        return jsonify({'success': False, 'error': 'Missing credentials'}), 400
    
    conn = get_db()
    c = conn.cursor()
    
    try:
        c.execute('SELECT * FROM users WHERE username = ?', (data['username'],))
        user = c.fetchone()
        
        if not user:
            conn.close()
            return jsonify({'success': False, 'error': 'Invalid username or password'}), 401
        
        # Check if account is locked
        if user['locked_until']:
            locked_until = datetime.fromisoformat(user['locked_until'])
            if datetime.now() < locked_until:
                conn.close()
                return jsonify({'success': False, 'error': 'Account locked. Try again later.'}), 403
            else:
                c.execute('UPDATE users SET locked_until = NULL, failed_attempts = 0 WHERE id = ?', 
                         (user['id'],))
                conn.commit()
        
        hashed_pwd = hash_password(data['password'])
        
        if hashed_pwd != user['password']:
            # Increment failed attempts
            failed_attempts = user['failed_attempts'] + 1
            if failed_attempts >= 5:
                locked_until = (datetime.now() + timedelta(minutes=15)).isoformat()
                c.execute('UPDATE users SET failed_attempts = ?, locked_until = ? WHERE id = ?',
                         (failed_attempts, locked_until, user['id']))
                conn.commit()
                conn.close()
                return jsonify({'success': False, 'error': 'Account locked due to multiple failed attempts'}), 403
            else:
                c.execute('UPDATE users SET failed_attempts = ? WHERE id = ?', 
                         (failed_attempts, user['id']))
                conn.commit()
                conn.close()
                return jsonify({'success': False, 'error': 'Invalid username or password'}), 401
        
        if not user['is_active']:
            conn.close()
            return jsonify({'success': False, 'error': 'Account is deactivated'}), 403
        
        # Successful login
        c.execute('''UPDATE users SET last_login = CURRENT_TIMESTAMP, 
                     failed_attempts = 0, locked_until = NULL WHERE id = ?''', (user['id'],))
        conn.commit()
        
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['role'] = user['role']
        session['full_name'] = f"{user['first_name']} {user['last_name']}"
        session.permanent = True
        
        log_activity(user['id'], 'USER_LOGIN', f"Login successful", request.remote_addr)
        
        user_data = {
            'id': user['id'],
            'username': user['username'],
            'email': user['email'],
            'first_name': user['first_name'],
            'last_name': user['last_name'],
            'role': user['role']
        }
        
        conn.close()
        
        print(f"User {user['username']} logged in successfully")  # Debug log
        
        return jsonify({
            'success': True,
            'user': user_data
        }), 200
        
    except Exception as e:
        conn.close()
        print(f"Login error: {e}")  # Debug log
        return jsonify({'success': False, 'error': 'Login failed. Please try again.'}), 500

@app.route('/api/auth/logout', methods=['POST'])
@login_required
def logout():
    user_id = session.get('user_id')
    log_activity(user_id, 'USER_LOGOUT', 'User logged out', request.remote_addr)
    session.clear()
    return jsonify({'success': True})

@app.route('/api/auth/check', methods=['GET'])
def check_auth():
    if 'user_id' in session:
        return jsonify({
            'authenticated': True,
            'user': {
                'id': session['user_id'],
                'username': session['username'],
                'role': session['role'],
                'full_name': session['full_name']
            }
        })
    return jsonify({'authenticated': False})

@app.route('/api/auth/change-password', methods=['POST'])
@login_required
def change_password():
    data = request.json
    user_id = session['user_id']
    
    if not all(k in data for k in ['current_password', 'new_password']):
        return jsonify({'success': False, 'error': 'Missing required fields'}), 400
    
    if len(data['new_password']) < 6:
        return jsonify({'success': False, 'error': 'New password must be at least 6 characters'}), 400
    
    conn = get_db()
    c = conn.cursor()
    
    c.execute('SELECT password FROM users WHERE id = ?', (user_id,))
    user = c.fetchone()
    
    if hash_password(data['current_password']) != user['password']:
        conn.close()
        return jsonify({'success': False, 'error': 'Current password is incorrect'}), 401
    
    new_hashed = hash_password(data['new_password'])
    c.execute('UPDATE users SET password = ? WHERE id = ?', (new_hashed, user_id))
    conn.commit()
    
    log_activity(user_id, 'PASSWORD_CHANGED', 'User changed password', request.remote_addr)
    
    conn.close()
    return jsonify({'success': True, 'message': 'Password changed successfully'})

# Dashboard
@app.route('/api/dashboard')
@login_required
def dashboard():
    conn = get_db()
    c = conn.cursor()
    
    c.execute('SELECT COUNT(*) as count FROM products')
    total_products = c.fetchone()['count']
    
    c.execute('SELECT SUM(stock * cost_price) as value FROM products')
    inventory_value = c.fetchone()['value'] or 0
    
    c.execute('SELECT COUNT(*) as count FROM products WHERE stock <= reorder_level')
    low_stock = c.fetchone()['count']
    
    c.execute('SELECT COUNT(*) as count FROM sales_orders WHERE status = "Pending"')
    pending_orders = c.fetchone()['count']
    
    # Recent activity
    c.execute('''SELECT al.*, u.username, u.first_name, u.last_name 
                 FROM activity_logs al
                 JOIN users u ON al.user_id = u.id
                 ORDER BY al.created_at DESC LIMIT 10''')
    recent_activity = [dict(row) for row in c.fetchall()]
    
    conn.close()
    return jsonify({
        'total_products': total_products,
        'inventory_value': round(inventory_value, 2),
        'low_stock_count': low_stock,
        'pending_orders': pending_orders,
        'recent_activity': recent_activity
    })

# Products
@app.route('/api/products')
@login_required
def get_products():
    conn = get_db()
    c = conn.cursor()
    c.execute('''SELECT p.*, w.name as warehouse_name, 
                 u.username as created_by_username
                 FROM products p
                 LEFT JOIN warehouses w ON p.warehouse_id = w.id
                 LEFT JOIN users u ON p.created_by = u.id''')
    products = [dict(row) for row in c.fetchall()]
    conn.close()
    return jsonify(products)

@app.route('/api/products', methods=['POST'])
@login_required
def create_product():
    data = request.json
    user_id = session['user_id']
    
    conn = get_db()
    c = conn.cursor()
    try:
        c.execute('''INSERT INTO products (name, sku, cost_price, unit_price, stock, reorder_level, warehouse_id, created_by)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                  (data['name'], data['sku'], data['cost_price'], data['unit_price'],
                   data.get('stock', 0), data.get('reorder_level', 10), 
                   data.get('warehouse_id', 1), user_id))
        conn.commit()
        product_id = c.lastrowid
        
        log_activity(user_id, 'PRODUCT_CREATED', f"Created product: {data['name']} (SKU: {data['sku']})", 
                    request.remote_addr)
        
        # Log inventory movement if initial stock > 0
        if data.get('stock', 0) > 0:
            c.execute('''INSERT INTO inventory_movements 
                        (product_id, quantity, type, notes, created_by)
                        VALUES (?, ?, 'Initial Stock', 'Initial stock entry', ?)''',
                     (product_id, data['stock'], user_id))
            conn.commit()
        
        conn.close()
        return jsonify({'success': True, 'id': product_id})
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/products/<int:id>', methods=['PUT'])
@login_required
def update_product(id):
    data = request.json
    user_id = session['user_id']
    
    conn = get_db()
    c = conn.cursor()
    
    # Get old stock value
    c.execute('SELECT stock, name FROM products WHERE id = ?', (id,))
    old_product = c.fetchone()
    old_stock = old_product['stock']
    product_name = old_product['name']
    
    c.execute('''UPDATE products SET name=?, cost_price=?, unit_price=?, 
                 stock=?, reorder_level=?, updated_at=CURRENT_TIMESTAMP WHERE id=?''',
              (data['name'], data['cost_price'], data['unit_price'],
               data['stock'], data['reorder_level'], id))
    conn.commit()
    
    # Log stock change
    stock_diff = data['stock'] - old_stock
    if stock_diff != 0:
        movement_type = 'Adjustment' if stock_diff > 0 else 'Adjustment'
        c.execute('''INSERT INTO inventory_movements 
                    (product_id, quantity, type, notes, created_by)
                    VALUES (?, ?, ?, 'Manual stock update', ?)''',
                 (id, stock_diff, movement_type, user_id))
        conn.commit()
    
    log_activity(user_id, 'PRODUCT_UPDATED', f"Updated product: {product_name}", request.remote_addr)
    
    conn.close()
    return jsonify({'success': True})

@app.route('/api/products/<int:id>', methods=['DELETE'])
@login_required
def delete_product(id):
    user_id = session['user_id']
    conn = get_db()
    c = conn.cursor()
    
    c.execute('SELECT name FROM products WHERE id = ?', (id,))
    product = c.fetchone()
    
    c.execute('DELETE FROM products WHERE id=?', (id,))
    conn.commit()
    
    log_activity(user_id, 'PRODUCT_DELETED', f"Deleted product: {product['name']}", request.remote_addr)
    
    conn.close()
    return jsonify({'success': True})

@app.route('/api/low-stock')
@login_required
def low_stock():
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM products WHERE stock <= reorder_level ORDER BY stock ASC')
    items = [dict(row) for row in c.fetchall()]
    conn.close()
    return jsonify(items)

# Sales Orders
@app.route('/api/sales-orders')
@login_required
def get_sales_orders():
    conn = get_db()
    c = conn.cursor()
    c.execute('''SELECT so.*, c.name as customer_name, u.username as created_by_username
                 FROM sales_orders so 
                 JOIN customers c ON so.customer_id = c.id
                 LEFT JOIN users u ON so.created_by = u.id
                 ORDER BY so.created_at DESC''')
    orders = [dict(row) for row in c.fetchall()]
    conn.close()
    return jsonify(orders)

@app.route('/api/sales-orders', methods=['POST'])
@login_required
def create_sales_order():
    data = request.json
    user_id = session['user_id']
    
    conn = get_db()
    c = conn.cursor()
    
    c.execute('SELECT MAX(CAST(SUBSTR(order_number, 4) AS INTEGER)) as max_num FROM sales_orders')
    max_num = c.fetchone()['max_num'] or 0
    order_num = f'SO-{str(max_num + 1).zfill(6)}'
    
    c.execute('''INSERT INTO sales_orders (order_number, customer_id, total, status, created_by)
                 VALUES (?, ?, ?, ?, ?)''',
              (order_num, data['customer_id'], data['total'], data.get('status', 'Pending'), user_id))
    
    conn.commit()
    order_id = c.lastrowid
    
    log_activity(user_id, 'SALES_ORDER_CREATED', f"Created sales order: {order_num}", request.remote_addr)
    
    conn.close()
    return jsonify({'success': True, 'id': order_id, 'order_number': order_num})

# Customers
@app.route('/api/customers')
@login_required
def get_customers():
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM customers')
    customers = [dict(row) for row in c.fetchall()]
    conn.close()
    return jsonify(customers)

@app.route('/api/customers', methods=['POST'])
@login_required
def create_customer():
    data = request.json
    user_id = session['user_id']
    
    conn = get_db()
    c = conn.cursor()
    try:
        c.execute('''INSERT INTO customers (name, email, phone, city, address, created_by)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                  (data['name'], data.get('email'), data.get('phone'),
                   data.get('city'), data.get('address'), user_id))
        conn.commit()
        customer_id = c.lastrowid
        
        log_activity(user_id, 'CUSTOMER_CREATED', f"Created customer: {data['name']}", request.remote_addr)
        
        conn.close()
        return jsonify({'success': True, 'id': customer_id})
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'error': str(e)}), 400

# Suppliers
@app.route('/api/suppliers')
@login_required
def get_suppliers():
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM suppliers')
    suppliers = [dict(row) for row in c.fetchall()]
    conn.close()
    return jsonify(suppliers)

@app.route('/api/warehouses')
@login_required
def get_warehouses():
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM warehouses')
    warehouses = [dict(row) for row in c.fetchall()]
    conn.close()
    return jsonify(warehouses)

# Activity Logs
@app.route('/api/activity-logs')
@login_required
def get_activity_logs():
    conn = get_db()
    c = conn.cursor()
    c.execute('''SELECT al.*, u.username, u.first_name, u.last_name 
                 FROM activity_logs al
                 JOIN users u ON al.user_id = u.id
                 ORDER BY al.created_at DESC LIMIT 100''')
    logs = [dict(row) for row in c.fetchall()]
    conn.close()
    return jsonify(logs)

if __name__ == '__main__':
    # Always check if tables exist, if not initialize
    try:
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        if c.fetchone() is None:
            conn.close()
            print("Initializing database...")
            init_db()
            print("Database initialized successfully!")
        else:
            conn.close()
            print("Database already exists.")
    except Exception as e:
        print(f"Error checking database: {e}")
        print("Initializing database...")
        init_db()
        print("Database initialized successfully!")
    
    print("\n" + "="*50)
    print("🚀 Inventory Management System Started!")
    print("="*50)
    print("📍 URL: http://localhost:5000")
    print("👤 Default Login: admin / admin123")
    print("="*50 + "\n")
    
    app.run(debug=True, port=5000, host='0.0.0.0')