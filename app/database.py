import sqlite3
from pathlib import Path
import os

# Пути к файлам базы данных и папке с фотографиями
DB_PATH = Path(__file__).parent / 'data' / 'finance.db'
PHOTO_DIR = Path(__file__).parent / 'data' / 'photos'

DB_PATH.parent.mkdir(parents=True, exist_ok=True)
PHOTO_DIR.mkdir(parents=True, exist_ok=True)


class Database:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        cur = self.conn.cursor()
        cur.execute('''CREATE TABLE IF NOT EXISTS accounts(
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT, balance REAL)''')
        cur.execute('''CREATE TABLE IF NOT EXISTS transactions(
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        date TEXT, account_id INTEGER,
                        category TEXT, amount REAL,
                        comment TEXT,
                        photo_path TEXT)''')  # добавили фото
        self.conn.commit()

    # Добавление нового счёта
    def add_account(self, name, balance=0):
        cur = self.conn.cursor()
        cur.execute('INSERT INTO accounts(name,balance) VALUES(?,?)', (name, balance))
        self.conn.commit()

    # Получение списка всех счетов
    def list_accounts(self):
        return self.conn.execute('SELECT * FROM accounts').fetchall()

    # Добавление новой транзакции
    def add_transaction(self, date, account_id, category, amount, comment, photo_path=None):
        cur = self.conn.cursor()
        cur.execute(
            'INSERT INTO transactions(date, account_id, category, amount, comment, photo_path) VALUES (?, ?, ?, ?, ?, ?)',
            (date, account_id, category, amount, comment, photo_path)
        )
        self.conn.commit()

    # Получение списка всех транзакций с привязкой к названию счёта
    def list_transactions(self):
        q = '''SELECT t.id,t.date,a.name as account,t.category,t.amount,t.comment,t.photo_path
               FROM transactions t JOIN accounts a ON a.id=t.account_id'''
        return self.conn.execute(q).fetchall()

    # Удаление транзакции и связанное фото
    def delete_transaction(self, date, account_name, category, amount):

        cur = self.conn.cursor()

        cur.execute("SELECT id FROM accounts WHERE name=?", (account_name,))
        acc = cur.fetchone()
        if not acc:
            raise ValueError("Счёт не найден")

        account_id = acc["id"]

        # Поиск фото, если есть
        cur.execute("""
            SELECT photo_path FROM transactions
            WHERE date=? AND account_id=? AND category=? AND amount=?
        """, (date, account_id, category, amount))
        row = cur.fetchone()

        if row and row["photo_path"]:
            photo_path = Path(row["photo_path"]).resolve()  # 🔹 абсолютный путь
            if photo_path.exists():
                try:
                    os.remove(photo_path)
                    print(f"[INFO] Фото удалено: {photo_path}")
                except Exception as e:
                    print(f"[WARNING] Не удалось удалить фото: {e}")
            else:
                print(f"[WARNING] Файл не найден: {photo_path}")

        cur.execute("""
            DELETE FROM transactions 
            WHERE date=? AND account_id=? AND category=? AND amount=?
        """, (date, account_id, category, amount))
        self.conn.commit()

        # Возвращение суммы на счёт
        self.update_account_balance(account_id, -amount)

    # Возвращает путь к фото для указанной транзакции
    def get_transaction_photo(self, date, account_name, category, amount):
        cur = self.conn.cursor()
        cur.execute("""
            SELECT t.photo_path FROM transactions t
            JOIN accounts a ON a.id = t.account_id
            WHERE t.date=? AND a.name=? AND t.category=? AND t.amount=?
        """, (date, account_name, category, amount))
        row = cur.fetchone()

        if row and row["photo_path"] and Path(row["photo_path"]).exists():
            return Path(row["photo_path"])
        return None

    # Обновление баланса счёта
    def update_account_balance(self, account_id, delta):
        cur = self.conn.cursor()
        cur.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (delta, account_id))
        self.conn
