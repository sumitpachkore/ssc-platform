"""Database access: PostgreSQL (e.g. Neon) when DATABASE_URL is set, otherwise a local SQLite file.

All SQL in the app is written once, with `?` placeholders and portable syntax
(`on conflict ... do update/nothing`, `returning id`); this module adapts it to Postgres.
Use it as a context manager so the connection is committed and returned:

    with db() as c:
        row = c.one("select * from users where id=?", (uid,))
"""
import os, sqlite3, time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.getenv("DATA_DIR", ROOT / "data"))
DATA.mkdir(parents=True, exist_ok=True)
URL = os.getenv("DATABASE_URL", "").strip()
PG = URL.startswith(("postgres://", "postgresql://"))

# Each table: (name, [column definitions]). {PK} / {FLOAT} are filled in per database.
TABLES = [
    ("subjects", ["id {PK}", "grade text not null default '10'", "name_en text not null", "name_mr text"]),   # one class per subject
    ("chapters", ["id {PK}", "subject_id integer references subjects(id) on delete cascade", "number integer",
                  "title_en text", "title_mr text", "unique(subject_id, number)"]),
    ("topics", ["id {PK}", "chapter_id integer references chapters(id) on delete cascade", "ord integer",
                "title_en text", "title_mr text", "questions text default '[]'", "scenes text default '{}'",
                "unique(chapter_id, title_en)"]),
    ("lessons", ["id {PK}", "topic_id integer references topics(id) on delete cascade", "lang text",
                 "video text", "subs text", "note text", "audio text", "created {FLOAT}"]),
    ("students", ["id {PK}", "email text unique not null", "pw_hash text not null", "name text not null",
                  "school text not null", "grade text not null", "board text default 'Maharashtra SSC'",
                  "lang text default 'en'", "created {FLOAT}", "last_login {FLOAT}",
                  "disabled integer default 0", "token_version integer default 0"]),
    ("subs", ["id {PK}", "student_id integer references students(id) on delete cascade", "plan text",
              "valid_until {FLOAT}"]),
    ("orders", ["id text primary key", "student_id integer references students(id) on delete cascade",
                "plan text", "amount integer", "status text default 'pending'", "created {FLOAT}"]),
    ("progress", ["student_id integer references students(id) on delete cascade",
                  "topic_id integer references topics(id) on delete cascade", "watched {FLOAT} default 0",
                  "score integer", "updated {FLOAT}", "primary key(student_id, topic_id)"]),
    ("activity", ["student_id integer references students(id) on delete cascade", "day text",
                  "secs integer default 0", "primary key(student_id, day)"]),
    # Community: doubts are per class; answers come from students of that class or verified teachers
    ("doubts", ["id {PK}", "student_id integer references students(id) on delete cascade", "grade text not null",
                "subject_id integer references subjects(id) on delete set null", "title text not null", "body text",
                "best_answer integer", "created {FLOAT}"]),
    ("answers", ["id {PK}", "doubt_id integer references doubts(id) on delete cascade",
                 "student_id integer references students(id) on delete cascade", "body text not null", "created {FLOAT}"]),
    # Photos students attach to doubts and answers (re-encoded on upload, so no location or camera data is kept).
    # No foreign keys: a photo no doubt or answer uses any more is removed by sweep_photos in community.py.
    ("photos", ["name text primary key", "student_id integer", "created {FLOAT}"]),
    # Notifications: the in-app inbox (see notify.py); note_once makes each scheduled notification go out only once
    ("notes", ["id {PK}", "student_id integer references students(id) on delete cascade", "kind text", "title text",
               "body text", "url text", "read integer default 0", "created {FLOAT}"]),
    ("note_once", ["student_id integer", "k text", "created {FLOAT}", "primary key(student_id, k)"]),
    # sign-ins ended with "Sign out" (kept until they would have expired anyway)
    ("signed_out", ["j text primary key", "exp {FLOAT}"]),
    ("password_resets", ["token text primary key", "student_id integer references students(id) on delete cascade", "exp {FLOAT}"]),
    # a parent's consent (consent.py): how they agreed, when, from where; token = hash of the emailed link
    ("consents", ["id {PK}", "student_id integer references students(id) on delete cascade", "parent_name text", "relation text",
                  "contact text", "method text", "token text", "ip text", "created {FLOAT}", "approved {FLOAT}"]),
    ("announcements", ["id {PK}", "grade text", "title text", "body text", "url text", "sent integer", "created {FLOAT}"]),
    ("settings", ["k text primary key", "v text"]),   # small app-wide values: exam dates, push keys
    # Board-pattern tests: a chapter test (chapter_id set) or a full mock paper for a subject
    ("tests", ["id {PK}", "grade text not null", "subject_id integer references subjects(id) on delete cascade",
               "chapter_id integer references chapters(id) on delete cascade", "title_en text not null", "title_mr text",
               "minutes integer default 30", "questions text default '[]'", "free integer default 0",
               "published integer default 0", "created {FLOAT}"]),
    ("attempts", ["id {PK}", "test_id integer references tests(id) on delete cascade",
                  "student_id integer references students(id) on delete cascade", "answers text", "marks text",
                  "score {FLOAT}", "max_score {FLOAT}", "status text default 'open'", "started {FLOAT}", "finished {FLOAT}"]),
    ("papers", ["id {PK}", "grade text not null", "subject_id integer references subjects(id) on delete cascade",
                "year integer", "title_en text not null", "title_mr text", "file text", "solution text",
                "free integer default 0", "created {FLOAT}"]),
    ("card_progress", ["student_id integer references students(id) on delete cascade",
                       "topic_id integer references topics(id) on delete cascade", "card text",
                       "box integer default 0", "due {FLOAT}", "primary key(student_id, topic_id, card)"]),
    ("push_subs", ["id {PK}", "student_id integer references students(id) on delete cascade",
                   "endpoint text unique not null", "p256dh text", "auth text", "created {FLOAT}"]),
]
# Tables from the earlier email-code version (SQLite only); dropped once so the new schema can be created.
OLD_TABLES = ["user_progress", "activity", "subs", "orders", "otps", "progress", "users"]


