-- Sample data for SQL queries demonstration

-- Create products table
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    price DECIMAL(10, 2),
    stock INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert sample data
INSERT INTO products (name, category, price, stock) VALUES
('Laptop Pro 15"', 'Electronics', 1299.99, 50),
('Wireless Mouse', 'Accessories', 29.99, 200),
('USB-C Cable 2m', 'Accessories', 12.99, 500),
('4K Monitor 27"', 'Electronics', 349.99, 75),
('Mechanical Keyboard', 'Accessories', 89.99, 120),
('Webcam HD', 'Electronics', 79.99, 95),
('Desk Lamp LED', 'Office', 45.99, 150),
('Ergonomic Chair', 'Office', 299.99, 30),
('Portable SSD 1TB', 'Storage', 119.99, 80),
('Wireless Headphones', 'Audio', 149.99, 65)
ON CONFLICT DO NOTHING;

-- Create sales table
CREATE TABLE IF NOT EXISTS sales (
    id SERIAL PRIMARY KEY,
    product_id INTEGER REFERENCES products(id),
    quantity INTEGER,
    sale_date DATE,
    total_amount DECIMAL(10, 2)
);

-- Insert sample sales
INSERT INTO sales (product_id, quantity, sale_date, total_amount) VALUES
(1, 2, '2024-01-15', 2599.98),
(2, 5, '2024-01-16', 149.95),
(3, 10, '2024-01-16', 129.90),
(4, 1, '2024-01-17', 349.99),
(5, 3, '2024-01-18', 269.97)
ON CONFLICT DO NOTHING;