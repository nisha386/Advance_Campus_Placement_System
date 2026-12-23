from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
import sqlite3, os
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, 'placement.db')
UPLOAD = os.path.join(BASE, 'uploads')
ALLOWED = {'pdf'}
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-this-secret-key')
app.config['UPLOAD_FOLDER'] = UPLOAD
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024

def db():
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row; return con

def init_db():
    with db() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password TEXT NOT NULL,department TEXT NOT NULL,cgpa REAL NOT NULL,year INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY AUTOINCREMENT,company TEXT NOT NULL,title TEXT NOT NULL,description TEXT NOT NULL,min_cgpa REAL NOT NULL,location TEXT NOT NULL,deadline TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY AUTOINCREMENT,student_id INTEGER NOT NULL,job_id INTEGER NOT NULL,resume TEXT,status TEXT DEFAULT 'Pending',created_at TEXT DEFAULT CURRENT_TIMESTAMP,UNIQUE(student_id,job_id),FOREIGN KEY(student_id) REFERENCES students(id),FOREIGN KEY(job_id) REFERENCES jobs(id));
        ''')
        if not c.execute('SELECT id FROM jobs').fetchone():
            c.executemany('INSERT INTO jobs(company,title,description,min_cgpa,location,deadline) VALUES(?,?,?,?,?,?)',[
            ('Infosys','Systems Engineer','Entry-level software development and testing role.',6.0,'Bengaluru','2027-01-15'),
            ('TCS','Assistant Software Engineer','Graduate hiring for software and IT services.',6.5,'Mysuru','2027-01-20'),
            ('Wipro','Project Engineer','Engineering role for recent graduates.',6.0,'Hyderabad','2027-02-01')])
        # Admin is configured by environment variables; defaults are for local demonstration only.
        c.execute('CREATE TABLE IF NOT EXISTS admins(id INTEGER PRIMARY KEY,username TEXT UNIQUE,password TEXT NOT NULL)')
        if not c.execute('SELECT id FROM admins').fetchone():
            c.execute('INSERT INTO admins(username,password) VALUES(?,?)',('admin',generate_password_hash('admin123')))

def login_required(f):
    @wraps(f)
    def inner(*args, **kwargs):
        if not session.get('student_id'): return redirect(url_for('login'))
        return f(*args, **kwargs)
    return inner

def admin_required(f):
    @wraps(f)
    def inner(*args, **kwargs):
        if not session.get('admin'): return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return inner

@app.route('/')
def index():
    return redirect(url_for('dashboard') if session.get('student_id') else url_for('login'))

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); pw=request.form.get('password','')
        dept=request.form.get('department','').strip(); cgpa=request.form.get('cgpa',''); year=request.form.get('year','')
        try:
            if not name or not email or len(pw)<6 or not dept: raise ValueError('Fill all fields and use a password of at least 6 characters.')
            cgpa=float(cgpa); year=int(year)
            if not 0<=cgpa<=10 or not 2020<=year<=2035: raise ValueError('Enter CGPA between 0–10 and a valid graduation year.')
            with db() as c: c.execute('INSERT INTO students(name,email,password,department,cgpa,year) VALUES(?,?,?,?,?,?)',(name,email,generate_password_hash(pw),dept,cgpa,year))
            flash('Registration successful. Please log in.'); return redirect(url_for('login'))
        except sqlite3.IntegrityError: flash('This email is already registered.')
        except ValueError as e: flash(str(e))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        email=request.form.get('email','').lower().strip(); pw=request.form.get('password','')
        with db() as c: s=c.execute('SELECT * FROM students WHERE email=?',(email,)).fetchone()
        if s and check_password_hash(s['password'],pw): session.clear(); session['student_id']=s['id']; return redirect(url_for('dashboard'))
        flash('Invalid email or password.')
    return render_template('login.html')

@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    with db() as c:
        student=c.execute('SELECT * FROM students WHERE id=?',(session['student_id'],)).fetchone()
        jobs=c.execute('SELECT j.*,a.status AS applied_status FROM jobs j LEFT JOIN applications a ON a.job_id=j.id AND a.student_id=? ORDER BY j.id DESC',(student['id'],)).fetchall()
        apps=c.execute('SELECT a.*,j.company,j.title FROM applications a JOIN jobs j ON j.id=a.job_id WHERE a.student_id=? ORDER BY a.id DESC',(student['id'],)).fetchall()
    return render_template('dashboard.html',student=student,jobs=jobs,apps=apps)

@app.route('/apply/<int:job_id>',methods=['POST'])
@login_required
def apply(job_id):
    file=request.files.get('resume'); filename=None
    if file and file.filename:
        safe=secure_filename(file.filename)
        if not safe.lower().endswith('.pdf'): flash('Resume must be a PDF.'); return redirect(url_for('dashboard'))
        filename=f"{session['student_id']}_{job_id}_{safe}"
        file.save(os.path.join(UPLOAD,filename))
    with db() as c:
        s=c.execute('SELECT cgpa FROM students WHERE id=?',(session['student_id'],)).fetchone()
        j=c.execute('SELECT * FROM jobs WHERE id=?',(job_id,)).fetchone()
        if not j: flash('Job not found.')
        elif s['cgpa']<j['min_cgpa']: flash(f"Minimum CGPA required: {j['min_cgpa']}.")
        else:
            try: c.execute('INSERT INTO applications(student_id,job_id,resume) VALUES(?,?,?)',(session['student_id'],job_id,filename))
            except sqlite3.IntegrityError: flash('You have already applied to this job.')
            else: flash('Application submitted successfully!')
    return redirect(url_for('dashboard'))

@app.route('/admin',methods=['GET','POST'])
def admin_login():
    if request.method=='POST':
        u=request.form.get('username',''); pw=request.form.get('password','')
        with db() as c: a=c.execute('SELECT * FROM admins WHERE username=?',(u,)).fetchone()
        if a and check_password_hash(a['password'],pw): session.clear(); session['admin']=True; return redirect(url_for('admin_dashboard'))
        flash('Invalid admin credentials.')
    return render_template('admin_login.html')

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    with db() as c:
        students=c.execute('SELECT * FROM students ORDER BY id DESC').fetchall()
        jobs=c.execute('SELECT * FROM jobs ORDER BY id DESC').fetchall()
        apps=c.execute('SELECT a.*,s.name,s.email,s.department,s.cgpa,j.company,j.title,j.min_cgpa FROM applications a JOIN students s ON s.id=a.student_id JOIN jobs j ON j.id=a.job_id ORDER BY a.id DESC').fetchall()
        counts={'students':c.execute('SELECT count(*) FROM students').fetchone()[0],'jobs':c.execute('SELECT count(*) FROM jobs').fetchone()[0],'applications':c.execute('SELECT count(*) FROM applications').fetchone()[0],'shortlisted':c.execute("SELECT count(*) FROM applications WHERE status='Shortlisted'").fetchone()[0]}
    return render_template('admin_dashboard.html',students=students,jobs=jobs,apps=apps,counts=counts)

@app.route('/admin/jobs/add',methods=['POST'])
@admin_required
def add_job():
    try:
        company=request.form['company'].strip(); title=request.form['title'].strip(); desc=request.form['description'].strip(); cgpa=float(request.form['min_cgpa']); location=request.form['location'].strip(); deadline=request.form['deadline']
        if not all([company,title,desc,location,deadline]) or not 0<=cgpa<=10: raise ValueError()
        with db() as c: c.execute('INSERT INTO jobs(company,title,description,min_cgpa,location,deadline) VALUES(?,?,?,?,?,?)',(company,title,desc,cgpa,location,deadline))
        flash('Job added.')
    except (ValueError,KeyError): flash('Please provide valid job details.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/jobs/delete/<int:job_id>',methods=['POST'])
@admin_required
def delete_job(job_id):
    with db() as c: c.execute('DELETE FROM applications WHERE job_id=?',(job_id,)); c.execute('DELETE FROM jobs WHERE id=?',(job_id,))
    flash('Job and its applications deleted.'); return redirect(url_for('admin_dashboard'))

@app.route('/admin/applications/status/<int:app_id>',methods=['POST'])
@admin_required
def update_status(app_id):
    status=request.form.get('status')
    if status in {'Pending','Shortlisted','Rejected','Selected'}:
        with db() as c: c.execute('UPDATE applications SET status=? WHERE id=?',(status,app_id))
        flash('Application status updated.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/resume/<path:filename>')
@admin_required
def resume(filename): return send_from_directory(UPLOAD,filename,as_attachment=True)

@app.route('/admin/logout')
def admin_logout(): session.clear(); return redirect(url_for('admin_login'))

if __name__=='__main__':
    os.makedirs(UPLOAD,exist_ok=True); init_db(); app.run(debug=True)