class Conn:
    def __init__(self, raw):
        self.raw = raw

    def _sql(self, sql):
        return sql.replace("?", "%s") if PG else sql

    def run(self, sql, params=()):
        cur = self.raw.cursor()
        cur.execute(self._sql(sql), tuple(params))
        return cur

    def one(self, sql, params=()):
        r = self.run(sql, params).fetchone()
        return dict(r) if r is not None else None

    def all(self, sql, params=()):
        return [dict(r) for r in self.run(sql, params).fetchall()]

    def val(self, sql, params=()):
        r = self.one(sql, params)
        return next(iter(r.values())) if r else None


if PG:
    import psycopg
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool
    # Neon closes idle connections when it scales to zero: check each one before use.
    _pool = ConnectionPool(URL, min_size=0, max_size=int(os.getenv("DB_POOL_SIZE", "5")), open=True,
                           kwargs={"row_factory": dict_row, "autocommit": False, "prepare_threshold": None},
                           check=ConnectionPool.check_connection, timeout=30)

    @contextmanager
    def db():
        with _pool.connection() as raw:   # commits on success, rolls back on error
            yield Conn(raw)
else:
    _FILE = DATA / "app.db"

    @contextmanager
    def db():
        raw = sqlite3.connect(_FILE, timeout=15)
        raw.row_factory = sqlite3.Row
        raw.execute("pragma foreign_keys=on")
        try:
            yield Conn(raw)
            raw.commit()
        except Exception:
            raw.rollback(); raise
        finally:
            raw.close()


def has_column(c, table: str, col: str) -> bool:
    if PG:
        return bool(c.one("select 1 x from information_schema.columns where table_name=? and column_name=?", (table, col)))
    return col in [r["name"] for r in c.all(f"pragma table_info({table})")]

def _class_per_subject(c):
    """Earlier versions had one shared set of subjects. Give each subject a class (existing ones are Std 10)
    and make subject names unique per class instead of globally."""
    if has_column(c, "subjects", "grade"): return
    if PG:
        c.run("alter table subjects add column grade text not null default '10'")
        c.run("alter table subjects drop constraint if exists subjects_name_en_key")
    else:  # SQLite can't drop a constraint: rebuild the table with foreign keys off so chapters are kept
        c.raw.commit(); c.raw.execute("pragma foreign_keys=off")
        c.raw.executescript("""begin;
            create table subjects_new (id integer primary key, grade text not null default '10', name_en text not null, name_mr text);
            insert into subjects_new(id, grade, name_en, name_mr) select id, '10', name_en, name_mr from subjects;
            drop table subjects; alter table subjects_new rename to subjects; commit;""")
        c.raw.execute("pragma foreign_keys=on")

def init():
    """Create tables and bring older databases up to date."""
    pk = "bigserial primary key" if PG else "integer primary key"
    fl = "double precision" if PG else "real"
    with db() as c:
        if has_column(c, "subjects", "id"): _class_per_subject(c)
        if not PG:
            cols = [r["name"] for r in c.all("pragma table_info(users)")]
            if cols and "pw_hash" not in cols:
                for t in OLD_TABLES:
                    c.run(f"drop table if exists {t}")
        for name, cols in TABLES:
            body = ", ".join(col.replace("{PK}", pk).replace("{FLOAT}", fl) for col in cols)
            c.run(f"create table if not exists {name} ({body})")
        if not has_column(c, "students", "role"):   # 'student' or 'teacher' (verified by the admin)
            c.run("alter table students add column role text default 'student'")
        if not has_column(c, "lessons", "audio"):   # a voice recording laid over the shared video
            c.run("alter table lessons add column audio text")
        if not has_column(c, "topics", "cards"):   # flashcards: [{id, f: {en, mr}, b: {en, mr}}]
            c.run("alter table topics add column cards text default '[]'")
        for col, kind in (("ref_code", "text"), ("referred_by", "integer"), ("ref_paid", "integer default 0"),
                          ("remind", "integer default 1"), ("remind_hour", "integer default 19"), ("reminded", "text")):
            if not has_column(c, "students", col): c.run(f"alter table students add column {col} {kind}")
        for table, col, kind in (("doubts", "photo", "text"), ("answers", "photo", "text"),
                                 ("doubts", "ai_answer", "text"), ("doubts", "ai_at", fl), ("students", "notes_seen", fl),
                                 ("students", "consent_at", fl)):   # AI step-by-step solution
            if not has_column(c, table, col): c.run(f"alter table {table} add column {col} {kind}")
        if not has_column(c, "activity", "secs"):   # approximate study time per day
            c.run("alter table activity add column secs integer default 0")
        c.run("create unique index if not exists subjects_grade_name on subjects(grade, name_en)")
        c.run("create index if not exists doubts_grade on doubts(grade, created)")
        c.run("create index if not exists notes_student on notes(student_id, created)")
        c.run("create index if not exists answers_doubt on answers(doubt_id)")
        c.run("create index if not exists students_grade on students(grade)")
        c.run("create index if not exists students_school on students(lower(school))")
        c.run("create unique index if not exists students_ref on students(ref_code)")
        c.run("create index if not exists attempts_test on attempts(test_id, student_id)")
        c.run("create index if not exists tests_grade on tests(grade)")


def now() -> float:
    return time.time()
