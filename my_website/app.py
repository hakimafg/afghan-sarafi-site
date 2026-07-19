from flask import Flask, render_template
import requests
from bs4 import BeautifulSoup
import sqlite3
from datetime import datetime

app = Flask(__name__)
DB_NAME = "database.db"

# ۱. ایجاد جدول دیتابیس در صورت عدم وجود
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS exchange_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            buy TEXT,
            sell TEXT,
            updated_at TEXT
        )
    ''')
    conn.commit()
    conn.close()

# ۲. تابع اسکرپ کردن و ذخیره/آپدیت در دیتابیس
def update_rates_in_db():
    url = "https://sarafi.af/fa/exchange-rates/sarai-shahzada"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            table = soup.find('table')
            if table:
                rows = table.find_all('tr')
                
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                for row in rows:
                    cells = [cell.text.strip() for cell in row.find_all('td')]
                    if len(cells) >= 3:
                        name = cells[0]
                        buy = cells[1]
                        sell = cells[2]
                        
                        # اگر ارز از قبل بود آپدیتش کن، اگر نبود جدید بساز
                        cursor.execute('''
                            INSERT INTO exchange_rates (name, buy, sell, updated_at)
                            VALUES (?, ?, ?, ?)
                            ON CONFLICT(name) DO UPDATE SET
                                buy = excluded.buy,
                                sell = excluded.sell,
                                updated_at = excluded.updated_at
                        ''', (name, buy, sell, current_time))
                
                conn.commit()
                conn.close()
                print("✓ دیتابیس با موفقیت آپدیت شد.")
    except Exception as e:
        print(f"خطا در بروزرسانی دیتابیس: {e}")

# ۳. خواندن اطلاعات از دیتابیس خودمان
def get_rates_from_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT name, buy, sell, updated_at FROM exchange_rates")
    rows = cursor.fetchall()
    conn.close()
    
    rates_list = []
    last_update = "---"
    
    for row in rows:
        rates_list.append({
            'name': row[0],
            'buy': row[1],
            'sell': row[2]
        })
        last_update = row[3] # آخرین زمان بروزرسانی عمومی
        
    return rates_list, last_update

# مسیر اصلی سایت
@app.route('/')
def home():
    # در هر بار لود صفحه، اول یک بار دیتابیس را آپدیت میکنیم (بعداً این بخش را اتوماتیک‌تر میکنیم)
    update_rates_in_db()
    
    # حالا اطلاعات را با سرعت بالا از دیتابیس خودمان میخوانیم
    rates_list, last_update = get_rates_from_db()
    
    return render_template('index.html', rates=rates_list, last_update=last_update)

if __name__ == '__main__':
    init_db() # ساخت دیتابیس در اولین اجرای برنامه
    app.run(debug=True)