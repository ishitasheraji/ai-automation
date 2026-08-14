from pathlib import Path

p = Path('backend/app.py')
text = p.read_text(encoding='utf-8')
old = 'sqlite3.connect("ai_social.db")'
new = 'sqlite3.connect(DB_PATH)'
text = text.replace(old, new)
p.write_text(text, encoding='utf-8')
print('rewrote-db-paths')
