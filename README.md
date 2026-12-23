# Advanced Campus Placement System

A Flask + SQLite mini project. Features student registration/login, job browsing and CGPA eligibility, job applications with optional PDF resumes, application tracking, and admin dashboard to manage jobs/statuses.

## Requirements
- Python 3.9+

## Setup (Windows)
1. Extract this folder.
2. Open the folder in VS Code.
3. Open Terminal > New Terminal.
4. Run:
   ```
   py -m venv venv
   venv\\Scripts\\activate
   pip install -r requirements.txt
   ```
5. Run:
   ```
   python app.py
   ```
6. Open http://127.0.0.1:5000 in your browser.

## Setup (macOS/Linux)
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```
Then open http://127.0.0.1:5000.

## Demo admin credentials
- Username: `admin`
- Password: `admin123`

## Student test
Register a student account from the login page, then login. Try CGPA 7.5 for all seeded jobs.

## Database
SQLite database `placement.db` is created automatically on first run. The initial job listings are seeded once. Admin credentials are hashed. The demo admin password should be changed before deployment; this is a local learning project, not production-ready.

## Main routes
- `/register` - student registration
- `/login` - student login
- `/dashboard` - jobs, apply and status tracking
- `/admin` - admin login
- `/admin/dashboard` - admin overview, add/delete jobs and application status management

## Limitations / security notes
For a classroom demonstration only. Add CSRF protection, stricter upload validation, production secret configuration, rate limiting, and secure deployment configuration before real-world use. Uploaded PDFs are restricted by extension and file size, but this is not robust content validation.
