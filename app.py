import sqlite3
import os
from flask import Flask, render_template, request, redirect, url_for

# Явно указываем Flask искать шаблоны и статику в текущей папке проекта (.)
app = Flask(__name__, template_folder='.', static_folder='.', static_url_path='')
DB_NAME = 'database.db'

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # Чтобы обращаться к полям по именам
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Таблица курсы
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            duration INTEGER
        )
    ''')

    # Таблица студенты
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE
        )
    ''')

    # Таблица прогресса
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            course_id INTEGER,
            status TEXT DEFAULT 'В процессе',
            percentage INTEGER DEFAULT 0,
            FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE,
            FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE CASCADE
        )
    ''')

    # Таблица сертификатов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS certificates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            course_id INTEGER,
            issue_date TEXT,
            cert_code TEXT UNIQUE,
            FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE,
            FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE CASCADE
        )
    ''')

    conn.commit()
    conn.close()


# --- МАРШРУТЫ (ROUTES) ---

@app.route('/')
def index():
    conn = get_db_connection()

    # 1. Получаем данные о прогрессе для таблицы
    progress_list = conn.execute('''
        SELECT p.id, s.name as student_name, c.title as course_title, p.status, p.percentage 
        FROM progress p
        JOIN students s ON p.student_id = s.id
        JOIN courses c ON p.course_id = c.id
    ''').fetchall()

    # 2. Получаем сертификаты для таблицы
    certificates = conn.execute('''
        SELECT cert.id, s.name as student_name, c.title as course_title, cert.issue_date, cert.cert_code
        FROM certificates cert
        JOIN students s ON cert.student_id = s.id
        JOIN courses c ON cert.course_id = c.id
    ''').fetchall()

    # 3. КРИТИЧЕСКИ ВАЖНО: Получаем студентов и курсы для выпадающих списков!
    students_list = conn.execute('SELECT id, name FROM students').fetchall()
    courses_list = conn.execute('SELECT id, title FROM courses').fetchall()

    conn.close()

    # Передаем ВСЕ переменные в шаблон index.html
    return render_template('index.html',
                           progress=progress_list,
                           certificates=certificates,
                           students=students_list,
                           courses=courses_list)


# --- CRUD КУРСЫ ---
@app.route('/courses', methods=['GET', 'POST'])
def courses():
    conn = get_db_connection()
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        duration = request.form['duration']
        conn.execute('INSERT INTO courses (title, description, duration) VALUES (?, ?, ?)',
                     (title, description, duration))
        conn.commit()
        return redirect(url_for('courses'))

    courses_list = conn.execute('SELECT * FROM courses').fetchall()
    conn.close()
    return render_template('courses.html', courses=courses_list)


@app.route('/courses/update/<int:id>', methods=['POST'])
def update_course(id):
    title = request.form['title']
    description = request.form['description']
    duration = request.form['duration']

    conn = get_db_connection()
    conn.execute('UPDATE courses SET title = ?, description = ?, duration = ? WHERE id = ?',
                 (title, description, duration, id))
    conn.commit()
    conn.close()
    return redirect(url_for('courses'))


@app.route('/courses/delete/<int:id>')
def delete_course(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM courses WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('courses'))


# --- CRUD СТУДЕНТЫ ---
@app.route('/students', methods=['GET', 'POST'])
def students():
    conn = get_db_connection()
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        conn.execute('INSERT INTO students (name, email) VALUES (?, ?)', (name, email))
        conn.commit()
        return redirect(url_for('students'))

    students_list = conn.execute('SELECT * FROM students').fetchall()
    conn.close()
    return render_template('students.html', students=students_list)


@app.route('/students/update/<int:id>', methods=['POST'])
def update_student(id):
    name = request.form['name']
    email = request.form['email']

    conn = get_db_connection()
    conn.execute('UPDATE students SET name = ?, email = ? WHERE id = ?', (name, email, id))
    conn.commit()
    conn.close()
    return redirect(url_for('students'))


@app.route('/students/delete/<int:id>')
def delete_student(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM students WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('students'))


# --- CRUD ПРОГРЕСС ---
@app.route('/progress/add', methods=['POST'])
def add_progress():
    student_id = request.form['student_id']
    course_id = request.form['course_id']
    status = request.form['status']
    percentage = request.form['percentage']

    conn = get_db_connection()
    conn.execute('INSERT INTO progress (student_id, course_id, status, percentage) VALUES (?, ?, ?, ?)',
                 (student_id, course_id, status, percentage))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))


@app.route('/progress/delete/<int:id>')
def delete_progress(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM progress WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))


# --- CRUD СЕРТИФИКАТЫ ---
@app.route('/certificates/add', methods=['POST'])
def add_certificate():
    student_id = request.form['student_id']
    course_id = request.form['course_id']
    issue_date = request.form['issue_date']
    cert_code = request.form['cert_code']

    conn = get_db_connection()
    try:
        conn.execute('INSERT INTO certificates (student_id, course_id, issue_date, cert_code) VALUES (?, ?, ?, ?)',
                     (student_id, course_id, issue_date, cert_code))
        conn.commit()
    except sqlite3.IntegrityError:
        print("Ошибка: Такой код сертификата уже существует!")
    conn.close()
    return redirect(url_for('index'))


@app.route('/certificates/delete/<int:id>')
def delete_certificate(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM certificates WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))


if __name__ == '__main__':
    init_db()  # Создаем БД при запуске
    app.run(debug=True)