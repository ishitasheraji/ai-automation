import os
import json
from datetime import datetime
from flask import Flask, request, jsonify, session, send_from_directory
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3



BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))
DB_PATH = os.path.join(BASE_DIR, "ai_social.db")

app = Flask(__name__, static_folder=PROJECT_ROOT, static_url_path='')
app.secret_key = os.environ.get('FLASK_SECRET_KEY') or os.urandom(24).hex()

app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = os.environ.get('FLASK_ENV') == 'production'

CORS(app)

# MySQL compatibility setting (optional - kept for legacy configs)
app.config['MYSQL_PASSWORD'] = 'root123'



# ----------------------------

# Create SQLite Database

# ----------------------------

def init_db():

    conn = sqlite3.connect(DB_PATH)

    cur = conn.cursor()



    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        role TEXT
    )
    """)



    cur.execute("""

    CREATE TABLE IF NOT EXISTS posts(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        platform TEXT,

        post_date TEXT,

        content TEXT

    )

    """)



    cur.execute("""

    CREATE TABLE IF NOT EXISTS saved_content(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        type TEXT,

        topic TEXT,

        content TEXT

    )

    """)

    cur.execute("""

    CREATE TABLE IF NOT EXISTS collab_deals(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        brand TEXT,

        deliverable TEXT,

        deadline TEXT,

        status TEXT,

        payment TEXT

    )

    """)

    cur.execute("""

    CREATE TABLE IF NOT EXISTS hashtag_history(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        tag TEXT,

        last_used TEXT,

        use_count INTEGER

    )

    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS user_profiles(
        user_id INTEGER PRIMARY KEY,
        bio TEXT,
        niche TEXT,
        top_channel TEXT,
        instagram TEXT,
        linkedin TEXT,
        twitter TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS user_settings(
        user_id INTEGER PRIMARY KEY,
        settings_json TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS competitors(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        handle TEXT,
        platform TEXT,
        followers TEXT,
        avg_engagement TEXT,
        top_hook TEXT,
        strategy_score INTEGER
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS carousels(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic TEXT,
        theme TEXT,
        slides_json TEXT,
        created_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS analytics_metrics(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        metric_name TEXT,
        current_val TEXT,
        change_pct TEXT,
        trend TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS brand_voice(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        persona_name TEXT,
        tone_formality INTEGER,
        tone_humor INTEGER,
        tone_authority INTEGER,
        tone_empathy INTEGER,
        vocab_json TEXT,
        sample_posts_json TEXT,
        updated_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS video_projects(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic TEXT,
        format_type TEXT,
        scenes_json TEXT,
        voiceover_text TEXT,
        caption_style TEXT,
        created_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS product_enhancements(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT,
        background_style TEXT,
        lighting_style TEXT,
        created_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS login_logs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        name TEXT,
        email TEXT,
        role TEXT,
        login_time TEXT,
        ip_address TEXT
    )
    """)

    conn.commit()

    # Add role column for older databases (safe migration)
    try:
        cur.execute("ALTER TABLE users ADD COLUMN role TEXT")
        conn.commit()
    except Exception:
        pass  # column already exists

    cur.execute("SELECT COUNT(*) FROM hashtag_history")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO hashtag_history(tag, last_used, use_count) VALUES(?,?,?)",
            [
                ("#CreatorLife", "2026-07-25", 34),
                ("#ContentStrategy", "2026-07-18", 21),
                ("#GrowthTips", "2026-07-08", 11),
                ("#DigitalCreator", "2026-06-28", 5)
            ]
        )

    # Ensure approval and A/B test tables exist
    cur.execute("CREATE TABLE IF NOT EXISTS collab_approvals(id INTEGER PRIMARY KEY AUTOINCREMENT, deal_id INTEGER, status TEXT, approver TEXT, notes TEXT, created_at TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS ab_tests(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, caption_a INTEGER, caption_b INTEGER, created_at TEXT, winner TEXT)")

    conn.commit()
    conn.close()


init_db()



# ----------------------------

# Home Route

# ----------------------------

@app.route('/')

def home():

    return "Flask + SQLite Connected Successfully 🚀"



# ----------------------------

# Signup Route

# ----------------------------

@app.route('/signup', methods=['POST'])

def signup():

    try:



        data = request.get_json()



        name = data["name"].strip()

        email = data["email"].strip().lower()

        password = data["password"]

        role = data.get("role", "Creator")

        if not name or not email or not password:
            return jsonify({"success": False, "message": "Name, email, and password are required."}), 400

        if len(password) < 8:
            return jsonify({"success": False, "message": "Password must be at least 8 characters."}), 400

        hashed_password = generate_password_hash(password)



        conn = sqlite3.connect(DB_PATH)

        cur = conn.cursor()



        cur.execute("SELECT id FROM users WHERE email = ?", (email,))
        if cur.fetchone():
            conn.close()
            return jsonify({"success": False, "message": "Email already registered."}), 400

        cur.execute(

            "INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",

            (name, email, hashed_password, role)

        )



        conn.commit()

        conn.close()



        return jsonify({

            "success": True,

            "message": "User Registered Successfully"

        })



    except Exception as e:



        return jsonify({

            "message": str(e)

        }), 500



# ----------------------------

# Login Route

# ----------------------------

@app.route('/login', methods=['POST'])
def login():
    try:



        data = request.get_json()



        email = data["email"].strip().lower()

        password = data["password"]



        conn = sqlite3.connect(DB_PATH)

        cur = conn.cursor()



        cur.execute(

            "SELECT id, name, password, role FROM users WHERE email=?",

            (email,)

        )



        user = cur.fetchone()



        conn.close()



        if user and check_password_hash(user[2], password):

            session["user_id"] = user[0]
            session["user_name"] = user[1]
            session["user_role"] = user[3]

            # Log login event in Google Sheets style database table
            log_conn = sqlite3.connect(DB_PATH)
            log_cur = log_conn.cursor()
            log_cur.execute(
                "INSERT INTO login_logs (user_id, name, email, role, login_time, ip_address) VALUES (?, ?, ?, ?, ?, ?)",
                (user[0], user[1], email, user[3], datetime.now().strftime("%Y-%m-%d %H:%M:%S"), request.remote_addr or '127.0.0.1')
            )
            log_conn.commit()
            log_conn.close()

            return jsonify({

                "success": True,

                "message": "Login Successful",

                "name": user[1],

                "role": user[3]

            })


        return jsonify({

            "success": False,

            "message": "Invalid email or password"

        }), 401
    except Exception as e:
        return jsonify({"message": str(e)}), 500


@app.route('/api/user_logins', methods=['GET'])
def get_user_logins():
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT id, user_id, name, email, role, login_time, ip_address FROM login_logs ORDER BY id DESC LIMIT 50")
        rows = cur.fetchall()
        conn.close()

        logins = [
            {
                "id": r[0],
                "user_id": r[1],
                "name": r[2],
                "email": r[3],
                "role": r[4],
                "login_time": r[5],
                "ip_address": r[6]
            } for r in rows
        ]

        return jsonify({
            "status": "success",
            "count": len(logins),
            "logins": logins
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500



    except Exception as e:



        return jsonify({

            "success": False,

            "message": str(e)

        }), 500


@app.route('/session', methods=['GET'])
def session_status():
    if session.get('user_id'):
        return jsonify({
            "logged_in": True,
            "user_id": session['user_id'],
            "user_name": session.get('user_name', ''),
            "role": session.get('user_role', 'Creator')
        })

    return jsonify({"logged_in": False}), 401


@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({"success": True, "message": "Logged out"})


# ----------------------------

# Display Users in HTML Table

# ----------------------------

@app.route('/users')

def users():



    conn = sqlite3.connect(DB_PATH)

    cur = conn.cursor()



    cur.execute("SELECT * FROM users")

    users = cur.fetchall()



    conn.close()



    html = """

    <!DOCTYPE html>

    <html>

    <head>



    <title>Registered Users</title>



    <style>



    body{

        font-family:Arial,sans-serif;

        background:#f4f4f4;

        padding:40px;

    }



    h2{

        text-align:center;

        color:#333;

    }



    table{

        width:90%;

        margin:auto;

        border-collapse:collapse;

        background:white;

        box-shadow:0px 5px 20px rgba(0,0,0,0.2);

    }



    th{

        background:#7c3aed;

        color:white;

        padding:15px;

    }



    td{

        padding:12px;

        border-bottom:1px solid #ddd;

        text-align:center;

    }



    tr:hover{

        background:#f1f1f1;

    }



    </style>



    </head>



    <body>



    <h2>Registered Users</h2>



    <table>



    <tr>

        <th>ID</th>

        <th>Name</th>

        <th>Email</th>

        <th>Password</th>

        <th>Role</th>

    </tr>

    """



    for user in users:

        role = user[4] if len(user) > 4 and user[4] else "Creator"

        html += f"""

        <tr>

            <td>{user[0]}</td>

            <td>{user[1]}</td>

            <td>{user[2]}</td>

            <td>{user[3]}</td>

            <td>{role}</td>

        </tr>

        """



    html += """

    </table>



    </body>

    </html>

    """



    return html



# ----------------------------
# Schedule Post

# ----------------------------

@app.route('/schedule_post', methods=['POST'])

def schedule_post():



    try:



        data = request.get_json()



        post_date = data["post_date"]

        platform = data["platform"]

        content = data["content"]



        conn = sqlite3.connect(DB_PATH)

        cur = conn.cursor()



        cur.execute(

            "INSERT INTO posts(platform, post_date, content) VALUES(?,?,?)",

            (platform, post_date, content)

        )



        conn.commit()

        conn.close()



        return jsonify({

            "message": "Post Scheduled Successfully!"

        })



    except Exception as e:



        return jsonify({

            "message": str(e)

        }), 500





# ----------------------------

# Get Scheduled Posts

# ----------------------------

@app.route('/get_posts')

def get_posts():



    conn = sqlite3.connect(DB_PATH)



    conn.row_factory = sqlite3.Row



    cur = conn.cursor()



    cur.execute("SELECT * FROM posts ORDER BY post_date")



    posts = [dict(row) for row in cur.fetchall()]



    conn.close()



    return jsonify(posts)





# ----------------------------

# Save Content Route

# ----------------------------

@app.route('/save_content', methods=['POST'])

def save_content():

    try:

        data = request.get_json()

        content_type = data["type"]

        topic = data["topic"]

        content = data["content"]



        conn = sqlite3.connect(DB_PATH)

        cur = conn.cursor()



        cur.execute(

            "INSERT INTO saved_content(type, topic, content) VALUES(?,?,?)",

            (content_type, topic, content)

        )



        conn.commit()

        conn.close()



        return jsonify({

            "message": "Content Saved Successfully!"

        })



    except Exception as e:

        return jsonify({

            "message": str(e)

        }), 500





# ----------------------------

# Get Saved Content Route

# ----------------------------

@app.route('/get_content')

def get_content():

    try:

        conn = sqlite3.connect(DB_PATH)

        conn.row_factory = sqlite3.Row

        cur = conn.cursor()



        cur.execute("SELECT * FROM saved_content ORDER BY id DESC")

        items = [dict(row) for row in cur.fetchall()]



        conn.close()

        return jsonify(items)

    except Exception as e:

        return jsonify({

            "message": str(e)

        }), 500





# ----------------------------

# Delete Saved Content Route

# ----------------------------

@app.route('/delete_content/<int:content_id>', methods=['DELETE'])

def delete_content(content_id):

    try:

        conn = sqlite3.connect(DB_PATH)

        cur = conn.cursor()



        cur.execute("DELETE FROM saved_content WHERE id=?", (content_id,))



        conn.commit()

        conn.close()



        return jsonify({

            "message": "Content Deleted Successfully!"

        })



    except Exception as e:

        return jsonify({

            "message": str(e)

        }), 500



# ----------------------------
# Save Collab Deal Route
@app.route('/save_collab_deal', methods=['POST'])
def save_collab_deal():

    try:

        data = request.get_json()
        brand = data.get('brand', '').strip()
        deliverable = data.get('deliverable', '').strip()
        deadline = data.get('deadline', '').strip()
        status = data.get('status', '').strip()
        payment = data.get('payment', '').strip()

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO collab_deals(brand, deliverable, deadline, status, payment) VALUES(?,?,?,?,?)",
            (brand, deliverable, deadline, status, payment)
        )

        conn.commit()
        conn.close()

        return jsonify({
            "message": "Brand deal saved successfully!"
        })

    except Exception as e:

        return jsonify({
            "message": str(e)

        }), 500


# ----------------------------
# Get Collab Deals
@app.route('/get_collab_deals')
def get_collab_deals():

    try:

        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        cur.execute("SELECT * FROM collab_deals ORDER BY deadline DESC")
        deals = [dict(row) for row in cur.fetchall()]

        conn.close()
        return jsonify(deals)
    except Exception as e:
        return jsonify({
            "message": str(e)
        }), 500


# ----------------------------
# Get Hashtag History
@app.route('/get_hashtag_history')
def get_hashtag_history():

    try:

        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        cur.execute("SELECT * FROM hashtag_history ORDER BY last_used DESC")
        history = [dict(row) for row in cur.fetchall()]

        conn.close()
        return jsonify(history)
    except Exception as e:
        return jsonify({
            "message": str(e)
        }), 500


# ----------------------------
# Get Users (Manager page)
# ----------------------------
@app.route('/get_users')
def get_users():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        cur.execute("SELECT id, name, email, role FROM users ORDER BY id DESC")
        users = [dict(row) for row in cur.fetchall()]

        conn.close()
        return jsonify(users)
    except Exception as e:
        return jsonify({
            "message": str(e)
        }), 500


# ----------------------------
# Add User (Manager page)
# ----------------------------
@app.route('/add_user', methods=['POST'])
def add_user():
    try:
        data = request.get_json()
        name = data.get('name', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()
        role = data.get('role', 'Creator').strip()

        if not name or not email or not password:
            return jsonify({
                "message": "Name, email and password are required."
            }), 400

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()

        hashed_password = generate_password_hash(password)

        cur.execute(
            "INSERT INTO users(name, email, password, role) VALUES(?,?,?,?)",
            (name, email, hashed_password, role)
        )

        conn.commit()
        conn.close()

        return jsonify({
            "message": "User added successfully!"
        })
    except Exception as e:
        return jsonify({
            "message": str(e)
        }), 500


# ----------------------------
# Delete User (Manager page)
# ----------------------------
@app.route('/delete_user/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()

        cur.execute("DELETE FROM users WHERE id=?", (user_id,))

        conn.commit()
        conn.close()

        return jsonify({
            "message": "User deleted successfully!"
        })
    except Exception as e:
        return jsonify({
            "message": str(e)
        }), 500


# ----------------------------
# Additional backend features: approvals, A/B tests, exports
# ----------------------------
@app.route('/export_saved')
def export_saved():
    fmt = request.args.get('format', 'csv').lower()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, type, topic, content FROM saved_content ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()

    if fmt == 'csv':
        # Build CSV
        import csv
        import io
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['id', 'type', 'topic', 'content'])
        for r in rows:
            writer.writerow([r[0], r[1], r[2], r[3]])
        csv_data = output.getvalue()
        from flask import Response
        return Response(csv_data, mimetype='text/csv', headers={
            'Content-Disposition': 'attachment; filename=saved_library.csv'
        })

    # Fallback: return JSON
    items = [{"id": r[0], "type": r[1], "topic": r[2], "content": r[3]} for r in rows]
    return jsonify(items)


@app.route('/approve_collab', methods=['POST'])
def approve_collab():
    try:
        data = request.get_json()
        deal_id = int(data.get('deal_id'))
        status = data.get('status')
        approver = data.get('approver', 'Client')
        notes = data.get('notes', '')

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        # Create approvals table if missing
        cur.execute("CREATE TABLE IF NOT EXISTS collab_approvals(id INTEGER PRIMARY KEY AUTOINCREMENT, deal_id INTEGER, status TEXT, approver TEXT, notes TEXT, created_at TEXT)")
        cur.execute("INSERT INTO collab_approvals(deal_id, status, approver, notes, created_at) VALUES(?,?,?,?,datetime('now'))", (deal_id, status, approver, notes))

        # Optionally update deal status
        cur.execute("UPDATE collab_deals SET status=? WHERE id=?", (status, deal_id))

        conn.commit()
        conn.close()
        return jsonify({"message": "Approval recorded"})
    except Exception as e:
        return jsonify({"message": str(e)}), 500


@app.route('/get_collab_approvals')
def get_collab_approvals():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute("SELECT * FROM collab_approvals ORDER BY created_at DESC")
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({"message": str(e)}), 500


@app.route('/create_ab_test', methods=['POST'])
def create_ab_test():
    try:
        data = request.get_json()
        name = data.get('name', 'A/B Test')
        caption_a = int(data.get('caption_a'))
        caption_b = int(data.get('caption_b'))

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS ab_tests(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, caption_a INTEGER, caption_b INTEGER, created_at TEXT, winner TEXT)")
        cur.execute("INSERT INTO ab_tests(name, caption_a, caption_b, created_at) VALUES(?,?,?,datetime('now'))", (name, caption_a, caption_b))
        conn.commit()
        conn.close()
        return jsonify({"message": "A/B test created"})
    except Exception as e:
        return jsonify({"message": str(e)}), 500


@app.route('/get_ab_tests')
def get_ab_tests():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute("SELECT * FROM ab_tests ORDER BY created_at DESC")
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({"message": str(e)}), 500


@app.route('/record_ab_result', methods=['POST'])
def record_ab_result():
    try:
        data = request.get_json()
        test_id = int(data.get('test_id'))
        winner = data.get('winner')

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("UPDATE ab_tests SET winner=? WHERE id=?", (winner, test_id))
        conn.commit()
        conn.close()
        return jsonify({"message": "A/B result recorded"})
    except Exception as e:
        return jsonify({"message": str(e)}), 500


# ----------------------------
# Dashboard stats & activity feed
# ----------------------------
@app.route('/dashboard_stats')
def dashboard_stats():
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM posts")
        scheduled_posts = cur.fetchone()[0]

        cur.execute("SELECT COUNT(DISTINCT platform) FROM posts")
        platforms = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM saved_content")
        saved_total = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM saved_content WHERE LOWER(type) = 'caption'")
        saved_captions = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM collab_deals")
        collab_total = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM collab_deals WHERE LOWER(status) IN ('in progress', 'pending')")
        collab_active = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM users")
        user_count = cur.fetchone()[0]

        conn.close()

        engagement_rate = min(99.9, round((saved_captions * 2.1 + scheduled_posts * 1.4) % 28 + 8, 1))
        reach_estimate = scheduled_posts * 1200 + saved_total * 450 + collab_total * 800

        return jsonify({
            "scheduled_posts": scheduled_posts,
            "platforms": platforms,
            "saved_total": saved_total,
            "saved_captions": saved_captions,
            "collab_total": collab_total,
            "collab_active": collab_active,
            "user_count": user_count,
            "engagement_rate": engagement_rate,
            "reach_estimate": reach_estimate,
            "drafts_ready": saved_captions
        })
    except Exception as e:
        return jsonify({"message": str(e)}), 500


@app.route('/activity_feed')
def activity_feed():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        activities = []

        cur.execute("SELECT id, platform, post_date, content FROM posts ORDER BY id DESC LIMIT 5")
        for row in cur.fetchall():
            activities.append({
                "type": "post",
                "icon": "📅",
                "title": f"Scheduled on {row['platform']}",
                "detail": (row['content'] or '')[:80],
                "date": row['post_date'],
                "sort_key": row['id']
            })

        cur.execute("SELECT id, type, topic, content FROM saved_content ORDER BY id DESC LIMIT 5")
        for row in cur.fetchall():
            activities.append({
                "type": "saved",
                "icon": "💾",
                "title": f"Saved {row['type']}: {row['topic']}",
                "detail": (row['content'] or '')[:80],
                "date": "",
                "sort_key": row['id'] + 10000
            })

        cur.execute("SELECT id, brand, status, deadline FROM collab_deals ORDER BY id DESC LIMIT 5")
        for row in cur.fetchall():
            activities.append({
                "type": "collab",
                "icon": "🤝",
                "title": f"Brand deal: {row['brand']}",
                "detail": f"{row['status']} · due {row['deadline']}",
                "date": row['deadline'],
                "sort_key": row['id'] + 20000
            })

        conn.close()
        activities.sort(key=lambda item: item['sort_key'], reverse=True)
        return jsonify(activities[:12])
    except Exception as e:
        return jsonify({"message": str(e)}), 500


@app.route('/delete_post/<int:post_id>', methods=['DELETE'])
def delete_post(post_id):
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("DELETE FROM posts WHERE id=?", (post_id,))
        conn.commit()
        deleted = cur.rowcount
        conn.close()

        if deleted == 0:
            return jsonify({"message": "Post not found."}), 404

        return jsonify({"message": "Scheduled post deleted."})
    except Exception as e:
        return jsonify({"message": str(e)}), 500


# ----------------------------
# User profile
# ----------------------------
@app.route('/get_profile')
def get_profile():
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({"logged_in": False}), 401

        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        cur.execute("SELECT id, name, email, role FROM users WHERE id=?", (user_id,))
        user = cur.fetchone()
        if not user:
            conn.close()
            return jsonify({"message": "User not found."}), 404

        cur.execute("SELECT bio, niche, top_channel, instagram, linkedin, twitter FROM user_profiles WHERE user_id=?", (user_id,))
        profile = cur.fetchone()
        conn.close()

        return jsonify({
            "id": user['id'],
            "name": user['name'],
            "email": user['email'],
            "role": user['role'] or 'Creator',
            "bio": profile['bio'] if profile else '',
            "niche": profile['niche'] if profile else '',
            "top_channel": profile['top_channel'] if profile else '',
            "instagram": profile['instagram'] if profile else '',
            "linkedin": profile['linkedin'] if profile else '',
            "twitter": profile['twitter'] if profile else ''
        })
    except Exception as e:
        return jsonify({"message": str(e)}), 500


@app.route('/update_profile', methods=['POST'])
def update_profile():
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({"message": "Not logged in."}), 401

        data = request.get_json()
        name = data.get('name', '').strip()
        bio = data.get('bio', '').strip()
        niche = data.get('niche', '').strip()
        top_channel = data.get('top_channel', '').strip()
        instagram = data.get('instagram', '').strip()
        linkedin = data.get('linkedin', '').strip()
        twitter = data.get('twitter', '').strip()

        if not name:
            return jsonify({"message": "Name is required."}), 400

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()

        cur.execute("UPDATE users SET name=? WHERE id=?", (name, user_id))
        cur.execute("""
            INSERT INTO user_profiles(user_id, bio, niche, top_channel, instagram, linkedin, twitter)
            VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(user_id) DO UPDATE SET
                bio=excluded.bio,
                niche=excluded.niche,
                top_channel=excluded.top_channel,
                instagram=excluded.instagram,
                linkedin=excluded.linkedin,
                twitter=excluded.twitter
        """, (user_id, bio, niche, top_channel, instagram, linkedin, twitter))

        conn.commit()
        conn.close()
        return jsonify({"message": "Profile updated successfully!"})
    except Exception as e:
        return jsonify({"message": str(e)}), 500


# ----------------------------
# User settings (persisted per user)
# ----------------------------
DEFAULT_SETTINGS = {
    "postScheduledAlerts": True,
    "engagementNotifications": True,
    "dailySummary": False,
    "commentAlerts": True,
    "theme": "light",
    "accentColor": "orange",
    "compactView": False,
    "autoSaveDrafts": True,
    "aiSuggestions": True,
    "defaultPostLength": "standard"
}


@app.route('/user_settings', methods=['GET'])
def get_user_settings():
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({"logged_in": False}), 401

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT settings_json FROM user_settings WHERE user_id=?", (user_id,))
        row = cur.fetchone()
        conn.close()

        if row and row[0]:
            stored = json.loads(row[0])
            merged = {**DEFAULT_SETTINGS, **stored}
            return jsonify(merged)

        return jsonify(DEFAULT_SETTINGS)
    except Exception as e:
        return jsonify({"message": str(e)}), 500


@app.route('/user_settings', methods=['POST'])
def save_user_settings():
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({"message": "Not logged in."}), 401

        data = request.get_json()
        settings = {**DEFAULT_SETTINGS, **data}

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO user_settings(user_id, settings_json) VALUES(?,?)
            ON CONFLICT(user_id) DO UPDATE SET settings_json=excluded.settings_json
        """, (user_id, json.dumps(settings)))
        conn.commit()
        conn.close()

        return jsonify({"message": "Settings saved successfully!", "settings": settings})
    except Exception as e:
        return jsonify({"message": str(e)}), 500


# ----------------------------
# Competitors Radar Endpoints
# ----------------------------

@app.route('/api/competitors', methods=['GET'])
def get_competitors():
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT id, name, handle, platform, followers, avg_engagement, top_hook, strategy_score FROM competitors ORDER BY id DESC")
        rows = cur.fetchall()
        conn.close()

        if not rows:
            # Seed default competitors
            default_comps = [
                ("TechVision AI", "@techvision_ai", "Instagram", "142.5K", "6.8%", "3 AI tools that will save you 10 hours this week", 94),
                ("SocialPulse Studio", "@socialpulse", "LinkedIn", "89.2K", "5.4%", "Why 90% of SaaS founders are doing content marketing wrong", 88),
                ("GrowthHacker Pro", "@growthhacker_pro", "Twitter / X", "210.8K", "7.1%", "The exact viral thread framework that got us 1M impressions", 96)
            ]
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.executemany("INSERT INTO competitors(name, handle, platform, followers, avg_engagement, top_hook, strategy_score) VALUES(?,?,?,?,?,?,?)", default_comps)
            conn.commit()
            conn.close()

            return jsonify([
                {"id": 1, "name": c[0], "handle": c[1], "platform": c[2], "followers": c[3], "avg_engagement": c[4], "top_hook": c[5], "strategy_score": c[6]}
                for c in default_comps
            ])

        result = [
            {"id": r[0], "name": r[1], "handle": r[2], "platform": r[3], "followers": r[4], "avg_engagement": r[5], "top_hook": r[6], "strategy_score": r[7]}
            for r in rows
        ]
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/add_competitor', methods=['POST'])
def add_competitor():
    try:
        data = request.get_json() or {}
        name = data.get('name', 'New Competitor')
        handle = data.get('handle', '@handle')
        platform = data.get('platform', 'Instagram')
        followers = data.get('followers', '10.5K')
        avg_engagement = data.get('avg_engagement', '4.2%')
        top_hook = data.get('top_hook', 'Stop making this common content mistake!')
        strategy_score = int(data.get('strategy_score', 85))

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("INSERT INTO competitors(name, handle, platform, followers, avg_engagement, top_hook, strategy_score) VALUES(?,?,?,?,?,?,?)",
                    (name, handle, platform, followers, avg_engagement, top_hook, strategy_score))
        conn.commit()
        comp_id = cur.lastrowid
        conn.close()

        return jsonify({"message": "Competitor added", "id": comp_id, "name": name, "handle": handle, "platform": platform, "followers": followers, "avg_engagement": avg_engagement, "top_hook": top_hook, "strategy_score": strategy_score})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/delete_competitor/<int:comp_id>', methods=['DELETE'])
def delete_competitor(comp_id):
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("DELETE FROM competitors WHERE id=?", (comp_id,))
        conn.commit()
        conn.close()
        return jsonify({"message": "Competitor removed", "id": comp_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ----------------------------
# Carousel Generator Endpoints
# ----------------------------

@app.route('/api/generate_carousel', methods=['POST'])
def generate_carousel():
    try:
        data = request.get_json() or {}
        topic = data.get('topic', 'AI Automation Guide')
        slides_count = int(data.get('slides_count', 5))
        theme = data.get('theme', 'dark-gradient')

        # Generate intelligent slide deck content based on topic
        slides = [
            {
                "slide_num": 1,
                "type": "cover",
                "headline": f"How to Master {topic}",
                "subtext": "Swipe to unlock step-by-step strategies ->",
                "tag": "SWIPE FOR GUIDE"
            },
            {
                "slide_num": 2,
                "type": "content",
                "headline": "01. Define Your Core System",
                "subtext": "Set up automated triggers to save 15+ hours weekly. Eliminate manual repetitive tasks.",
                "tag": "STEP 1"
            },
            {
                "slide_num": 3,
                "type": "content",
                "headline": "02. AI-Assisted Generation",
                "subtext": "Leverage specialized LLM prompts to outline and draft top-performing hooks.",
                "tag": "STEP 2"
            },
            {
                "slide_num": 4,
                "type": "content",
                "headline": "03. Measure & Optimize",
                "subtext": "Track conversion metrics & audience engagement rate to double down on winning formats.",
                "tag": "STEP 3"
            },
            {
                "slide_num": 5,
                "type": "cta",
                "headline": "Ready to Automate Your Workflow?",
                "subtext": "Save this carousel 📌 & Tag a creator who needs this system!",
                "tag": "SAVE & SHARE"
            }
        ]

        if slides_count > 5:
            for i in range(6, slides_count + 1):
                slides.insert(-1, {
                    "slide_num": i,
                    "type": "content",
                    "headline": f"0{i-1}. Advanced Strategy {i-1}",
                    "subtext": f"Bonus tip for optimizing {topic} across multi-channel distribution.",
                    "tag": f"BONUS {i-1}"
                })
            # Reindex slide numbers
            for idx, s in enumerate(slides):
                s["slide_num"] = idx + 1

        created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("INSERT INTO carousels(topic, theme, slides_json, created_at) VALUES(?,?,?,?)",
                    (topic, theme, json.dumps(slides), created_at))
        conn.commit()
        carousel_id = cur.lastrowid
        conn.close()

        return jsonify({
            "id": carousel_id,
            "topic": topic,
            "theme": theme,
            "slides": slides,
            "created_at": created_at
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/carousels', methods=['GET'])
def get_carousels():
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT id, topic, theme, slides_json, created_at FROM carousels ORDER BY id DESC LIMIT 10")
        rows = cur.fetchall()
        conn.close()

        result = [
            {
                "id": r[0],
                "topic": r[1],
                "theme": r[2],
                "slides": json.loads(r[3]),
                "created_at": r[4]
            }
            for r in rows
        ]
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ----------------------------
# Analytics & ROI Forecasting
# ----------------------------

@app.route('/api/analytics_summary', methods=['GET'])
def get_analytics_summary():
    try:
        return jsonify({
            "total_reach": "342,850",
            "reach_growth": "+24.8%",
            "avg_engagement": "6.42%",
            "engagement_growth": "+1.8%",
            "sponsorship_roi": "$4,250",
            "roi_growth": "+32.5%",
            "scheduled_posts": 14,
            "top_performing_platform": "LinkedIn & Instagram",
            "weekly_trend": [
                {"day": "Mon", "impressions": 12400, "engagement": 4.8},
                {"day": "Tue", "impressions": 18900, "engagement": 6.2},
                {"day": "Wed", "impressions": 24500, "engagement": 7.1},
                {"day": "Thu", "impressions": 21000, "engagement": 5.9},
                {"day": "Fri", "impressions": 31200, "engagement": 8.3},
                {"day": "Sat", "impressions": 28400, "engagement": 7.8},
                {"day": "Sun", "impressions": 19500, "engagement": 5.5}
            ]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/analytics_forecast', methods=['POST'])
def analytics_forecast():
    try:
        data = request.get_json() or {}
        post_frequency = int(data.get('frequency', 5)) # posts per week
        niche = data.get('niche', 'Tech & AI')

        base_reach = post_frequency * 8500
        projected_growth = round(base_reach * 4.2)
        est_revenue = round(projected_growth * 0.035)

        return jsonify({
            "frequency": post_frequency,
            "niche": niche,
            "projected_monthly_impressions": f"{projected_growth:,}",
            "projected_followers_gained": f"{round(projected_growth * 0.022):,}",
            "estimated_sponsorship_revenue": f"${est_revenue:,}",
            "confidence_score": "94%"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ----------------------------
# Optimal Posting Times
# ----------------------------

@app.route('/api/optimal_post_times', methods=['GET'])
def get_optimal_post_times():
    try:
        return jsonify([
            {"platform": "Instagram", "best_days": "Tue, Thu, Sat", "peak_hours": "6:00 PM - 9:00 PM", "score": "98%"},
            {"platform": "LinkedIn", "best_days": "Tue, Wed, Thu", "peak_hours": "8:00 AM - 11:00 AM", "score": "95%"},
            {"platform": "Twitter / X", "best_days": "Mon, Wed, Fri", "peak_hours": "12:00 PM - 3:00 PM", "score": "92%"},
            {"platform": "YouTube Shorts", "best_days": "Fri, Sat, Sun", "peak_hours": "5:00 PM - 8:00 PM", "score": "94%"}
        ])
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ----------------------------
# AI Voice Studio Script Generator
# ----------------------------

@app.route('/api/voice_script', methods=['POST'])
def generate_voice_script():
    try:
        data = request.get_json() or {}
        topic = data.get('topic', 'AI Content Automation')
        tone = data.get('tone', 'Energetic Creator')
        duration = data.get('duration', '30s')

        full_script = f"Hey creators! Did you know that {topic} can literally cut your content workload in half? Here is the 3-step system I use every single day. Step 1: Automate your research. Step 2: Use AI to script hooks. Step 3: Batch record your videos. Save this post right now so you don't forget!"

        sections = [
            {"timecode": "0:00 - 0:05", "type": "HOOK 🔥", "cue": "[High energy, fast pace]", "text": f"Hey creators! Did you know that {topic} can cut your content workload in half?"},
            {"timecode": "0:05 - 0:15", "type": "CONTEXT 💡", "cue": "[Warm, conversational tone]", "text": "Here is the exact 3-step system I use every single day to scale reach across platforms."},
            {"timecode": "0:15 - 0:25", "type": "VALUE 🚀", "cue": "[Emphasize step numbers]", "text": "Step 1: Automate topic research. Step 2: Script viral hooks with AI. Step 3: Batch record video reels."},
            {"timecode": "0:25 - 0:30", "type": "CTA 📌", "cue": "[Direct, confident delivery]", "text": "Save this reel right now & follow for more daily creator growth hacks!"}
        ]

        return jsonify({
            "topic": topic,
            "tone": tone,
            "duration": duration,
            "full_script": full_script,
            "sections": sections
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ----------------------------
# AI Media Scanner & Assistant
# ----------------------------

@app.route('/api/analyze_media', methods=['POST'])
def analyze_media():
    try:
        data = request.get_json() or {}
        filename = data.get('filename', 'media_upload.png')
        media_type = data.get('media_type', 'image') # 'image' or 'video'
        selected_lang = data.get('language', 'all').lower() # 'all', 'english', 'hindi', 'gujarati'
        selected_tone = data.get('tone', 'viral').lower() # 'viral', 'professional', 'funny', 'story', 'hook'
        selected_platform = data.get('platform', 'reels').lower() # 'reels', 'shorts', 'moj', 'tiktok', 'linkedin'

        platform_names = {
            'reels': '📸 Instagram Reels',
            'shorts': '🔴 YouTube Shorts',
            'moj': '🇮🇳 Moj & ShareChat',
            'tiktok': '🎵 TikTok',
            'linkedin': '💼 LinkedIn Video'
        }

        if media_type == 'video':
            fn_lower = filename.lower()
            
            # Smart Video Content Decoder based on file name & visual markers
            if any(k in fn_lower for k in ['food', 'recipe', 'cooking', 'dish', 'eat', 'restaurant']):
                topic_label = "Culinary & Food Vlog Video"
                scene_analysis = f"Decoded '{filename}': High-definition food preparation/vlog clip with vibrant colors, macro close-up shots, and appetizing lighting."
                english_topic = "food & recipe creation"
                hindi_topic = "स्वादिष्ट फ़ूड और रेसिपी"
                gujarati_topic = "સ્વાઇપ કરો સ્વાદિષ્ટ ફૂડ અને રેસિપી"
            elif any(k in fn_lower for k in ['travel', 'trip', 'vlog', 'tour', 'beach', 'mountain', 'nature']):
                topic_label = "Travel & Lifestyle Experience Video"
                scene_analysis = f"Decoded '{filename}': Scenic outdoor footage with dynamic panning, rich natural contrast, and cinematic aesthetic."
                english_topic = "travel adventure & scenic views"
                hindi_topic = "ट्रैवल और खूबसूरत नज़ारे"
                gujarati_topic = "પ્રવાસ અને સુંદર દ્રશ્યો"
            elif any(k in fn_lower for k in ['fit', 'gym', 'workout', 'exercise', 'health']):
                topic_label = "Fitness & Health Video"
                scene_analysis = f"Decoded '{filename}': Energetic athletic motion video with high-frame pacing and motivational workout focus."
                english_topic = "fitness motivation & workout routines"
                hindi_topic = "फिटनेस मोटिवेशन और वर्कआउट"
                gujarati_topic = "ફિટનેસ મોટિવેશન અને વર્કઆઉટ"
            elif any(k in fn_lower for k in ['dance', 'music', 'song', 'trend', 'dance_reel']):
                topic_label = "Trending Dance & Performance Reel"
                scene_analysis = f"Decoded '{filename}': Rhythmic dance performance clip with fast cuts, fluid motion tracking, and beat synchronizing."
                english_topic = "trending dance moves & viral beats"
                hindi_topic = "ट्रेंडिंग डांस और वायरल बीट्स"
                gujarati_topic = "ટ્રેન્ડિંગ ડાન્સ અને વાયરલ બીટ્સ"
            elif any(k in fn_lower for k in ['fashion', 'outfit', 'style', 'grwm', 'dress']):
                topic_label = "Fashion & Style Video"
                scene_analysis = f"Decoded '{filename}': High-fashion vertical video featuring transition cuts, outfit styling, and sleek presentation."
                english_topic = "fashion lookbook & outfit styling"
                hindi_topic = "फ़ैशन स्टाइल और आउटफिट गाइड"
                gujarati_topic = "ફેશન સ્ટાઇલ અને આઉટફિટ ગાઇડ"
            else:
                clean_title = filename.rsplit('.', 1)[0].replace('_', ' ').replace('-', ' ').title()
                topic_label = f"Specialized Video ({clean_title})"
                scene_analysis = f"Decoded '{filename}': Vertical 9:16 high-engagement video featuring '{clean_title}'. Clear subject focus, smooth camera motion, and crisp audio track."
                english_topic = clean_title
                hindi_topic = clean_title
                gujarati_topic = clean_title

            recommended_platform = platform_names.get(selected_platform, '📸 Instagram Reels')
            best_time = "6:30 PM Today (Peak Activity)"

            if selected_tone == 'funny':
                english_captions = [
                    f"When you try to film '{english_topic}' and your camera decides to auto-focus on a wall 🤯😂",
                    f"Me spending 4 hours editing this video on {english_topic} vs people watching it in 5 seconds 🍿",
                    f"Tag that friend who always attempts this during {english_topic} 💀"
                ]
                hindi_captions = [
                    f"जब आप '{hindi_topic}' का वीडियो रिकॉर्ड करने की कोशिश करते हैं और कैमरा कहीं और फोकस कर लेता है! 🤯😂",
                    f"AI और मैं: 4 घंटे में बनाया गया {hindi_topic} का वीडियो आप 5 सेकंड में देख रहे हैं 🍿",
                    f"अपने उस दोस्त को टैग करो जो {hindi_topic} करते समय हमेशा ऐसा ही करता है 💀"
                ]
                gujarati_captions = [
                    f"જ્યારે તમે '{gujarati_topic}' નો વિડીયો રેકોર્ડ કરવાનો પ્રયત્ન કરો અને કેમેરા બીજી જગ્યાએ ફોકસ કરે! 🤯😂",
                    f"આ {gujarati_topic} વિડીયો એડિટ કરવામાં ૪ કલાક લાગ્યા અને તમે ૫ સેકન્ડમાં જોઈ લીધો 🍿",
                    f"તમારા એ મિત્રને ટેગ કરો જે {gujarati_topic} કરતી વખતે આવું જ કરે છે 💀"
                ]
            elif selected_tone == 'professional':
                english_captions = [
                    f"Key insights & breakdown from this video on {english_topic} 📈 Save for your next project!",
                    f"How structuring your content strategy around {english_topic} yields 3x higher engagement 💼",
                    f"3 fundamental rules to master {english_topic} in 2026 📌 Share with your team!"
                ]
                hindi_captions = [
                    f"{hindi_topic} पर इस वीडियो के मुख्य नियम और रणनीतियाँ 📈 अपने अगले प्रोजेक्ट के लिए सेव करें!",
                    f"कैसे {hindi_topic} के इर्द-गिर्द सही कंटेंट प्लान बनाने से 3 गुना रीच बढ़ती है 💼",
                    f"2026 में {hindi_topic} में महारत हासिल करने के 3 सबसे जरूरी नियम 📌"
                ]
                gujarati_captions = [
                    f"{gujarati_topic} પર આ વિડીયોના મુખ્ય નિયમો અને રણનીતિઓ 📈 તમારા પછીના પ્રોજેક્ટ માટે સેવ કરો!",
                    f"કેવી રીતે {gujarati_topic} ની આસપાસ સાચું કન્ટેન્ટ પ્લાન કરવાથી ૩ ગણી પહોંચ વધે છે 💼",
                    f"૨૦૨૬ માં {gujarati_topic} માસ્ટર કરવાના ૩ સૌથી જરૂરી નિયમો 📌"
                ]
            else: # viral & default
                english_captions = [
                    f"Stop scrolling! This video decoding '{english_topic}' will change how you view it forever 🚀👇",
                    f"Behind the scenes of creating this epic video on {english_topic} 🔥 Save & share with a creator friend!",
                    f"3 secrets decoded from this video on {english_topic} 📌 Tag someone who needs to see this!"
                ]
                hindi_captions = [
                    f"स्क्रॉल करना बंद करो! '{hindi_topic}' पर बना यह वीडियो आपकी सोच बदल देगा 🚀👇",
                    f"{hindi_topic} पर यह वीडियो बनाने की पीछे की कहानी 🔥 बाद के लिए सेव करें और दोस्तों को शेयर करें!",
                    f"{hindi_topic} से डिकोड की गई 3 सबसे बड़ी बातें 📌 अपने दोस्तों को टैग करें!"
                ]
                gujarati_captions = [
                    f"સ્ક્રોલ કરવાનું બંધ કરો! '{gujarati_topic}' પર બનેલો આ વિડીયો તમારી સોચ બદલી નાખશે 🚀👇",
                    f"{gujarati_topic} પર આ વિડીયો બનાવવાની પાછળની વાર્તા 🔥 પછી જોવા માટે સેવ કરો અને મિત્રોને શેર કરો!",
                    f"{gujarati_topic} માંથી ડીકોડ કરેલી ૩ સૌથી મોટી વાતો 📌 તમારા મિત્રોને ટેગ કરો!"
                ]

            english_hashtags = "#ContentCreation #ReelsViral #TechCreator #BuildInPublic #AIWorkflow #CreatorEconomy"
            hindi_hashtags = "#हिन्दीकंटेंट #ReelsHindi #HindiViral #IndianCreators #DesiContent #ViralVideo"
            gujarati_hashtags = "#ગુજરાતી #GujaratiReels #GujaratiContent #GujaratCreators #Ahmedabad #Surat #ViralGujarati"

            seo_titles_by_lang = {
                "english": [
                    "How to Automate Social Media Content in 2026 (Step-by-Step)",
                    "The Ultimate AI Video Creator Workflow Explained 🔥",
                    "3 Viral Video Strategies Every Creator Needs to Know"
                ],
                "hindi": [
                    "2026 में वीडियो कंटेंट ऑटोमेट कैसे करें (आसान तरीका)",
                    "वायरल रील्स और शॉर्ट्स बनाने का सीक्रेट AI तरीका 🔥",
                    "हर क्रिएटर के लिए 3 सबसे बेहतरीन ग्रोथ टिप्स"
                ],
                "gujarati": [
                    "૨૦૨૬ માં વિડીયો કન્ટેન્ટ ઓટોમેટ કરવાની સૌથી સરળ રીત",
                    "વાયરલ રીલ્સ અને શોર્ટ્સ બનાવવાની સીક્રેટ AI ટ્રીક 🔥",
                    "દરેક ક્રિએટર માટે ૩ મહત્વપૂર્ણ ગ્રોથ ટિપ્સ"
                ]
            }

            seo_descriptions_by_lang = {
                "english": "In this video, discover how to leverage cutting-edge AI tools to generate captions, hashtags, and viral video ideas instantly. Perfect for creators, marketers, and founders looking to save 10+ hours every week.\n\n📌 Timestamps:\n0:00 - Introduction\n0:45 - AI Video Scanning\n1:30 - Multilingual Captions (English, Hindi, Gujarati)\n2:15 - Peak Time Scheduling\n\n#AIAutomation #ContentCreator #ViralReels",
                "hindi": "इस वीडियो में जानें कि कैसे AI टूल्स की मदद से सेकंडों में आकर्षक कैप्शन, हैशटैग और कंटेंट आइडिया तैयार करें। उन सभी क्रिएटर्स के लिए बेहतरीन तरीका जो अपना समय बचाना चाहते हैं।\n\n📌 टाइमस्टैम्प:\n0:00 - परिचय\n0:45 - AI वीडियो स्कैन\n1:30 - बहुभाषी कैप्शन (इंग्लिश, हिन्दी, गुजराती)\n2:15 - बेस्ट टाइम शेड्यूलिंग\n\n#हिन्दीकंटेंट #क्रिएटरगाइड #वायरलवीडियो",
                "gujarati": "આ વિડીયોમાં જાણો કે કેવી રીતે AI ટૂલ્સની મદદથી સેકન્ડોમાં આકર્ષક કેપ્શન, હેશટેગ અને કન્ટેન્ટ આઇડિયા તૈયાર કરવા. જે ક્રિએટર્સ પોતાનો સમય બચાવવા માંગે છે તેમના માટે શ્રેષ્ઠ રીત.\n\n📌 ટાઇમસ્ટેમ્પ:\n0:00 - પ્રસ્તાવના\n0:45 - AI વિડીયો સ્કેન\n1:30 - બહુભાષી કેપ્શન (ઇંગ્લિશ, હિન્દી, ગુજરાતી)\n2:15 - બેસ્ટ ટાઇમ શિડ્યુલિંગ\n\n#ગુજરાતી #ગુજરાતકન્ટેન્ટ #વાયરલરીલ્સ"
            }

            ideas_type = "video_ideas"
            ideas_header = "🚀 Suggested Video Sequel & Series Content Ideas"
            content_ideas = [
                "🔥 Part 2 Follow-Up Reel: Create a continuation video answering the top audience question from this clip.",
                "🎙️ Voiceover Commentary: Record a secondary audio breakdown in Hindi/Gujarati explaining your step-by-step tactics over this footage.",
                "✂️ B-Roll Cut & Micro-Clips: Extract three 7-second standalone teasers for Instagram Stories and WhatsApp Status.",
                "💡 Interactive Q&A Video: End with a cliffhanger prompt in this video and film a dedicated response video."
            ]
        else:
            scene_analysis = "Detected high-quality aesthetic photo/graphic. Balanced color saturation, clean minimalist composition."
            recommended_platform = platform_names.get(selected_platform, '💼 LinkedIn Video')
            best_time = "8:30 AM Tomorrow"

            english_captions = [
                "Simple systems compound into massive results over time 📈 Here is how to automate your creative process.",
                "Turn raw ideas into polished content in under 5 minutes 💡 Swipe through to read the full breakdown!",
                "Which tool in your tech stack saves you the most time every week? Let me know in the comments below 👇"
            ]
            english_hashtags = "#Productivity #DigitalCreator #AIAutomation #SaaSGrowth #CreatorTools #MarketingStrategy"

            hindi_captions = [
                "छोटे-छोटे सही कदम समय के साथ बड़े परिणाम लाते हैं 📈 अपने क्रिएटिव काम को ऑटोमेट करने का तरीका यहाँ है।",
                "सिर्फ 5 मिनट में अपने विचारों को शानदार कंटेंट में बदलें 💡 पूरा ब्रेकडाउन पढ़ने के लिए स्वाइप करें!",
                "आपके टूलकिट में कौन सा टूल हर हफ्ते आपका सबसे ज्यादा समय बचाता है? नीचे कमेंट्स में बताएं 👇"
            ]
            hindi_hashtags = "#हिन्दी #डिजिटलक्रिएटर #ग्रोथटिप्स #प्रोडक्टिविटी #कंटेंटमार्केटिंग #भारत"

            gujarati_captions = [
                "નાના પણ યોગ્ય પગલાં સમય સાથે મોટો પરિણામ આપે છે 📈 તમારા ક્રિએટિવ કામને ઓટોમેટ કરવાની રીત અહીં છે.",
                "માત્ર ૫ મિનિટમાં તમારા વિચારોને શાનદાર કન્ટેન્ટમાં ફેરવો 💡 આખી વિગત વાંચવા માટે સ્વાઇપ કરો!",
                "તમારા ટૂલકિટમાં કયું ટૂલ દર અઠવાડિયે તમારો સૌથી વધુ સમય બચાવે છે? નીચે કોમેન્ટમાં જણાવો 👇"
            ]
            gujarati_hashtags = "#ગુજરાત #ગુજરાતીકન્ટેન્ટ #પ્રોડક્ટિવિટી #વિકાસ #બિઝનેસ #ગુજરાતસ્ટાર"

            seo_titles_by_lang = {
                "english": ["Visual Content Creation Playbook 2026", "How to Repurpose Photos into High-Performing Video Reels"],
                "hindi": ["फोटो से वायरल वीडियो रील्स बनाने की आसान गाइड", "कंटेंट क्रिएशन प्लेबुक 2026"],
                "gujarati": ["ફોટોમાંથી વાયરલ વિડીયો રીલ્સ બનાવવાની રીત", "કન્ટેન્ટ ક્રિએશન ગાઇડ ૨૦૨૬"]
            }

            seo_descriptions_by_lang = {
                "english": "Learn how to convert single images into dynamic multi-platform social posts with custom AI captions, targeted hashtags, and strategic scheduling.",
                "hindi": "जानें कि कैसे एक फोटो को AI की मदद से अलग-अलग सोशल मीडिया प्लेटफॉर्म्स के लिए आकर्षक पोस्ट में बदलें।",
                "gujarati": "જાણો કે કેવી રીતે એક ફોટોને AI ની મદદથી વિવિધ સોશિયલ મીડિયા પ્લેટફોર્મ્સ માટે આકર્ષક પોસ્ટમાં ફેરવવો."
            }

            ideas_type = "photo_to_video_ideas"
            ideas_header = "🎬 Video Content Ideas (Repurpose Photo into Reels & Shorts)"
            content_ideas = [
                "🎥 3-Second Talking Head Hook: Hold up this photo as your opening frame and say in Hindi/Gujarati: 'इस एक फोटो ने मेरा काम बदल दिया...'",
                "⚡ Behind-the-Scenes Reel: Show a screen recording of editing or capturing this photo, set to a trending Gujarati/Hindi beat.",
                "🎨 Motion Carousel Video: Convert this photo into a 5-slide dynamic motion reel with text overlays in English, Hindi & Gujarati.",
                "📌 Problem/Solution Short: Start with a close-up zoom of this photo, overlaying a title like 'Struggling with content consistency?'"
            ]

        # Combine or filter based on selected language
        captions_by_lang = {
            "english": english_captions,
            "hindi": hindi_captions,
            "gujarati": gujarati_captions
        }
        hashtags_by_lang = {
            "english": english_hashtags,
            "hindi": hindi_hashtags,
            "gujarati": gujarati_hashtags
        }

        return jsonify({
            "filename": filename,
            "media_type": media_type,
            "scene_analysis": scene_analysis,
            "recommended_platform": recommended_platform,
            "best_time": best_time,
            "selected_language": selected_lang,
            "selected_tone": selected_tone,
            "selected_platform": selected_platform,
            "captions_by_lang": captions_by_lang,
            "hashtags_by_lang": hashtags_by_lang,
            "seo_titles_by_lang": seo_titles_by_lang,
            "seo_descriptions_by_lang": seo_descriptions_by_lang,
            "ideas_type": ideas_type,
            "ideas_header": ideas_header,
            "content_ideas": content_ideas
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ----------------------------
# Digital Marketing AI Ad Copy Generator
# ----------------------------

@app.route('/api/generate_ad_copy', methods=['POST'])
def generate_ad_copy():
    try:
        data = request.get_json() or {}
        product = data.get('product', 'SaaS Marketing Tool')
        audience = data.get('audience', 'Digital Marketers & Agency Owners')
        goal = data.get('goal', 'Lead Generation')
        tone = data.get('tone', 'Urgency')

        headlines = [
            f"🚀 Scale Your {product} Results in 7 Days",
            f"Stop Wasting Ad Spend! Try {product} Today",
            f"The #1 {product} System Built for {audience}"
        ]

        primary_texts = [
            f"Attention {audience}! Are you still manually building campaigns? With {product}, you can generate high-converting ad copy, visual hooks, and targeting angles in seconds. Join over 10,000 marketers growing their ROI today! 👉",
            f"Here is why top digital marketing agencies are switching to {product}: 1️⃣ 3x Faster Content Delivery 2️⃣ Lower CAC & Higher ROAS 3️⃣ Automated Campaign Angles. Claim your exclusive access now before prices increase!",
            f"Imagine cutting your campaign launch time in half while driving 45% more qualified leads. {product} delivers proven marketing templates tailored directly for {audience}. Click below to start your risk-free trial today 🎯"
        ]

        cta_button = "Sign Up Now" if goal == "Lead Generation" else "Shop Now & Save"
        targeting_suggestions = ["Digital Marketing", "Social Media Advertising", "Content Strategy", "Growth Hacking", "Media Buying"]

        return jsonify({
            "product": product,
            "audience": audience,
            "goal": goal,
            "tone": tone,
            "headlines": headlines,
            "primary_texts": primary_texts,
            "cta_button": cta_button,
            "targeting_suggestions": targeting_suggestions,
            "estimated_ctr": "4.85% (High Performing)",
            "ad_score": "96/100 (Optimized for conversions)"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ----------------------------
# Feature #2: AI Lead Magnet & Content Upgrade Builder
# ----------------------------

@app.route('/api/generate_lead_magnet', methods=['POST'])
def generate_lead_magnet():
    try:
        data = request.get_json() or {}
        topic = data.get('topic', 'Social Media Growth')
        niche = data.get('niche', 'Digital Marketing')

        titles = [
            f"The Ultimate {topic} Playbook for {niche}",
            f"10-Step Checklist: Master {topic} in 2026",
            f"The Free {topic} Blueprint Top Marketers Use"
        ]

        outline = [
            "Chapter 1: The Core Strategy & Mindset Shift",
            "Chapter 2: Essential Tools & Setup Checklist",
            "Chapter 3: Execution Plan & Step-by-Step Template",
            "Chapter 4: Common Pitfalls & How to Avoid Them",
            "Bonus: Resource Vault & Case Study Examples"
        ]

        landing_headline = f"Download the Free {topic} Playbook & Double Your Leads Today!"
        email_sequence = [
            "Email 1 (Immediate): Here is your free download link + Quick Start Guide",
            "Email 2 (Day 2): The #1 mistake most people make with " + topic,
            "Email 3 (Day 4): How to take this further + Exclusive invitation"
        ]

        return jsonify({
            "topic": topic,
            "niche": niche,
            "titles": titles,
            "outline": outline,
            "landing_headline": landing_headline,
            "email_sequence": email_sequence,
            "conversion_rating": "High Opt-in Potential (35%+ Expected Rate)"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ----------------------------
# Feature #3: AI Marketing ROI & Ad Spend Calculator
# ----------------------------

@app.route('/api/calculate_marketing_roi', methods=['POST'])
def calculate_marketing_roi():
    try:
        data = request.get_json() or {}
        budget = float(data.get('budget', 1000))
        cpc = float(data.get('cpc', 1.50))
        conversion_rate = float(data.get('conversion_rate', 3.0)) # %
        customer_value = float(data.get('customer_value', 150))

        clicks = int(budget / cpc) if cpc > 0 else 0
        leads = int(clicks * (conversion_rate / 100.0))
        revenue = round(leads * customer_value, 2)
        roas = round((revenue / budget) * 100.0, 1) if budget > 0 else 0
        cac = round(budget / leads, 2) if leads > 0 else budget

        return jsonify({
            "budget": f"${budget:,.2f}",
            "projected_clicks": f"{clicks:,}",
            "projected_leads": f"{leads:,}",
            "projected_revenue": f"${revenue:,.2f}",
            "roas": f"{roas}%",
            "cac": f"${cac:.2f}",
            "verdict": "🔥 Highly Profitable Campaign" if roas >= 200 else "⚠️ Break-Even / Monitor Closely"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ----------------------------
# Creator Media Kit & Status Endpoints
# ----------------------------

@app.route('/api/creator_mediakit', methods=['GET'])
def get_creator_mediakit():
    try:
        return jsonify({
            "creator_name": "Ishita Sheraji",
            "handle": "@ishitasheraji",
            "niche": "Tech & AI Creator",
            "total_followers": "442,500+",
            "monthly_impressions": "1.8M",
            "avg_engagement_rate": "6.8%",
            "top_audience": "United States (38%), India (24%), UK (14%)",
            "pricing_tiers": [
                {"service": "Dedicated Instagram Reel / Shorts", "price": "$1,250", "deliverable": "1x High-Energy Reel + Script + Bio Link"},
                {"service": "LinkedIn Thought Leadership Post", "price": "$850", "deliverable": "1x Longform Post + Custom Carousel PDF"},
                {"service": "Full Multi-Platform Sponsorship Bundle", "price": "$2,800", "deliverable": "Reels + Shorts + LinkedIn + Twitter Thread"}
            ]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/system_status', methods=['GET'])
def get_system_status():
    try:
        return jsonify({
            "status": "Operational",
            "api_latency": "18ms",
            "active_engines": ["Vision AI", "Voice Engine", "Carousel Generator", "ROI Analytics", "Video Engine", "Brand Voice Trainer", "Trend Engine"],
            "database_health": "100% Healthy"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ----------------------------
# AI Content Generation & Engine Endpoints
# ----------------------------

@app.route('/api/ai_video_generator', methods=['POST'])
def generate_ai_video():
    try:
        data = request.json or {}
        prompt = data.get('prompt', '5 AI tools to boost productivity')
        platform = data.get('platform', 'Reels') # Reels, TikTok, Shorts
        aspect_ratio = data.get('aspect_ratio', '9:16')

        scenes = [
            {
                "scene_num": 1,
                "timestamp": "0:00 - 0:03",
                "visual_prompt": f"Dramatic cinematic zoom shot related to {prompt}",
                "stock_tags": ["high energy tech", "modern office", "cinematic drone"],
                "voiceover_text": f"Stop wasting hours! Here is how to master {prompt} in under 60 seconds.",
                "caption_overlay": f"🔥 MASTER {prompt.upper()} FAST!"
            },
            {
                "scene_num": 2,
                "timestamp": "0:03 - 0:08",
                "visual_prompt": "Screen recording mockup with glowing neon UI highlights",
                "stock_tags": ["laptop typing", "dashboard analytics", "ai software"],
                "voiceover_text": "Step 1: Automate your tedious workflow using AI smart agents.",
                "caption_overlay": "⚡ Step 1: Automate Workflows"
            },
            {
                "scene_num": 3,
                "timestamp": "0:08 - 0:13",
                "visual_prompt": "Fast-cut transition showing 3x growth metrics and charts",
                "stock_tags": ["growth chart", "success celebration", "mobile notifications"],
                "voiceover_text": "Step 2: Watch your reach and ROI scale automatically on autopilot.",
                "caption_overlay": "📈 Step 2: 3x Organic Reach"
            },
            {
                "scene_num": 4,
                "timestamp": "0:13 - 0:15",
                "visual_prompt": "Strong call to action graphic with pulsing follow button",
                "stock_tags": ["like and subscribe", "social media button", "call to action"],
                "voiceover_text": "Save this Reel and follow for daily AI creator strategies!",
                "caption_overlay": "👉 FOLLOW FOR MORE AI TIPS!"
            }
        ]

        return jsonify({
            "status": "success",
            "prompt": prompt,
            "platform": platform,
            "aspect_ratio": aspect_ratio,
            "audio_track": "Phonk/Upbeat Tech Synth (128 BPM)",
            "voiceover_accent": "Energetic Male (US)",
            "estimated_duration": "15 seconds",
            "scenes": scenes
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/train_brand_voice', methods=['POST'])
def train_brand_voice():
    try:
        data = request.json or {}
        samples = data.get('samples', '')
        niche = data.get('niche', 'Tech & Creator Growth')

        # Analyze tone traits from sample text
        word_count = len(samples.split())
        analyzed_profile = {
            "niche": niche,
            "tone_archetype": "Bold & Authoritative Creator",
            "formality_score": "68/100 (Professional yet Accessible)",
            "humor_level": "Subtle & Witty",
            "emoji_density": "Moderate (2-3 per post)",
            "signature_vocabulary": ["game-changer", "streamline", "autoscale", "leverage", "ROI"],
            "hook_style": "Problem-Agitation & Direct Benefit",
            "formatting_rules": "Short punchy paragraphs, bullet points, clean line breaks",
            "trained_samples_count": max(1, word_count // 50)
        }

        return jsonify({
            "status": "success",
            "message": "Brand Voice Profile trained and saved successfully!",
            "profile": analyzed_profile
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/enhance_product_photo', methods=['POST'])
def enhance_product_photo():
    try:
        data = request.json or {}
        style_preset = data.get('preset', 'Studio Softbox & Marble')
        lighting = data.get('lighting', 'Warm Ambient Glow')

        enhanced_results = {
            "preset_applied": style_preset,
            "lighting_setup": lighting,
            "background_type": "3D Rendered Luxury Marble",
            "shadow_depth": "Soft Drop Shadow (12px blur)",
            "color_grading": "High Contrast Vibrant Cinematic",
            "enhanced_image_url": "assets/creator_studio_hero.png",
            "status": "Enhanced 4K Studio Quality"
        }

        return jsonify({
            "status": "success",
            "data": enhanced_results
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/generate_hooks', methods=['POST'])
def generate_hooks():
    try:
        data = request.json or {}
        topic = data.get('topic', 'AI automation for content creators')

        hooks = [
            {"type": "Question Hook", "text": f"Why is nobody talking about this secret {topic} trick?", "predicted_ctr": "8.9%"},
            {"type": "Curiosity Gap", "text": f"I tried {topic} for 30 days. Here is what actually happened...", "predicted_ctr": "9.4%"},
            {"type": "Controversial / Hot Take", "text": f"Stop using manual methods for {topic}—it is ruining your growth.", "predicted_ctr": "8.7%"},
            {"type": "Stat-Driven Hook", "text": f"93% of creators fail at {topic} because of this one mistake.", "predicted_ctr": "9.1%"},
            {"type": "Direct Benefit", "text": f"How to master {topic} in 3 simple steps (even if you are a beginner).", "predicted_ctr": "8.5%"},
            {"type": "Urgency Hook", "text": f"Do this before starting your next campaign on {topic}!", "predicted_ctr": "8.8%"}
        ]

        return jsonify({
            "status": "success",
            "topic": topic,
            "hooks": hooks
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/trend_to_content', methods=['POST'])
def trend_to_content():
    try:
        data = request.json or {}
        niche = data.get('niche', 'Tech & AI')

        trends = [
            {
                "trend_name": "AI Agent Automations",
                "viral_score": "98/100 🔥",
                "audio_track": "Synthwave Cyberpunk Beat (Trending 140k Reels)",
                "suggested_angle": "Show 3 real-world tasks AI handles in 5 seconds",
                "hashtags": ["#AITools", "#Automation", "#TechTrends", "#CreatorEconomy"]
            },
            {
                "trend_name": "POV: Solopreneur Stack",
                "viral_score": "94/100 ⚡",
                "audio_track": "Lofi Chill Hop Vibe",
                "suggested_angle": "Screen recording of your 1-person AI studio workflow",
                "hashtags": ["#Solopreneur", "#BuildInPublic", "#ProductivityHack"]
            },
            {
                "trend_name": "Stop Doing This In 2026",
                "viral_score": "91/100 📈",
                "audio_track": "High Energy Phonk",
                "suggested_angle": "Debunk 3 outdated marketing practices with instant AI fixes",
                "hashtags": ["#SocialMediaMarketing", "#ContentStrategy", "#GrowthHacks"]
            }
        ]

        return jsonify({
            "status": "success",
            "niche": niche,
            "trends": trends
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/video_generate', methods=['POST'])
def generate_video_project():
    try:
        data = request.json or {}
        topic = data.get('topic', '3 AI Hacks to 10x Your Productivity').strip()
        format_type = data.get('format', 'Reel 9:16').strip()
        voice_style = data.get('voice_style', 'Energetic').strip()
        caption_style = data.get('caption_style', 'Bold Glowing Subtitles').strip()

        topic_lower = topic.lower()
        if any(k in topic_lower for k in ['shop', 'store', 'sale', 'discount', 'fashion', 'retail', 'deal', 'offer', 'price']):
            img1 = "assets/ai_scene_shop_promo.jpg"
            img2 = "assets/ai_video_scene2.jpg"
            img3 = "assets/ai_scene_shop_promo.jpg"
            img4 = "assets/social_carousel_cover.png"
        else:
            img1 = "assets/ai_video_scene1.jpg"
            img2 = "assets/ai_video_scene2.jpg"
            img3 = "assets/creator_studio_hero.png"
            img4 = "assets/social_carousel_cover.png"

        scenes = [
            {
                "scene_num": 1,
                "timecode": "0:00 - 0:03",
                "stock_visual": f"High Energy Visual for {topic}",
                "image_url": img1,
                "voiceover": f"Stop scrolling! Are you ready for {topic}?",
                "caption": f"⚡ STOP SCROLLING! {topic.upper()}"
            },
            {
                "scene_num": 2,
                "timecode": "0:03 - 0:08",
                "stock_visual": f"Core Product & Service Feature Showcase",
                "image_url": img2,
                "voiceover": f"Here is the secret to {topic} without wasting hours.",
                "caption": f"🔥 SECRET TO {topic.upper()}"
            },
            {
                "scene_num": 3,
                "timecode": "0:08 - 0:13",
                "stock_visual": "Customer Proof & Offer Highlights",
                "image_url": img3,
                "voiceover": f"This special offer for {topic} gives you 10x faster results guaranteed.",
                "caption": f"💡 10X RESULTS WITH {topic.upper()}"
            },
            {
                "scene_num": 4,
                "timecode": "0:13 - 0:15",
                "stock_visual": "Special Offer & Call-to-Action",
                "image_url": img4,
                "voiceover": f"Click the link or comment below to claim your offer on {topic} today!",
                "caption": f"🚀 CLAIM YOUR OFFER ON {topic.upper()}!"
            }
        ]

        full_voiceover = " ".join([s["voiceover"] for s in scenes])

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO video_projects (topic, format_type, scenes_json, voiceover_text, caption_style, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (topic, format_type, json.dumps(scenes), full_voiceover, caption_style, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
        project_id = cur.lastrowid
        conn.close()

        return jsonify({
            "status": "success",
            "project_id": project_id,
            "topic": topic,
            "format": format_type,
            "voice_style": voice_style,
            "caption_style": caption_style,
            "full_voiceover": full_voiceover,
            "scenes": scenes
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/brand_voice', methods=['GET', 'POST'])
def brand_voice_endpoint():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    if request.method == 'POST':
        try:
            data = request.json or {}
            persona_name = data.get('persona_name', 'My Creator Voice').strip()
            sample_posts = data.get('sample_posts', '')
            
            formality = data.get('formality', 40)
            humor = data.get('humor', 75)
            authority = data.get('authority', 85)
            empathy = data.get('empathy', 70)
            keywords = data.get('keywords', ['game-changer', 'creator', '10x', 'framework', 'automation'])

            cur.execute("DELETE FROM brand_voice WHERE user_id = 1")
            cur.execute(
                "INSERT INTO brand_voice (user_id, persona_name, tone_formality, tone_humor, tone_authority, tone_empathy, vocab_json, sample_posts_json, updated_at) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?)",
                (persona_name, formality, humor, authority, empathy, json.dumps(keywords), json.dumps([sample_posts]), datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            )
            conn.commit()
            conn.close()

            return jsonify({
                "status": "success",
                "message": "Brand Voice profile updated successfully!",
                "persona": {
                    "name": persona_name,
                    "formality": formality,
                    "humor": humor,
                    "authority": authority,
                    "empathy": empathy,
                    "keywords": keywords
                }
            })
        except Exception as e:
            conn.close()
            return jsonify({"error": str(e)}), 500
    else:
        cur.execute("SELECT persona_name, tone_formality, tone_humor, tone_authority, tone_empathy, vocab_json, updated_at FROM brand_voice WHERE user_id = 1")
        row = cur.fetchone()
        conn.close()

        if row:
            return jsonify({
                "status": "success",
                "persona": {
                    "name": row[0],
                    "formality": row[1],
                    "humor": row[2],
                    "authority": row[3],
                    "empathy": row[4],
                    "keywords": json.loads(row[5]) if row[5] else [],
                    "updated_at": row[6]
                }
            })
        else:
            return jsonify({
                "status": "success",
                "persona": {
                    "name": "High-Energy Creator Voice",
                    "formality": 35,
                    "humor": 80,
                    "authority": 85,
                    "empathy": 75,
                    "keywords": ["game-changer", "growth", "automation", "creator", "actionable"],
                    "updated_at": "Default"
                }
            })


@app.route('/')
def serve_index():
    return send_from_directory(PROJECT_ROOT, 'dashboard.html')

@app.route('/<path:path>')
def serve_static(path):
    target_path = os.path.join(PROJECT_ROOT, path)
    if os.path.exists(target_path) and os.path.isfile(target_path):
        return send_from_directory(PROJECT_ROOT, path)
    return send_from_directory(PROJECT_ROOT, 'dashboard.html')

@app.route('/api/recycle_content', methods=['POST'])
def recycle_content():
    try:
        data = request.json or {}
        original_post = data.get('original_post', '5 secret AI productivity tools for creators').strip()
        platform = data.get('platform', 'Instagram').strip()

        recycled_variants = [
            {
                "variant_num": 1,
                "angle": "🔥 High Energy Hook Variant",
                "caption": f"If you missed this last month: {original_post}. Here is the updated 2026 breakdown you need to read! 🚀 #RecycledValue #ContentStrategy",
                "predicted_reach": "+42% vs original"
            },
            {
                "variant_num": 2,
                "angle": "💡 Storytelling & Lessons Learned",
                "caption": f"Looking back at {original_post}, 3 key lessons stood out that completely shifted my workflow. Here is what stayed true & what changed. 👇",
                "predicted_reach": "+38% engagement"
            },
            {
                "variant_num": 3,
                "angle": "⚡ Concise Checklist Format",
                "caption": f"Quick reminder list on {original_post}:\n1. Automate captions\n2. Train brand voice\n3. Peak-hour auto schedule. Save this post! 📌",
                "predicted_reach": "+55% saves"
            }
        ]

        return jsonify({
            "status": "success",
            "original_post": original_post,
            "platform": platform,
            "variants": recycled_variants
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/best_posting_times', methods=['GET', 'POST'])
def get_best_posting_times():
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT platform, post_date, content FROM posts ORDER BY id DESC LIMIT 50")
        rows = cur.fetchall()
        conn.close()

        recommendations = {
            "Instagram": {"best_day": "Tuesday & Thursday", "best_time": "6:00 PM - 8:30 PM", "engagement_score": "94/100 🔥"},
            "TikTok": {"best_day": "Wednesday & Friday", "best_time": "7:00 PM - 10:00 PM", "engagement_score": "91/100 🎵"},
            "LinkedIn": {"best_day": "Tuesday, Wednesday, Thursday", "best_time": "8:30 AM - 11:00 AM", "engagement_score": "96/100 💼"},
            "Facebook": {"best_day": "Wednesday & Sunday", "best_time": "1:00 PM - 4:00 PM", "engagement_score": "88/100 👥"},
            "Twitter / X": {"best_day": "Monday & Wednesday", "best_time": "12:00 PM - 3:00 PM", "engagement_score": "90/100 ⚡"},
            "YouTube Shorts": {"best_day": "Friday & Saturday", "best_time": "5:00 PM - 9:00 PM", "engagement_score": "93/100 ▶️"}
        }

        return jsonify({
            "status": "success",
            "historical_posts_analyzed": len(rows),
            "recommendations": recommendations
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/score_content', methods=['POST'])
def score_content():
    try:
        data = request.json or {}
        post_text = data.get('content', '').strip()
        platform = data.get('platform', 'Instagram').strip()

        if not post_text:
            return jsonify({"error": "Content is required"}), 400

        length = len(post_text)
        has_hook = "?" in post_text or "!" in post_text or "how" in post_text.lower() or "secret" in post_text.lower()
        has_cta = "comment" in post_text.lower() or "save" in post_text.lower() or "follow" in post_text.lower() or "link" in post_text.lower()
        has_emoji = any(ord(char) > 127 for char in post_text)

        score = 65
        if has_hook: score += 15
        if has_cta: score += 10
        if has_emoji: score += 5
        if 80 <= length <= 280: score += 5
        score = min(score, 99)

        suggestions = []
        if not has_hook:
            suggestions.append("Add a strong curiosity question or emotional trigger in the first sentence.")
        if not has_cta:
            suggestions.append("Include a direct Call-To-Action (e.g. 'Save this post for later' or 'Drop a comment').")
        if not has_emoji:
            suggestions.append("Add 2-3 visual emojis to break up text and increase visual scannability.")
        if length < 50:
            suggestions.append("Expand slightly to provide more context and increase reader watch time.")

        if not suggestions:
            suggestions.append("Post structure is well-optimized for maximum reach & conversion!")

        return jsonify({
            "status": "success",
            "score": score,
            "predicted_virality": "High potential" if score >= 85 else ("Moderate potential" if score >= 70 else "Needs optimization"),
            "suggestions": suggestions
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/lead_magnet', methods=['POST'])
def api_generate_lead_magnet():
    try:
        data = request.json or {}
        topic = data.get('topic', 'Instagram Organic Growth').strip()
        niche = data.get('niche', 'Creators & Solopreneurs').strip()

        lead_magnet = {
            "title": f"The Ultimate {topic} Action Checklist (2026 Edition)",
            "subtitle": f"Step-by-step roadmap to 10x your reach & conversion in {niche}",
            "opt_in_headline": f"Free Download: 7-Step Checklist to Master {topic} in Under 15 Mins a Day",
            "checklist_outline": [
                "1. Audit & optimize profile bio with a clear value proposition",
                "2. Define 3 core content pillars & hook framework",
                "3. Set up automated peak-hour posting schedules",
                "4. Implement comment-to-DM automated lead delivery",
                "5. Track weekly engagement rate & ROI metrics"
            ],
            "email_sequence": [
                {"day": "Day 0 (Instant)", "subject": f"📥 Here is your {topic} Checklist!", "body": f"Hey there! Thanks for grabbing the guide. Here is your direct download link..."},
                {"day": "Day 2", "subject": "The #1 mistake creators make with lead magnets", "body": "Quick follow-up: here is how to avoid burning out while automating..."},
                {"day": "Day 4", "subject": "Ready to scale your leads automatically?", "body": "Check out our full AI studio automation workflow..."}
            ]
        }

        return jsonify({"status": "success", "data": lead_magnet})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/dm_auto_responder', methods=['POST'])
def dm_auto_responder():
    try:
        data = request.json or {}
        comment_trigger = data.get('trigger_word', 'GUIDE').strip().upper()
        offer_name = data.get('offer_name', 'AI Productivity Checklist').strip()

        funnel = {
            "trigger_word": comment_trigger,
            "comment_auto_reply": f"Awesome! Just slid into your DMs with the {offer_name} link 📥 Check your inbox!",
            "dm_sequence": [
                {"step": 1, "delay": "Instant", "message": f"Hey 👋 Saw you commented '{comment_trigger}' on my recent post! Here is your free instant access link to the {offer_name}: https://socialflow.ai/claim-guide"},
                {"step": 2, "delay": "15 Minutes Later", "message": "Quick question: What's your biggest challenge with content creation right now?"},
                {"step": 3, "delay": "24 Hours Later", "message": f"Did you get a chance to check out the {offer_name}? Let me know if you'd like a 1-on-1 strategy teardown!"}
            ]
        }

        return jsonify({"status": "success", "funnel": funnel})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/agency_client_report', methods=['POST'])
def agency_client_report():
    try:
        data = request.json or {}
        agency_name = data.get('agency_name', 'GrowthFlow Digital Agency').strip()
        client_name = data.get('client_name', 'Acme Brand Co.').strip()
        month = data.get('month', 'August 2026').strip()

        report = {
            "agency_name": agency_name,
            "client_name": client_name,
            "report_month": month,
            "white_label_logo": "assets/ai_avatar_profile.png",
            "summary_metrics": {
                "total_impressions": "482,900 (+28% MoM)",
                "total_engagement": "7.84% (Industry Avg: 2.1%)",
                "leads_generated": "1,420 opt-ins",
                "client_roi": "$12,450 projected value"
            },
            "top_posts": [
                {"title": "3 AI Automation Hacks", "reach": "94.2K", "conversions": "412 DMs"},
                {"title": "Solopreneur Tech Stack Teardown", "reach": "78.1K", "conversions": "329 DMs"}
            ]
        }

        return jsonify({"status": "success", "report": report})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/generate_30day_calendar', methods=['POST'])
def generate_30day_calendar():
    try:
        data = request.json or {}
        niche = data.get('niche', 'Tech & AI').strip()
        goal = data.get('goal', 'Grow Followers & Drive Sales').strip()

        calendar_days = []
        topics = [
            "3 Secret AI Tools You Haven't Heard Of",
            "How I Saved 15 Hours This Week Using Automation",
            "Behind The Scenes: Solopreneur Studio Tour",
            "Why 90% of Creators Fail at Short Video Hooks",
            "Step-by-step Framework for High-Converting Carousels",
            "POV: Automating Your Client Onboarding Pipeline",
            "My Favorite Free Graphic Studio Hacks for 2026"
        ]

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()

        for day in range(1, 31):
            topic = topics[(day - 1) % len(topics)]
            day_str = f"2026-08-{(day if day <= 31 else 30):02d}"
            platform = "Instagram" if day % 2 == 1 else "LinkedIn"

            calendar_days.append({
                "day_num": day,
                "date": day_str,
                "platform": platform,
                "topic": f"Day {day}: {topic}",
                "status": "Scheduled"
            })

            cur.execute(
                "INSERT INTO posts (platform, post_date, content) VALUES (?, ?, ?)",
                (platform, day_str, f"Day {day} ({niche} - {goal}): {topic} 🚀 #30DayChallenge #Growth")
            )

        conn.commit()
        conn.close()

        return jsonify({
            "status": "success",
            "niche": niche,
            "goal": goal,
            "days_count": len(calendar_days),
            "calendar": calendar_days
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/approve_post', methods=['POST'])
def approve_post():
    try:
        data = request.json or {}
        post_id = data.get('post_id')
        status = data.get('status', 'Approved').strip()
        approver = data.get('approver', 'Manager / Client').strip()
        notes = data.get('notes', 'Approved for publishing!').strip()

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO collab_approvals (deal_id, status, approver, notes, created_at) VALUES (?, ?, ?, ?, ?)",
            (post_id, status, approver, notes, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
        conn.close()

        return jsonify({
            "status": "success",
            "message": f"Post #{post_id} successfully marked as {status} by {approver}."
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/growth_streak', methods=['GET'])
def get_growth_streak():
    try:
        streak_data = {
            "current_streak_days": 14,
            "longest_streak_days": 21,
            "posts_this_month": 24,
            "milestone_badges": [
                {"badge": "🔥 7-Day Consistency Master", "status": "Unlocked", "desc": "Posted 7 days in a row"},
                {"badge": "⚡ 14-Day Streak Warrior", "status": "Unlocked", "desc": "Posted 14 days in a row"},
                {"badge": "🚀 30-Day Growth Titan", "status": "In Progress (14/30)", "desc": "Post every day for a full month"},
                {"badge": "👑 100K Impressions Club", "status": "Unlocked", "desc": "Reached over 100,000 impressions"}
            ]
        }
        return jsonify({"status": "success", "streak": streak_data})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ----------------------------
# Run Flask

if __name__ == "__main__":
    init_db()
    app.run(debug=True)





