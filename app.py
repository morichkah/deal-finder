from flask import Flask, render_template, request, redirect
import sqlite3
import random
from parser import check_price

app = Flask(__name__)

def get_db():
    conn = sqlite3.connect('database.db')
    return conn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT t.id, p.url, p.name, t.target_price, t.current_price,
                      CASE WHEN t.current_price > 0 AND t.current_price <= t.target_price 
                           THEN ROUND((t.target_price - t.current_price) / t.target_price * 100, 1)
                           ELSE 0 END as discount_percent
                      FROM trackings t JOIN products p ON t.product_id = p.id''')
    items = cursor.fetchall()
    conn.close()
    return render_template('dashboard.html', items=items, active_page='dashboard')

# НОВАЯ ВКЛАДКА: Снижения цен
@app.route('/discounts')
def discounts():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT t.id, p.url, p.name, t.target_price, t.current_price,
                      ROUND((t.target_price - t.current_price) / t.target_price * 100, 1) as discount_percent
                      FROM trackings t JOIN products p ON t.product_id = p.id
                      WHERE t.current_price <= t.target_price AND t.current_price > 0''')
    items = cursor.fetchall()
    conn.close()
    return render_template('dashboard.html', items=items, active_page='discounts')

# НОВАЯ ВКЛАДКА: История (заглушка)
@app.route('/history')
def history():
    return render_template('dashboard.html', items=[], active_page='history')

# НОВАЯ ВКЛАДКА: Уведомления (заглушка)
@app.route('/notifications')
def notifications():
    return render_template('dashboard.html', items=[], active_page='notifications')

@app.route('/add', methods=['POST'])
def add_item():
    url = request.form['url']
    target_price = float(request.form['target_price'])
    current_price, shop_name, product_name = check_price(url)
    name = f"{shop_name}: {product_name}"
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO products (url, name) VALUES (?, ?)', (url, name))
    product_id = cursor.lastrowid
    cursor.execute('''INSERT INTO trackings (user_id, product_id, target_price, current_price) 
                      VALUES (1, ?, ?, ?)''', (product_id, target_price, current_price))
    conn.commit()
    conn.close()
    return redirect('/dashboard')

@app.route('/update_prices')
def update_prices():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, current_price FROM trackings')
    items = cursor.fetchall()
    for item in items:
        tracking_id = item[0]
        current_price = float(item[1])
        if current_price == 0: current_price = 5000
        discount = random.uniform(0.05, 0.15)
        new_price = round(current_price * (1 - discount), 2)
        cursor.execute('UPDATE trackings SET current_price = ? WHERE id = ?', (new_price, tracking_id))
    conn.commit()
    conn.close()
    return redirect('/dashboard')

@app.route('/delete/<int:tracking_id>')
def delete_item(tracking_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM trackings WHERE id = ?', (tracking_id,))
    conn.commit()
    conn.close()
    return redirect('/dashboard')

if __name__ == '__main__':
    conn = sqlite3.connect('database.db')
    with open('schema.sql', 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    conn.close()
    app.run(debug=True)