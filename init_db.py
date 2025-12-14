import sqlite3
import hashlib
import os

DATABASE = 'inventory.db'

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def init_database():
    """Initialize the database with all tables and sample data"""
    
    # Remove existing database if it exists
    if os.path.exists(DATABASE):
        print(f"Removing existing database: {DATABASE}")
        os.remove(DATABASE)
    
    print(f"Creating new database: {DATABASE}")
    
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    
    print("Creating tables...")
    
    c.executescript('''
        -- Users Table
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
        
        -- Warehouses Table
        CREATE TABLE warehouses (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            code TEXT UNIQUE,
            address TEXT,
            city TEXT,
            manager_id INTEGER,
            FOREIGN KEY(manager_id) REFERENCES users(id)
        );
        
        -- Customers Table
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
        
        -- Suppliers Table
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
        
        -- Products Table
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
        
        -- Sales Orders Table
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
        
        -- Sales Order Items Table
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
        
        -- Purchase Orders Table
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
        
        -- Inventory Movements Table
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
        
        -- Activity Logs Table
        CREATE TABLE activity_logs (
            id INTEGER PRIMARY KEY,
            user_id INTEGER,
            action TEXT,
            details TEXT,
            ip_address TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
    ''')
    
    print("Tables created successfully!")
    print("Inserting sample data...")
    
    # Default admin user (password: admin123)
    admin_password = hash_password('admin123')
    
    c.execute('''INSERT INTO users (username, email, password, first_name, last_name, role) 
                 VALUES (?, ?, ?, ?, ?, ?)''',
              ('admin', 'admin@inventory.com', admin_password, 'System', 'Admin', 'admin'))
    
    # Warehouses
    c.execute('''INSERT INTO warehouses VALUES (1, 'Main Warehouse', 'WH-001', 
                 '123 Main St', 'New York', 1)''')
    c.execute('''INSERT INTO warehouses VALUES (2, 'West Coast DC', 'WH-002', 
                 '456 Harbor Ave', 'Los Angeles', 1)''')
    
    # Customers
    c.execute('''INSERT INTO customers VALUES (1, 'ABC Corp', 'abc@corp.com', '555-0001', 
                 'Chicago', '100 Business Park', 1, CURRENT_TIMESTAMP)''')
    c.execute('''INSERT INTO customers VALUES (2, 'XYZ Retail', 'xyz@retail.com', '555-0002', 
                 'LA', '200 Shopping Center', 1, CURRENT_TIMESTAMP)''')
    c.execute('''INSERT INTO customers VALUES (3, 'StartUp Inc', 'info@startup.com', '555-0003',
                 'San Francisco', '300 Innovation Hub', 1, CURRENT_TIMESTAMP)''')
    
    # Suppliers
    c.execute('''INSERT INTO suppliers VALUES (1, 'Tech Supplies', 'tech@supply.com', 
                 '555-0101', 'Silicon Valley', 1, CURRENT_TIMESTAMP)''')
    c.execute('''INSERT INTO suppliers VALUES (2, 'Global Electronics', 'global@elec.com', 
                 '555-0102', 'New York', 1, CURRENT_TIMESTAMP)''')
    
    # Products
    products = [
        (1, 'Wireless Mouse', 'WM-001', 15.00, 29.99, 150, 50, 1, 1),
        (2, 'Mechanical Keyboard', 'KB-001', 45.00, 89.99, 75, 30, 1, 1),
        (3, 'USB-C Hub', 'HUB-001', 25.00, 49.99, 100, 40, 1, 1),
        (4, 'HD Webcam', 'WC-001', 40.00, 79.99, 60, 35, 1, 1),
        (5, 'HDMI Cable 6ft', 'HDMI-06', 8.00, 15.99, 150, 75, 1, 1),
        (6, 'USB Flash Drive 64GB', 'USB-064', 10.00, 19.99, 200, 80, 1, 1),
        (7, 'External SSD 1TB', 'SSD-1TB', 65.00, 129.99, 40, 20, 1, 1),
        (8, 'Laptop Stand', 'LS-001', 20.00, 39.99, 80, 25, 1, 1),
        (9, 'Monitor Stand', 'MS-002', 35.00, 69.99, 50, 15, 1, 1),
        (10, 'Wireless Charger', 'WCP-15W', 17.50, 34.99, 90, 45, 1, 1)
    ]
    
    for product in products:
        c.execute('''INSERT INTO products VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 
                     CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)''', product)
    
    conn.commit()
    print("Sample data inserted successfully!")
    
    # Verify data
    c.execute('SELECT COUNT(*) FROM users')
    user_count = c.fetchone()[0]
    c.execute('SELECT COUNT(*) FROM products')
    product_count = c.fetchone()[0]
    c.execute('SELECT COUNT(*) FROM customers')
    customer_count = c.fetchone()[0]
    
    print("\n" + "="*50)
    print("Database Initialization Complete!")
    print("="*50)
    print(f"Users: {user_count}")
    print(f"Products: {product_count}")
    print(f"Customers: {customer_count}")
    print(f"Warehouses: 2")
    print(f"Suppliers: 2")
    print("="*50)
    print("\nDefault Admin Credentials:")
    print("Username: admin")
    print("Password: admin123")
    print("\n⚠️  IMPORTANT: Change the default password after first login!")
    print("="*50)
    
    conn.close()

if __name__ == '__main__':
    try:
        init_database()
        print("\n✅ Database initialization successful!")
        print("You can now run: python app.py")
    except Exception as e:
        print(f"\n❌ Error initializing database: {e}")
        import traceback
        traceback.print_exc()