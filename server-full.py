#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Children's Book Generator - Full Server
Leonardo + Fal.ai Face Swap + PDF + InstantID + LoRA + PuLID POC + Nano Banana

Version: v5.14  |  Last modified: 2026-12-10 11:20 (Israel time)  |  Claude
Changes in v5.14:
  - ✉️ Email delivery + persistent book links. Mobile users no longer have to
    stare at a 5-7 minute progress bar: they enter an email after picking a
    style, get a share URL they can bookmark immediately, and receive an email
    with the same link when the book is ready. Can close the tab in between.
  - 🔐 /book/<token> is a shareable URL with 24-hour TTL. The token IS the
    access - the email recipient can open it on any device without needing
    to enter the beta code.
  - 📧 SMTP via Gmail app password (env vars SMTP_USER, SMTP_PASSWORD,
    SMTP_FROM_NAME). If env vars are missing, emails are skipped with a
    "📧 WOULD SEND" log line - the app runs fine without them.
  - NEW endpoints:
      GET /book/<token>              -> shareable book page (or friendly 404)
      GET /api/get-saved-book/<id>   -> JSON of a saved book
  - Internal: new storage under /tmp/lilush_books/, lazy 24h cleanup.

Changes in v5.13:
  - 📖 Book length scaled up to match real children's book conventions.
    Micha's research: "פלוטו" and "הבית של יעל" are ~24 pages; our 8-page
    output felt like a brochure next to that. New page counts by age:
      0-2:  8  → 12 pages (board-book length)
      3-5:  8  → 20 pages (standard picture book)
      6-8:  8  → 24 pages (classic "פלוטו" length)
      9-12: 10 → 28 pages (early chapter book)
    Generation time goes from ~2 min to 3-7 min; cost from ~$0.27 to
    $0.40-$0.95 per book. The async polling from v5.7 handles the wait.
  - 🕒 Frontend: polling maxWaitMs raised from 5 to 15 min to cover the
    biggest case (28 pages × ~15s = ~7 min) with comfortable headroom.

Changes in v5.12:
  - 🎨 Back to all 4 visual styles in the preview carousel: pixar, realistic,
    disney, detailed. v5.11 had dropped 'realistic' - Micha wanted it back AND
    kept 'disney'. 'realistic' is a first-class config entry again (no longer
    aliased to 'disney'), and the preview parallel executor submits all four
    in parallel. Added +$0.04 per preview from the extra Nano Banana call.
    Frontend grid is now 2x2 on desktop, stacked on mobile.
  - 📖 Landing page "איך זה עובד" expanded from 3 generic steps to 5 concrete
    ones that match the real user flow (upload → details → style preview →
    generation → editing), with a product-intro paragraph above explaining
    what you're getting and what you can customize (themes, writing styles,
    art styles).

Changes in v5.11:
  - 🏰 Added 'disney' visual style (classic 2D Disney animation: Lion King,
    Little Mermaid, Beauty and the Beast). Replaces 'realistic' in the preview
    carousel (Nano Banana handles photorealism OK but it's less "book-like" and
    the original product plan said beta v1 = illustration only).
  - 🛟 Legacy 'realistic' style key still works - _nano_style_config aliases
    it to 'disney' so any book or regeneration saved with style='realistic'
    doesn't error.
  - 💾 Frontend-only: draft autosave/restore so mobile users who accidentally
    leave the app don't lose their uploaded photos and form data. No server
    changes needed - everything persists in localStorage.

Changes in v5.10:
  - 🐛 BUGFIX (critical for debugging): the frontend "lost connection to
    server during polling" message was swallowing three distinct failure
    modes (real network blip, HTTP 404 = job file gone due to container
    restart, server-side failure with a real Python exception). Frontend
    now surfaces each one with its own Hebrew message and the real server
    error when there is one. Tolerance for true network blips raised from
    4 (12s) to 6 (18s).
  - 📋 Server-side: the job runner now prints the exception TYPE and a
    full traceback on failure and the elapsed time on both success and
    failure, so Railway logs clearly show what died when.

Changes in v5.9:
  - 📏 Age-based text-length guidance added to the Claude story prompt.
    Previously the prompt only said "מתאים לגיל" and Claude defaulted to
    1-2 short sentences per page. Now explicit word counts per age tier:
    0-2 -> 10-20 words, 3-5 -> 30-50, 6-8 -> 60-100, 9-12 -> 100-150.
  - 📝 Added a prominent feedback CTA at the end of /nano-book's results
    screen (visible once a book is successfully generated). Complements
    the existing top banner so users don't have to scroll back up to find
    the link.

Changes in v5.8:
  - 🔐 Beta access-code gate: 4 personal codes in beta-codes.json, per-friend
    book limit (default 3), case-insensitive matching.
  - 🏠 New real landing page at `/` (the old one was a corrupted commit with
    Python source as HTML). Hebrew, hero, "how it works", code entry.
  - 📝 New /feedback page + POST /api/submit-feedback (persisted as JSONL).
  - NEW endpoints:
      POST /api/verify-access-code     -> {valid, friend_name, used, max, remaining, exhausted}
      POST /api/track-book-completion  -> increments counter; returns new status
      POST /api/submit-feedback        -> saves feedback line to /tmp/lilush_feedback.jsonl
  - Usage counters in /tmp/lilush_beta_usage.json (Railway restarts reset them -
    OK for this beta scale).

Changes in v5.7:
  - 📱 CRITICAL: async job system so mobile browsers stop losing the connection
    after ~60s. The sync endpoints (/api/generate-book-nano and
    /api/generate-style-preview) kept the HTTP request open for the full work,
    which Cloudflare / Railway / Chrome Mobile would cut as "Failed to fetch".
  - NEW endpoints:
      POST /api/start-book-generation  -> returns {job_id} immediately
      POST /api/start-style-preview    -> returns {job_id} immediately
      GET  /api/job-status/<id>        -> returns status + progress_pct + result
  - Internal: job registry under /tmp/lilush_jobs/, lazy cleanup of jobs > 2h.
  - Internal: extracted the work out of the two big handlers into
    _run_book_generation() and _run_style_preview() so both the sync wrappers
    AND the new async threads call the same code (no behavior drift).
  - Legacy sync endpoints kept working, so no frontend forced to migrate today.

Changes in v5.6:
  - 🎨 NEW: Cover page in PDF now shows a HERO image (first page's illustration)
    with title and tagline below it. Falls back to text-only cover if no image.
  - 💡 NEW: /api/regenerate-page-image accepts 'visual_improvement' (Hebrew tweak)
    that gets translated to English and APPENDED to scene description, without
    touching the story text. Enables requests like "add a hat to Dolev" that
    only affect the image, not the story.
  - 💡 NEW: translate_visual_improvement() helper method.

Changes in v5.5:
  - 🐛 CRITICAL FIX: Google promoted Nano Banana models out of preview. The old names
    (gemini-3.1-flash-image-preview, gemini-3-pro-image-preview) now return 404.
    Updated all 6 references to the stable names (gemini-3.1-flash-image, gemini-3-pro-image).
    This fixes "all 3 style previews failed" error.

Changes in v5.4:
  - 🎨 FIX: 'detailed' (classic illustration) style now produces REAL 2D watercolor art
    instead of another Pixar 3D render. Added explicit anti-3D prompts, artist references
    (Beatrix Potter, Eric Carle, Oliver Jeffers), and anti-CGI constraints. This fixes
    the bug where classic-illustration and pixar-3D previews looked nearly identical.
  - 🚀 WORKFLOW: Claude now has direct push access to this repo.

Changes in v5.3:
  - 🌐 NEW: Hebrew text edits now flow into image regeneration
    When parent edits page text and clicks "regenerate image", the Hebrew text
    is translated to English scene via Claude, then Nano Banana uses the new scene.
    Before: only the original scene was used, so text edits didn't affect the image.
  - 🌐 NEW: translate_hebrew_to_scene_description() helper method
  - 🌐 API: /api/regenerate-page-image now accepts hebrew_text and returns updated_scene_description

Changes in v5.2 (perf hotfix):
  - 🚀 PARALLEL: 3 style previews now generate in parallel (ThreadPoolExecutor)
    Before: ~50s sequential (pixar 20s + realistic 17s + detailed 9s)
    After: ~20s parallel (max of 3) - 60% faster
    This prevents browser timeout on /api/generate-style-preview

Changes in v5.1:
  - 🐛 FIX: JSON parse errors from Claude - added robust parsing with auto-fix + debug logs
  - 🐛 FIX: simplified writing style instructions (removed punctuation that confused JSON output)
  - 🐛 FIX: added explicit JSON formatting rules to Claude prompt (avoid curly quotes, dangling commas)

Changes in v5:
  - 🎨 NEW: 4 writing styles (funny/educational/adventure/bedtime) with distinct tone instructions
  - 🎨 NEW: /api/generate-style-preview endpoint - creates story + page 1 in 3 visual styles
  - 🎨 NEW: handle_generate_book_nano supports prewritten_story + first_page_url
    (continue mode - re-use story and preview image chosen by parent)
  - ✨ Cost optimization: skipping page 1 generation when reusing preview saves ~$0.03

Previous version (v4, 2026-09-25 20:45 Israel):
  - 🐛 PDF FONT FIX: replaced NotoSansHebrew (Hebrew-only!) with Rubik (full support)

Previous version (v3, 2026-09-25 20:15 Israel):
  - 🐛 PDF FIX: imageUrl → image_url compat + page number bidi + cover title
  - 🔄 NEW: /api/regenerate-page-image endpoint

Previous version (v2, 2026-09-25 13:45 Israel):
  - 🐛 Claude model updated to claude-sonnet-4-5
  - 📚 NEW: /api/generate-book-nano + generate_image_with_nano_banana + /nano-book HTML
  - 👕 NEW: /api/analyze-outfit + 3 visual styles

Previous version (2026-05-25):
  - 🧪 POC: /api/test-pulid + /test-pulid HTML
"""

from http.server import HTTPServer, SimpleHTTPRequestHandler
import json
import urllib.request
import urllib.error
from io import BytesIO
import base64
import os
import re
import time
import ssl


def safe_slug(name, fallback_prefix="child"):
    """
    ממיר שם בעברית/לטינית ל-slug בטוח ל-URL ול-Replicate.
    Replicate דורש: רק אותיות לטיניות קטנות, מספרים, ומקפים.
    """
    if not name:
        return f"{fallback_prefix}-{int(time.time())}"
    
    name = name.strip().lower()
    
    # אם השם כבר באנגלית בלבד - נקה ושמור
    if re.match(r'^[a-z0-9\s_-]+$', name):
        slug = re.sub(r'[\s_]+', '-', name)
        slug = re.sub(r'-+', '-', slug).strip('-')
        return slug if slug else f"{fallback_prefix}-{int(time.time())}"
    
    # אם יש תווי עברית/אחרים - השתמש ב-prefix + timestamp
    return f"{fallback_prefix}-{int(time.time())}"

# ========================================
# API Keys
# ========================================
CLAUDE_API_KEY = os.environ.get('CLAUDE_API_KEY', 'YOUR_CLAUDE_KEY_HERE')
LEONARDO_API_KEY = os.environ.get('LEONARDO_API_KEY', '')
REPLICATE_API_TOKEN = os.environ.get('REPLICATE_API_TOKEN', '')
REPLICATE_USERNAME = os.environ.get('REPLICATE_USERNAME', '')  # Your Replicate username
FAL_KEY = os.environ.get('FAL_KEY', '')
# NOTE (v5.10, 2026-11-19): IMAGE_MODE only affects the legacy /api/generate-story
# endpoint used by the old /app frontend. The current /nano-book flow always uses
# Nano Banana regardless of this value. Default flipped from 'leonardo' to
# 'nano-banana' so the startup log isn't misleading.
IMAGE_MODE = os.environ.get('IMAGE_MODE', 'nano-banana')

# Cloudinary for LoRA training
CLOUDINARY_URL = os.environ.get('CLOUDINARY_URL', '')
CLOUDINARY_CLOUD_NAME = os.environ.get('CLOUDINARY_CLOUD_NAME', '')
CLOUDINARY_API_KEY = os.environ.get('CLOUDINARY_API_KEY', '')
CLOUDINARY_API_SECRET = os.environ.get('CLOUDINARY_API_SECRET', '')

# Parse CLOUDINARY_URL if provided
if CLOUDINARY_URL and not CLOUDINARY_CLOUD_NAME:
    # Format: cloudinary://api_key:api_secret@cloud_name
    import re
    match = re.match(r'cloudinary://([^:]+):([^@]+)@(.+)', CLOUDINARY_URL)
    if match:
        CLOUDINARY_API_KEY = match.group(1)
        CLOUDINARY_API_SECRET = match.group(2)
        CLOUDINARY_CLOUD_NAME = match.group(3)
        print(f"✅ Cloudinary configured from CLOUDINARY_URL: {CLOUDINARY_CLOUD_NAME}")

# Try to import fal_client
try:
    import fal_client
    HAS_FAL = True
except ImportError:
    HAS_FAL = False
    print("⚠️ fal_client not installed - face swap disabled")

# Try to import replicate
try:
    import replicate
    HAS_REPLICATE = True
    if REPLICATE_API_TOKEN:
        os.environ["REPLICATE_API_TOKEN"] = REPLICATE_API_TOKEN
except ImportError:
    HAS_REPLICATE = False
    print("⚠️ replicate not installed - LoRA training disabled")
# ========================================

# 🍌 Google GenAI - חובה ל-Nano Banana (2026-09-25 13:50 Israel time)
try:
    from google import genai as google_genai
    HAS_GEMINI = True
    print("✅ Google GenAI (Nano Banana) loaded")
except ImportError:
    HAS_GEMINI = False
    print("⚠️  Google GenAI not installed - Nano Banana disabled")
# ========================================

CLAUDE_API_URL = "https://api.anthropic.com/v1/messages"

# ============================================================
# v5.7 (2026-11-16): Async job registry for mobile-friendly flow.
# ------------------------------------------------------------
# The legacy sync endpoints /api/generate-book-nano and
# /api/generate-style-preview take 50-120s. Mobile browsers
# (plus Cloudflare / Railway proxies) cut the connection at
# ~60s, which the frontend sees as a generic 'Failed to fetch'.
# The async pattern below fixes that: the client POSTs to
# /api/start-* and gets a job_id back in ~100ms; the server
# runs the work in a background thread that updates a JSON
# file under /tmp/lilush_jobs/; the client polls
# /api/job-status/<id> every ~3s until status=done or failed.
# Every HTTP call stays well under any proxy timeout.
# ============================================================
import threading as _threading
import uuid as _uuid

_JOBS_DIR = '/tmp/lilush_jobs'
_jobs_lock = _threading.Lock()


def _ensure_jobs_dir():
    os.makedirs(_JOBS_DIR, exist_ok=True)


def _job_path(job_id):
    # Hex-only id, hard-capped at 32 chars - blocks path traversal.
    safe_id = re.sub(r'[^0-9a-fA-F]', '', str(job_id))[:32]
    if not safe_id:
        return None
    return os.path.join(_JOBS_DIR, safe_id + '.json')


def create_job(job_type):
    # Create a new job record and return its id.
    _ensure_jobs_dir()
    job_id = _uuid.uuid4().hex[:16]
    job = {
        'job_id': job_id,
        'job_type': job_type,
        'status': 'pending',
        'progress_pct': 0,
        'progress_label': 'Mathil...',  # 'Starting...' (he, placeholder - UI sets real label)
        'created_at': time.time(),
        'updated_at': time.time(),
        'result': None,
        'error': None,
    }
    _write_job(job_id, job)
    # Lazy opportunistic cleanup of jobs older than 2 hours.
    _cleanup_old_jobs(max_age_seconds=7200)
    return job_id


def _write_job(job_id, job):
    path = _job_path(job_id)
    if not path:
        return
    with _jobs_lock:
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(job, f, ensure_ascii=False)
        except Exception as e:
            print('WARN: could not write job ' + str(job_id) + ': ' + str(e))


def read_job(job_id):
    # Return the job dict, or None if the file is missing / corrupt.
    path = _job_path(job_id)
    if not path or not os.path.exists(path):
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print('WARN: could not read job ' + str(job_id) + ': ' + str(e))
        return None


def update_job(job_id, **updates):
    # Merge updates into an existing job.
    job = read_job(job_id)
    if not job:
        return
    job.update(updates)
    job['updated_at'] = time.time()
    _write_job(job_id, job)


def _cleanup_old_jobs(max_age_seconds=7200):
    # Delete job files older than max_age_seconds.
    try:
        if not os.path.isdir(_JOBS_DIR):
            return
        now = time.time()
        for fname in os.listdir(_JOBS_DIR):
            if not fname.endswith('.json'):
                continue
            path = os.path.join(_JOBS_DIR, fname)
            try:
                if now - os.path.getmtime(path) > max_age_seconds:
                    os.remove(path)
            except Exception:
                pass
    except Exception:
        pass


# ============================================================
# 🔐 v5.8 (2026-11-16): Beta access-code gate + usage tracking
# ------------------------------------------------------------
# Codes and per-friend limits are in beta-codes.json (in the repo,
# editable without a code change). Usage counters live in
# /tmp/lilush_beta_usage.json - Railway restarts reset them, which
# is acceptable for a 4-friend beta (worst case: a friend gets a
# couple of bonus books after a deploy).
# ============================================================
_BETA_CODES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'beta-codes.json')
_BETA_USAGE_PATH = '/tmp/lilush_beta_usage.json'
_beta_lock = _threading.Lock()


def load_beta_codes():
    """Read beta-codes.json fresh each call. Returns {code: {friend_name, max_books, notes}}."""
    try:
        with open(_BETA_CODES_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        raw = data.get('codes', {}) or {}
        # Normalize keys to uppercase for case-insensitive matching
        return {str(k).strip().upper(): v for k, v in raw.items()}
    except FileNotFoundError:
        print(f"⚠️ beta-codes.json not found at {_BETA_CODES_PATH} - beta gate disabled")
        return {}
    except Exception as e:
        print(f"⚠️ beta-codes.json load failed: {e}")
        return {}


def _load_usage():
    try:
        if not os.path.exists(_BETA_USAGE_PATH):
            return {}
        with open(_BETA_USAGE_PATH, 'r', encoding='utf-8') as f:
            return json.load(f) or {}
    except Exception as e:
        print(f"⚠️ beta usage load failed: {e}")
        return {}


def _save_usage(usage):
    try:
        with open(_BETA_USAGE_PATH, 'w', encoding='utf-8') as f:
            json.dump(usage, f, ensure_ascii=False)
    except Exception as e:
        print(f"⚠️ beta usage save failed: {e}")


def beta_get_status(code):
    """Return {valid, friend_name, used, max, remaining} for a code (case-insensitive)."""
    codes = load_beta_codes()
    up = str(code or '').strip().upper()
    if up not in codes:
        return {'valid': False}
    cfg = codes[up]
    with _beta_lock:
        usage = _load_usage()
        used = int((usage.get(up) or {}).get('books_completed', 0))
    max_books = int(cfg.get('max_books', 3))
    return {
        'valid': True,
        'code': up,
        'friend_name': cfg.get('friend_name', ''),
        'used': used,
        'max': max_books,
        'remaining': max(0, max_books - used),
    }


def beta_increment(code):
    """Increment the books_completed counter for a code. Returns the new status dict."""
    codes = load_beta_codes()
    up = str(code or '').strip().upper()
    if up not in codes:
        return {'valid': False}
    with _beta_lock:
        usage = _load_usage()
        entry = usage.get(up) or {}
        entry['books_completed'] = int(entry.get('books_completed', 0)) + 1
        entry['last_book_at'] = time.time()
        usage[up] = entry
        _save_usage(usage)
    return beta_get_status(up)


def beta_save_feedback(record):
    """Append a feedback record to /tmp/lilush_feedback.jsonl. Best-effort."""
    try:
        path = '/tmp/lilush_feedback.jsonl'
        record = dict(record or {})
        record['received_at'] = time.time()
        with _beta_lock:
            with open(path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(record, ensure_ascii=False) + '\n')
        print(f"📝 Feedback saved: code={record.get('code')} rating={record.get('rating')}")
        return True
    except Exception as e:
        print(f"⚠️ feedback save failed: {e}")
        return False


# ============================================================
# ✉️  v5.14 (2026-12-10): Email delivery + persistent book links
# ------------------------------------------------------------
# Instead of making mobile users stare at a 5-7 minute progress bar,
# they give an email at the start, close the tab if they want, and get
# a link in their inbox when the book is ready.
#
# Storage: /tmp/lilush_books/<token>.json, 24-hour TTL. On Railway
# restart these are lost (acceptable tradeoff for beta scale); the
# /book/<token> endpoint then returns a graceful "book not found"
# page with a "start fresh" button that uses the Draft Save from v5.11.
#
# SMTP: Gmail via app password (see README/settings). If SMTP_USER or
# SMTP_PASSWORD is missing, emails are NOT sent - the function logs
# "📧 WOULD SEND EMAIL TO x@y: ..." so you can deploy before configuring
# Railway env vars without a crash. Books still save, links still work.
# ============================================================
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

SMTP_USER = os.environ.get('SMTP_USER', '').strip()
SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '').strip()
SMTP_FROM_NAME = os.environ.get('SMTP_FROM_NAME', 'לילוש טובוש')
SMTP_HOST = os.environ.get('SMTP_HOST', 'smtp.gmail.com')
SMTP_PORT = int(os.environ.get('SMTP_PORT', '587'))

_BOOKS_DIR = '/tmp/lilush_books'
_books_lock = _threading.Lock()
BOOK_TTL_SECONDS = 24 * 3600


def _ensure_books_dir():
    os.makedirs(_BOOKS_DIR, exist_ok=True)


def _book_path(token):
    # Hex-only, up to 64 chars - stops path traversal at the door
    safe = re.sub(r'[^0-9a-fA-F]', '', str(token or ''))[:64]
    if not safe:
        return None
    return os.path.join(_BOOKS_DIR, safe + '.json')


def save_book_result(book_data, code, friend_name, email, child_name):
    """Save a completed book for 24-hour retrieval via /book/<token>.
    Returns the token (32 hex chars)."""
    _ensure_books_dir()
    token = _uuid.uuid4().hex[:32]
    record = {
        'token': token,
        'created_at': time.time(),
        'code': code or '',
        'friend_name': friend_name or '',
        'email': email or '',
        'child_name': child_name or '',
        'book_data': book_data,
    }
    path = _book_path(token)
    with _books_lock:
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(record, f, ensure_ascii=False)
            print(f"📚 Saved book token={token[:12]}... code={code} child={child_name}")
        except Exception as e:
            print(f"⚠️ save_book_result failed: {e}")
            return None
    _cleanup_old_books()
    return token


def load_book_result(token):
    """Load a saved book by token. Returns None if missing or expired."""
    path = _book_path(token)
    if not path or not os.path.exists(path):
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            record = json.load(f)
    except Exception as e:
        print(f"⚠️ load_book_result failed for {token}: {e}")
        return None
    # TTL check - if expired, delete and return None
    if time.time() - record.get('created_at', 0) > BOOK_TTL_SECONDS:
        try:
            os.remove(path)
        except Exception:
            pass
        return None
    return record


def _cleanup_old_books():
    """Delete book files older than BOOK_TTL_SECONDS. Lazy, best-effort."""
    try:
        if not os.path.isdir(_BOOKS_DIR):
            return
        now = time.time()
        for fname in os.listdir(_BOOKS_DIR):
            if not fname.endswith('.json'):
                continue
            path = os.path.join(_BOOKS_DIR, fname)
            try:
                if now - os.path.getmtime(path) > BOOK_TTL_SECONDS:
                    os.remove(path)
            except Exception:
                pass
    except Exception:
        pass


# Email pattern used for client-rejectable server-side validation.
# Not RFC-complete, but blocks the common typos (no @, no dot, spaces).
_EMAIL_RE = re.compile(r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$')


def is_valid_email(email):
    if not email or not isinstance(email, str):
        return False
    email = email.strip()
    if len(email) > 254:
        return False
    return bool(_EMAIL_RE.match(email))


def send_book_ready_email(to_email, child_name, share_url):
    """Send the 'your book is ready' email. Logs and no-ops gracefully
    if SMTP isn't configured, so the app runs fine without env vars."""
    if not is_valid_email(to_email):
        print(f"📧 skipping email - invalid address: {to_email!r}")
        return {'sent': False, 'reason': 'invalid_email'}
    if not SMTP_USER or not SMTP_PASSWORD:
        print(f"📧 WOULD SEND EMAIL TO {to_email}: 'הספר של {child_name} מוכן!' → {share_url}")
        return {'sent': False, 'reason': 'smtp_not_configured'}
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f'📚 הספר של {child_name} מוכן!'
        msg['From'] = f'{SMTP_FROM_NAME} <{SMTP_USER}>'
        msg['To'] = to_email

        # Minimal HTML - Hebrew RTL, mobile-friendly
        child_safe = (child_name or 'הילד').replace('<', '&lt;').replace('>', '&gt;')
        html_body = f"""<!DOCTYPE html>
<html lang="he" dir="rtl">
<head><meta charset="UTF-8"></head>
<body style="font-family: -apple-system, 'Segoe UI', sans-serif; background: #fff9e6; margin: 0; padding: 24px;">
  <div style="max-width: 520px; margin: 0 auto; background: white; padding: 32px 28px; border-radius: 16px; box-shadow: 0 4px 20px rgba(0,0,0,0.08); text-align: right;">
    <h1 style="color: #c2660a; font-size: 1.6rem; margin: 0 0 16px;">📚 הספר מוכן!</h1>
    <p style="color: #2d2416; font-size: 1.05rem; line-height: 1.6; margin: 0 0 24px;">
      הספר של <strong>{child_safe}</strong> שיצרת ב<strong>לילוש טובוש</strong> מוכן לצפייה, עריכה והורדה כ-PDF.
    </p>
    <div style="text-align: center; margin: 28px 0;">
      <a href="{share_url}" style="display: inline-block; background: #f59e0b; color: white; padding: 14px 32px; text-decoration: none; border-radius: 10px; font-weight: 700; font-size: 1.05rem;">צפייה בספר ←</a>
    </div>
    <div style="border-top: 1px solid #f0d78a; padding-top: 16px; color: #5a4f38; font-size: 0.9rem; line-height: 1.6;">
      ⏰ הקישור תקף ל-24 שעות.<br>
      💡 אפשר לערוך את הטקסט, לייצר תמונות מחדש, ולהוריד את הספר כ-PDF.
    </div>
  </div>
  <p style="text-align: center; color: #5a4f38; font-size: 0.8rem; margin-top: 16px;">לילוש טובוש · בטא פרטית</p>
</body></html>"""

        msg.attach(MIMEText(html_body, 'html', 'utf-8'))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)

        print(f"✉️  Sent book-ready email to {to_email}")
        return {'sent': True}
    except Exception as e:
        print(f"⚠️ Email send failed to {to_email}: {type(e).__name__}: {e}")
        return {'sent': False, 'reason': str(e)}


class CORSRequestHandler(SimpleHTTPRequestHandler):
    
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        SimpleHTTPRequestHandler.end_headers(self)
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()
    
    def do_GET(self):
        if self.path.startswith('/api/training-status/'):
            training_id = self.path.split('/')[-1]
            self.handle_training_status(training_id)
        elif self.path.startswith('/api/lora-status/'):
            training_id = self.path.split('/')[-1]
            self.handle_lora_status(training_id)
        elif self.path.startswith('/api/job-status/'):
            # 🔄 v5.7 (2026-11-16): poll endpoint for async jobs
            job_id = self.path.split('/')[-1]
            self.handle_job_status(job_id)
        elif self.path.startswith('/api/get-saved-book/'):
            # ✉️ v5.14 (2026-12-10): fetch a saved book by its share token
            token = self.path.split('/')[-1]
            self.handle_get_saved_book(token)
        elif self.path.startswith('/book/'):
            # ✉️ v5.14 (2026-12-10): shareable link opened from an email
            token = self.path[len('/book/'):].split('?')[0].split('/')[0]
            self.handle_book_view(token)
        elif self.path == '/' or self.path == '/landing.html':
            # 🏠 דף הנחיתה - מה שמבקר חדש רואה ראשון
            self.serve_file('landing.html', 'text/html')
        elif self.path == '/app' or self.path == '/app-full' or self.path == '/index-full.html':
            # 📱 האפליקציה עצמה - לכאן מגיעים אחרי קוד גישה
            self.serve_file('index-full.html', 'text/html')
        elif self.path == '/app-full.js':
            self.serve_file('app-full.js', 'application/javascript')
        elif self.path == '/styles-full.css':
            self.serve_file('styles-full.css', 'text/css')
        elif self.path == '/test-style' or self.path == '/test-style.html':
            # 🧪 TEMP: דף טסט לפרומפטים
            self.serve_file('test-style.html', 'text/html')
        elif self.path == '/test-pulid' or self.path == '/test-pulid.html':
            # 🧪 POC: דף טסט PuLID
            self.serve_file('test-pulid.html', 'text/html')
        elif self.path == '/test-nano-banana' or self.path == '/test-nano-banana.html':
            # 🍌 POC: דף טסט Nano Banana - תמונה בודדת
            # Last modified by Claude: 2026-09-19 18:00 (Israel time)
            self.serve_file('test-nano-banana.html', 'text/html')
        elif self.path == '/test-nano-book' or self.path == '/test-nano-book.html':
            # 📚 POC: ספר עם סיפור קבוע של גן חיות (test bed)
            # Last modified by Claude: 2026-09-19 18:00 (Israel time)
            self.serve_file('test-nano-book.html', 'text/html')
        elif self.path == '/nano-book' or self.path == '/nano-book.html':
            # 📚 המערכת החדשה - סיפור דינמי מ-Claude + Nano Banana
            # Last modified by Claude: 2026-09-19 18:00 (Israel time)
            self.serve_file('nano-book.html', 'text/html')
        elif self.path == '/feedback' or self.path == '/feedback.html':
            # 📝 v5.8 (2026-11-16): beta feedback form
            self.serve_file('feedback.html', 'text/html')
        else:
            # Try default handler
            try:
                SimpleHTTPRequestHandler.do_GET(self)
            except:
                self.send_error(404)
    
    def serve_file(self, filename, content_type):
        """Serve a static file"""
        try:
            with open(filename, 'rb') as f:
                content = f.read()
            
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self.send_error(404)
        except Exception as e:
            print(f"Error serving {filename}: {e}")
            self.send_error(500)
    
    def do_POST(self):
        if self.path == '/api/generate-story':
            self.handle_generate_story()
        elif self.path == '/api/suggest-alternative':
            self.handle_suggest_alternative()
        elif self.path == '/api/generate-pdf':
            self.handle_generate_pdf()
        elif self.path == '/api/train-model':
            self.handle_train_model()
        elif self.path == '/api/regenerate-image':
            self.handle_regenerate_image()
        elif self.path == '/api/test-face-swap':
            self.handle_test_face_swap()
        elif self.path == '/api/start-lora-training':
            self.handle_start_lora_training()
        elif self.path == '/api/preview-lora':  # 🆕 NEW: LoRA preview check
            self.handle_preview_lora()
        elif self.path == '/api/preview-options':  # 🆕 NEW: 3 preview options
            self.handle_preview_options()
        elif self.path == '/api/test-style-prompts':  # 🧪 TEMP: prompt experimentation
            self.handle_test_style_prompts()
        elif self.path == '/api/test-pulid':  # 🧪 POC: PuLID identity preservation
            self.handle_test_pulid()
        elif self.path == '/api/test-nano-banana':  # 🍌 POC: Nano Banana single image
            # Last modified by Claude: 2026-09-19 18:00 (Israel time)
            self.handle_test_nano_banana()
        elif self.path == '/api/analyze-outfit':  # 👕 Claude Vision - זיקוק לבוש
            # Last modified by Claude: 2026-09-19 18:00 (Israel time)
            self.handle_analyze_outfit()
        elif self.path == '/api/generate-book-nano':  # 📚 (sync, legacy)
            # Last modified by Claude: 2026-11-16 (v5.7: thin wrapper over _run_book_generation)
            self.handle_generate_book_nano()
        elif self.path == '/api/regenerate-page-image':  # 🔄 יצירת תמונה בודדת מחדש
            # Version: v3 | 2026-09-25 20:15 (Israel time)
            self.handle_regenerate_page_image()
        elif self.path == '/api/generate-style-preview':  # 🎨 (sync, legacy)
            # Last modified by Claude: 2026-11-16 (v5.7: thin wrapper over _run_style_preview)
            self.handle_generate_style_preview()
        elif self.path == '/api/start-book-generation':  # 🔄 v5.7 async book generation
            self.handle_start_book_generation()
        elif self.path == '/api/start-style-preview':  # 🔄 v5.7 async style preview
            self.handle_start_style_preview()
        elif self.path == '/api/verify-access-code':  # 🔐 v5.8 beta gate
            self.handle_verify_access_code()
        elif self.path == '/api/track-book-completion':  # 🔐 v5.8 beta gate
            self.handle_track_book_completion()
        elif self.path == '/api/submit-feedback':  # 🔐 v5.8 beta feedback
            self.handle_submit_feedback()
        elif self.path.startswith('/api/training-status/'):
            training_id = self.path.split('/')[-1]
            self.handle_training_status(training_id)
        else:
            self.send_error(404)
    
    def handle_generate_story(self):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            request_data = json.loads(post_data.decode('utf-8'))
            
            child_name = request_data.get('childName', 'ילד')
            child_photo = request_data.get('childPhoto')
            ai_model_id = request_data.get('ai_model_id')
            
            # 🎓 NEW: LoRA parameters
            lora_url = request_data.get('lora_url')
            trigger_word = request_data.get('trigger_word')
            lora_version = request_data.get('lora_version')  # 🆕 NEW: trained model version
            use_lora = request_data.get('use_lora', False) and lora_url and trigger_word
            
            # 🎲 NEW: chosen seed - ה-seed שההורה בחר בתצוגה המקדימה
            chosen_seed = request_data.get('chosen_seed')
            # 💪 NEW: chosen lora_scale - האיזון שההורה בחר (דמיון מול איור)
            chosen_lora_scale = request_data.get('chosen_lora_scale', 1.0)
            # 🎨 NEW: chosen style - הסגנון שההורה בחר (חמים-ריאליסטי/קלאסי/רך)
            chosen_style = request_data.get('chosen_style', 'classic_illustration')
            
            print(f"\n📖 Creating story for: {child_name}")
            if use_lora:
                print(f"🎓 USING TRAINED LoRA MODEL!")
                print(f"   Trigger word: {trigger_word}")
                print(f"   LoRA URL: {lora_url[:80]}...")
                if lora_version:
                    print(f"   Version: {lora_version[:80]}...")
                if chosen_seed is not None:
                    print(f"   🎲 Chosen seed: {chosen_seed} (consistent for whole book)")
                print(f"   💪 Chosen lora_scale: {chosen_lora_scale}")
                print(f"   🎨 Chosen style: {chosen_style}")
            elif child_photo:
                print("📸 Photo uploaded - will use FLUX face swap")
            if ai_model_id:
                print(f"🤖 Using trained AI model: {ai_model_id[:20]}...")
            
            print("📝 Step 1: Generating story with Claude...")
            story_data = self.create_story_with_claude(request_data)
            
            if ai_model_id:
                story_data['ai_model_id'] = ai_model_id
            
            if IMAGE_MODE != 'none' and story_data.get('pages'):
                print(f"🎨 Step 2: Generating images ({IMAGE_MODE})...")
                # 🎓 העבר את ה-LoRA, ה-seed, ה-scale וה-style לפונקציה
                story_data = self.add_images_to_story(
                    story_data,
                    child_photo,
                    lora_url=lora_url if use_lora else None,
                    trigger_word=trigger_word if use_lora else None,
                    lora_version=lora_version if use_lora else None,
                    chosen_seed=chosen_seed,  # 🎲 עקביות לכל הספר
                    chosen_lora_scale=chosen_lora_scale,  # 💪 האיזון שנבחר
                    chosen_style=chosen_style,  # 🎨 הסגנון שנבחר
                    child_gender='girl' if request_data.get('childGender') == 'girl' else 'boy'  # 🚻
                )
            
            print("✅ Story complete!")
            self.send_json_response({
                'success': True,
                'story': story_data
            })
            
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()
            self.send_json_response({'error': str(e)}, status=500)
    
    def handle_preview_lora(self):
        """
        🆕 יוצר תמונת תצוגה מקדימה אחת של הילד עם ה-LoRA המאומן.
        זה לפני יצירת ספר שלם - כדי שהמשתמש יראה איך הילד נראה.
        """
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            child_name = data.get('child_name', '')
            lora_url = data.get('lora_url')
            trigger_word = data.get('trigger_word')
            lora_version = data.get('lora_version')
            theme = data.get('theme', 'animals')
            
            if not lora_url or not trigger_word:
                raise Exception('LoRA not configured for this child')
            
            print(f"\n🔍 Generating LoRA preview for: {child_name}")
            print(f"   Trigger: {trigger_word}")
            
            # 🛡️ פרומפט בדיקה - תמיד ילד יחיד, ללא אנשים נוספים!
            # חשוב: לא להזכיר "family members" או "friends" - גורם לשכפול דמות
            theme_scenes = {
                'animals': 'in a colorful zoo, friendly cartoon animals in the background, happy smile',
                'family': 'in a cozy warm living room, soft sunlight, happy smile',
                'space': 'floating among stars and colorful planets, amazed happy expression',
                'magic': 'in a magical sparkling forest with glowing lights, wondrous happy look'
            }
            scene = theme_scenes.get(theme, theme_scenes['animals'])
            
            # יצירת תמונה אחת לבדיקה
            # medium shot (לא close-up) - עקבי עם הספר, מונע שכפול וריאליזם
            preview_image = self.generate_image_with_lora(
                prompt=f"medium shot, {scene}",
                lora_url=lora_url,
                trigger_word=trigger_word,
                lora_version=lora_version
            )
            
            if not preview_image:
                raise Exception('Failed to generate preview image')
            
            print(f"   ✅ Preview ready!")
            
            self.send_json_response({
                'success': True,
                'preview_image': preview_image,
                'child_name': child_name,
                'message': f'תצוגה מקדימה של {child_name}'
            })
            
        except Exception as e:
            print(f"❌ Preview error: {str(e)}")
            import traceback
            traceback.print_exc()
            self.send_json_response({
                'success': False,
                'error': str(e)
            }, status=500)
    
    def handle_preview_options(self):
        """
        🆕 יוצר 3 תמונות תצוגה מקדימה במקביל.
        כל אחת עם seed שונה + lora_scale שונה (גיוון אמיתי).
        רקע נקי - כדי שההורה יוכל לבדוק בקלות את זיהוי הילד.
        
        🔥 23/5: מחפש קודם cache מ-pre-warming. אם קיים — מחזיר מיד (~0 שניות).
        """
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            child_name = data.get('child_name', '')
            lora_url = data.get('lora_url')
            trigger_word = data.get('trigger_word')
            lora_version = data.get('lora_version')
            training_id = data.get('training_id')  # 🔥 חדש: לזיהוי cache
            
            if not lora_url or not trigger_word:
                raise Exception('LoRA not configured for this child')
            
            # 🔥 PRE-WARM CACHE CHECK: אם הורה לחץ "צור 3 חדשות" — force=true מ-frontend
            force_regenerate = data.get('force_regenerate', False)
            if training_id and not force_regenerate:
                import os as _os
                cache_path = f'/tmp/previews/{training_id}.json'
                lock_path = f'/tmp/previews/{training_id}.lock'
                
                # 🔥 שיפור 23/5: אם pre-warm רץ עכשיו — נמתין עד שיסיים במקום להריץ במקביל.
                # זה מונע 6 קריאות מקבילות (3 של pre-warm + 3 של preview-options) שגורמות ל-rate limit.
                if _os.path.exists(lock_path) and not _os.path.exists(cache_path):
                    print(f"\n🔥 PRE-WARM IN PROGRESS for {training_id} — waiting up to 120s...")
                    import time as _time
                    waited = 0
                    while _os.path.exists(lock_path) and not _os.path.exists(cache_path) and waited < 120:
                        _time.sleep(2)
                        waited += 2
                    print(f"   ⏳ Waited {waited}s for pre-warm. Cache exists: {_os.path.exists(cache_path)}")
                
                if _os.path.exists(cache_path):
                    try:
                        with open(cache_path, 'r', encoding='utf-8') as _f:
                            cached = json.load(_f)
                        print(f"\n🔥 PRE-WARM CACHE HIT for {training_id} ({child_name})")
                        print(f"   Returning {len(cached.get('options', []))} cached options instantly")
                        # מוחקים את ה-cache כדי שלחיצה הבאה ("צור 3 חדשות") תייצר מחדש
                        try:
                            _os.remove(cache_path)
                            print(f"   🗑️  Cache cleared for next request")
                        except Exception:
                            pass
                        self.send_json_response({
                            'success': True,
                            'options': cached.get('options', []),
                            'child_name': child_name,
                            'from_cache': True
                        })
                        return
                    except Exception as _e:
                        print(f"   ⚠️  Cache read failed, falling through: {_e}")
            
            child_gender = data.get('child_gender', 'boy')  # 🚻 מגדר - מונע החלקה מגדרית
            
            print(f"\n🎨 Generating 3 preview options for: {child_name}")
            print(f"   Trigger: {trigger_word}")
            
            # 🎯 רקע נקי ופשוט - בלי חיות/ילדים, כדי לבדוק זיהוי בקלות
            clean_scene = (
                "standing against a simple soft pastel background, "
                "plain clean background, happy smile, looking at viewer"
            )
            
            # 🎨 3 וריאציות - ההבדל בא מהסגנון, לא מ-lora_scale!
            # 🔬 23/5: כל ה-3 ב-scale=1.0 — הטסט מ-23/5 הוכיח שמתחת ל-1.0
            # הזיהוי נשבר ומגיע ילד גנרי. עדיף scale גבוה תמיד; הסגנון בא מ-style_anchors.
            variations = [
                {'seed': None, 'lora_scale': 1.0, 'style': 'warm_realistic',
                 'label': 'warm_realistic'},
                {'seed': None, 'lora_scale': 1.0, 'style': 'classic_illustration',
                 'label': 'classic_illustration'},
                {'seed': None, 'lora_scale': 1.0, 'style': 'soft_illustration',
                 'label': 'soft_illustration'},
            ]
            
            import random
            for v in variations:
                v['seed'] = random.randint(1, 999999)
            
            print(f"   🎨 Variations: {[(v['label'], v['lora_scale']) for v in variations]}")
            
            # 🚀 יצירת 3 התמונות במקביל (threads)
            import threading
            results = [None, None, None]
            errors = [None, None, None]  # 🔥 לזיהוי סוג השגיאה (rate limit, יתרה, וכו')
            
            def generate_one(index, variation):
                try:
                    seed = variation['seed']
                    scale = variation['lora_scale']
                    style = variation['style']
                    print(f"   🖼️  Option {index+1}/3 (style={style}, scale={scale})...")
                    img = self.generate_image_with_lora(
                        prompt=f"medium shot, {clean_scene}",
                        lora_url=lora_url,
                        trigger_word=trigger_word,
                        lora_version=lora_version,
                        style_name=style,
                        seed=seed,
                        lora_scale=scale,
                        child_gender=child_gender
                    )
                    results[index] = {
                        'image': img,
                        'seed': seed,
                        'lora_scale': scale,
                        'style': style,
                        'label': variation['label']
                    }
                except Exception as e:
                    print(f"   ⚠️ Option {index+1} failed: {e}")
                    errors[index] = str(e)
                    results[index] = None
            
            threads = []
            for i, variation in enumerate(variations):
                t = threading.Thread(target=generate_one, args=(i, variation))
                threads.append(t)
                t.start()
            
            # המתנה לסיום כל ה-threads
            for t in threads:
                t.join()
            
            # סינון תוצאות שהצליחו
            options = [r for r in results if r and r.get('image')]
            
            if not options:
                # 🔥 זיהוי הסיבה השכיחה: rate limit (status 429) או חוסר יתרה
                error_messages = [e for e in errors if e]
                joined = ' '.join(error_messages).lower()
                
                if '429' in joined or 'throttled' in joined or 'rate limit' in joined:
                    if 'less than $5' in joined or 'credit' in joined:
                        # יתרה נמוכה ב-Replicate
                        user_msg = ('🪙 יתרת השרת נמוכה. '
                                    'יצירת התמונות הופסקה זמנית. '
                                    'נסו שוב בעוד 1-2 דקות.')
                        print(f"   💸 LOW CREDIT detected — likely needs Replicate top-up")
                    else:
                        # rate limit רגיל - נוסה עוד דקה
                        user_msg = ('⏳ השרת עמוס כרגע. '
                                    'נסו שוב בעוד דקה.')
                        print(f"   ⏰ Rate limit detected — transient")
                else:
                    # שגיאה אחרת — נציג טכנית
                    user_msg = f'שגיאה ביצירת התמונות. נסו שוב.\n(פרטים בלוגים)'
                    print(f"   ❌ Non-rate-limit error: {error_messages[:1]}")
                
                raise Exception(user_msg)
            
            print(f"   ✅ {len(options)}/3 preview options ready!")
            
            self.send_json_response({
                'success': True,
                'options': options,  # [{image, seed, lora_scale, label}, ...]
                'child_name': child_name
            })
            
        except Exception as e:
            print(f"❌ Preview options error: {str(e)}")
            import traceback
            traceback.print_exc()
            self.send_json_response({
                'success': False,
                'error': str(e)
            }, status=500)
    
    def create_story_with_claude(self, data):
        """יוצר סיפור עם Claude"""
        prompt = self.build_story_prompt(data)
        
        claude_request = {
            "model": "claude-sonnet-4-5",
            "max_tokens": 2000,
            "messages": [{"role": "user", "content": prompt}]
        }
        
        headers = {
            'Content-Type': 'application/json',
            'x-api-key': CLAUDE_API_KEY,
            'anthropic-version': '2023-06-01'
        }
        
        req = urllib.request.Request(
            CLAUDE_API_URL,
            data=json.dumps(claude_request).encode('utf-8'),
            headers=headers,
            method='POST'
        )
        
        with urllib.request.urlopen(req, timeout=60) as response:
            response_data = json.loads(response.read().decode('utf-8'))
            content = response_data['content'][0]['text']
            clean_content = content.replace('```json', '').replace('```', '').strip()
            
            # 🛡️ v5 (2026-09-26): parsing עמיד עם fix-up אוטומטי
            try:
                story_data = json.loads(clean_content)
                return story_data
            except json.JSONDecodeError as first_err:
                # דיבאג - להדפיס לוגים ולנסות לתקן
                print(f"\n⚠️ JSON parse failed on first attempt: {first_err}")
                print(f"   Content length: {len(clean_content)} chars")
                print(f"   Error near char {first_err.pos if hasattr(first_err, 'pos') else '?'}")
                
                # ניסיון תיקון אוטומטי - שגיאות נפוצות של Claude
                fixed_content = clean_content
                
                # 1. החלפת curly quotes ל-straight quotes
                fixed_content = fixed_content.replace('\u201C', '"').replace('\u201D', '"')  # " "
                fixed_content = fixed_content.replace('\u2018', "'").replace('\u2019', "'")  # ' '
                
                # 2. הסרת פסיקים כפולים ופסיקים לפני סוגריים סוגרים
                import re as _re
                fixed_content = _re.sub(r',\s*,', ',', fixed_content)
                fixed_content = _re.sub(r',\s*}', '}', fixed_content)
                fixed_content = _re.sub(r',\s*]', ']', fixed_content)
                
                # ניסיון שני
                try:
                    story_data = json.loads(fixed_content)
                    print(f"   ✅ Recovered with auto-fix!")
                    return story_data
                except json.JSONDecodeError as second_err:
                    print(f"   ❌ Auto-fix didn't help: {second_err}")
                    print(f"   Raw content preview (first 500 chars):")
                    print(f"   {clean_content[:500]}")
                    print(f"   Raw content around error (chars {max(0, first_err.pos-100)}-{first_err.pos+100}):")
                    print(f"   {clean_content[max(0, first_err.pos-100):first_err.pos+100]}")
                    # נזרוק שגיאה מפורטת יותר
                    raise Exception(f"Claude returned invalid JSON at position {first_err.pos}: {first_err.msg}")
    
    def add_images_to_story(self, story_data, child_photo=None, lora_url=None, trigger_word=None, lora_version=None, chosen_seed=None, chosen_lora_scale=1.0, chosen_style='classic_illustration', child_gender='boy'):
        """מוסיף תמונות לסיפור - עם LoRA אם יש, אחרת FLUX + face swap.
        
        chosen_seed: אם ניתן - כל עמודי הספר ישתמשו ב-seed הזה (עקביות מלאה!).
        child_gender: 'boy' או 'girl' - מונע החלקה מגדרית.
        """
        pages = story_data.get('pages', [])
        
        use_lora = lora_url and trigger_word
        
        # 📖 NEW: Character Bible - מילון דמויות שClaude יצר
        characters = story_data.get('characters', [])
        char_dict = {}  # name -> english_description
        for char in characters:
            name = char.get('name', '').strip()
            desc = char.get('english_description', '').strip()
            if name and desc:
                char_dict[name] = desc
        
        if char_dict:
            print(f"  📖 Character Bible: {len(char_dict)} characters")
            for name, desc in char_dict.items():
                print(f"     - {name}: {desc[:60]}...")
        
        # 🎽 בחירת ביגוד אחיד לכל הספר
        consistent_outfit = None
        if use_lora:
            import random
            outfits = [
                "wearing a yellow t-shirt and blue jeans",
                "wearing a red striped shirt and khaki shorts",
                "wearing a green hoodie and dark blue pants",
                "wearing a white t-shirt with a pattern and beige pants",
                "wearing an orange sweater and denim shorts",
                "wearing a purple shirt and gray pants",
                "wearing a blue polo shirt and brown shorts",
            ]
            consistent_outfit = random.choice(outfits)
            print(f"  🎽 Outfit chosen for entire book: {consistent_outfit}")
            story_data['outfit'] = consistent_outfit
        
        # שמירת ה-Character Bible כך שיהיה זמין לrenegerate
        story_data['character_bible'] = char_dict
        
        if use_lora:
            print(f"  🎓 Creating {len(pages)} images with LoRA model!")
            print(f"  🏷️  Trigger word: {trigger_word}")
            if lora_version:
                print(f"  📌 Using trained model version directly")
        elif child_photo:
            print(f"  🎨 Creating {len(pages)} images with FLUX + face swap...")
            print(f"  👤 Child will be drawn in illustration style!")
        else:
            print(f"  🎨 Creating {len(pages)} images with FLUX (no child)...")
        
        for i, page in enumerate(pages):
            print(f"\n  🖼️  Image {i+1}/{len(pages)}...")
            
            # 🐌 Throttle - חכה בין בקשות LoRA
            # 🎯 NEW: גם לפני הראשון! כי Claude קרא ל-API קודם וצורך 1 בקשה
            if use_lora:
                wait_seconds = 12 if i > 0 else 8  # Wait less before first since Claude was earlier
                print(f"  ⏱️  Waiting {wait_seconds}s (rate limit protection)...")
                time.sleep(wait_seconds)
            
            try:
                if use_lora:
                    # 🎓 מסלול LoRA עם Character Bible
                    illustration = page.get('illustration', '')
                    page_text = page.get('text', '')  # הטקסט העברי של העמוד
                    chars_in_scene = page.get('characters_in_scene', [])
                    
                    # 🛡️ FIX: זיהוי אוטומטי של דמויות בעמוד
                    # לא סומכים רק על characters_in_scene של Claude!
                    # סורקים את הטקסט והתיאור - אם שם דמות מופיע, מוסיפים אותה
                    detected_chars = set(chars_in_scene)
                    for char_name in char_dict.keys():
                        # בדיקה אם שם הדמות מופיע בטקסט העברי או בתיאור
                        if char_name in page_text or char_name in illustration:
                            if char_name not in detected_chars:
                                detected_chars.add(char_name)
                                print(f"  🔍 Auto-detected character '{char_name}' in page text")
                    
                    # 🎯 בנה description עם Character Bible
                    char_descriptions = []
                    for char_name in detected_chars:
                        if char_name in char_dict:
                            char_descriptions.append(char_dict[char_name])
                    
                    if char_descriptions:
                        print(f"  📖 Using {len(char_descriptions)} character description(s) from Bible")
                    
                    image_url = self.generate_image_with_lora(
                        prompt=illustration,
                        lora_url=lora_url,
                        trigger_word=trigger_word,
                        lora_version=lora_version,
                        style_name=chosen_style,  # 🎨 הסגנון שההורה בחר
                        outfit=consistent_outfit,
                        character_descriptions=char_descriptions,  # 🆕
                        seed=chosen_seed,  # 🎲 אותו seed לכל הספר - עקביות!
                        lora_scale=chosen_lora_scale,  # 💪 אותו scale שההורה בחר
                        child_gender=child_gender  # 🚻 מונע החלקה מגדרית
                    )
                    
                    # Fallback אם נכשל
                    if not image_url:
                        print(f"  ⚠️  LoRA failed after retries, falling back to FLUX...")
                        image_url = self.generate_image_flux_with_face(
                            illustration,
                            child_photo
                        )
                else:
                    # מסלול רגיל - FLUX + face swap
                    image_url = self.generate_image_flux_with_face(
                        page['illustration'],
                        child_photo
                    )
                
                page['imageUrl'] = image_url
                
            except Exception as e:
                print(f"  ⚠️  Failed: {str(e)}")
                page['imageUrl'] = None
        
        return story_data
    
    def apply_fal_face_swap(self, target_image_b64, face_image_b64):
        """Face swap with Fal.ai - simple and working"""
        try:
            if not FAL_KEY or not HAS_FAL:
                print("  ⚠️ Fal.ai not configured")
                return None
            
            print(f"  🎭 Starting Fal.ai face swap...")
            
            # Set API key
            os.environ["FAL_KEY"] = FAL_KEY
            
            # Use simple face-swap
            handler = fal_client.submit(
                "fal-ai/face-swap",
                arguments={
                    "base_image_url": target_image_b64,
                    "swap_image_url": face_image_b64
                }
            )
            
            print(f"  ⏳ Waiting for Fal.ai...")
            
            result = handler.get()
            
            if result and 'image' in result:
                output_url = result['image']['url']
                
                # Download result
                req = urllib.request.Request(
                    output_url,
                    headers={'User-Agent': 'Mozilla/5.0'}
                )
                
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                
                with urllib.request.urlopen(req, timeout=60, context=ctx) as response:
                    img_data = response.read()
                
                img_b64 = base64.b64encode(img_data).decode()
                print(f"  ✅ Fal.ai face swap succeeded!")
                return f"data:image/jpeg;base64,{img_b64}"
            
            print(f"  ⚠️ Fal.ai: No output")
            return None
            
        except Exception as e:
            print(f"  ⚠️ Fal.ai error: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def apply_instant_id(self, target_image_b64, face_image_b64):
        """Face swap with working Replicate model"""
        try:
            if not REPLICATE_API_TOKEN:
                print("  ⚠️ No Replicate token")
                return None
            
            print(f"  🎭 Starting Face Swap...")
            
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            # Ensure data URIs
            if not target_image_b64.startswith('data:'):
                target_image_b64 = f"data:image/jpeg;base64,{target_image_b64}"
            
            if not face_image_b64.startswith('data:'):
                face_image_b64 = f"data:image/jpeg;base64,{face_image_b64}"
            
            # Use simpler face swap - just swap the prediction endpoint
            swap_data = {
                "input": {
                    "target_image": target_image_b64,
                    "swap_image": face_image_b64
                }
            }
            
            headers = {
                'Authorization': f'Token {REPLICATE_API_TOKEN}',
                'Content-Type': 'application/json'
            }
            
            # Try lucataco/faceswap - more reliable
            req = urllib.request.Request(
                'https://api.replicate.com/v1/models/lucataco/faceswap/predictions',
                data=json.dumps(swap_data).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=30, context=ctx) as response:
                result = json.loads(response.read().decode('utf-8'))
                pred_id = result['id']
            
            print(f"  ⏳ Face swap processing... ({pred_id})")
            
            # Poll for result
            for attempt in range(60):
                time.sleep(2)
                
                check_req = urllib.request.Request(
                    f'https://api.replicate.com/v1/predictions/{pred_id}',
                    headers=headers
                )
                
                with urllib.request.urlopen(check_req, timeout=30, context=ctx) as check_resp:
                    check_result = json.loads(check_resp.read().decode('utf-8'))
                    
                    status = check_result['status']
                    
                    if status == 'succeeded':
                        output_url = check_result['output']
                        
                        # Download
                        img_req = urllib.request.Request(output_url, headers={'User-Agent': 'Mozilla/5.0'})
                        with urllib.request.urlopen(img_req, timeout=60, context=ctx) as img_resp:
                            img_data = img_resp.read()
                        
                        img_b64 = base64.b64encode(img_data).decode()
                        print(f"  ✅ Face swap succeeded!")
                        return f"data:image/jpeg;base64,{img_b64}"
                    
                    elif status == 'failed':
                        error = check_result.get('error', 'Unknown')
                        print(f"  ❌ Face swap failed: {error}")
                        return None
            
            print(f"  ⏱️ Face swap timeout")
            return None
            
        except Exception as e:
            print(f"  ⚠️ Face swap error: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
        """מוסיף פנים של ילד לתמונה עם InstantID"""
        try:
            if not REPLICATE_API_TOKEN:
                print("  ⚠️ No Replicate token")
                return None
            
            print(f"  🔄 Starting InstantID...")
            
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            # InstantID expects data URIs
            if not target_image_b64.startswith('data:'):
                target_image_b64 = f"data:image/jpeg;base64,{target_image_b64}"
            
            if not face_image_b64.startswith('data:'):
                face_image_b64 = f"data:image/jpeg;base64,{face_image_b64}"
            
            instant_id_data = {
                "input": {
                    "image": target_image_b64,
                    "face_image": face_image_b64,
                    "prompt": "high quality children's book illustration, colorful, friendly, detailed face",
                    "negative_prompt": "ugly, distorted, low quality, blurry, bad anatomy, scary",
                    "num_steps": 20,
                    "guidance_scale": 5.0,
                    "ip_adapter_scale": 0.8,
                    "seed": 42
                }
            }
            
            headers = {
                'Authorization': f'Token {REPLICATE_API_TOKEN}',
                'Content-Type': 'application/json'
            }
            
            # Use the correct InstantID model
            req = urllib.request.Request(
                'https://api.replicate.com/v1/models/zsxkib/instant-id/predictions',
                data=json.dumps(instant_id_data).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=30, context=ctx) as response:
                result = json.loads(response.read().decode('utf-8'))
                pred_id = result['id']
            
            print(f"  ⏳ Waiting for InstantID (prediction: {pred_id})...")
            
            # Wait for completion
            for attempt in range(60):
                time.sleep(2)
                
                check_req = urllib.request.Request(
                    f'https://api.replicate.com/v1/predictions/{pred_id}',
                    headers=headers
                )
                
                with urllib.request.urlopen(check_req, timeout=30, context=ctx) as check_resp:
                    check_result = json.loads(check_resp.read().decode('utf-8'))
                    
                    status = check_result['status']
                    
                    if status == 'succeeded':
                        output_url = check_result['output']
                        
                        # Download result
                        if isinstance(output_url, list) and len(output_url) > 0:
                            output_url = output_url[0]
                        
                        img_req = urllib.request.Request(output_url, headers={'User-Agent': 'Mozilla/5.0'})
                        with urllib.request.urlopen(img_req, timeout=60, context=ctx) as img_resp:
                            img_data = img_resp.read()
                        
                        img_b64 = base64.b64encode(img_data).decode()
                        print(f"  ✅ InstantID succeeded!")
                        return f"data:image/jpeg;base64,{img_b64}"
                    
                    elif status == 'failed':
                        error = check_result.get('error', 'Unknown error')
                        print(f"  ❌ InstantID failed: {error}")
                        return None
            
            print(f"  ⏱️ InstantID timeout")
            return None
            
        except Exception as e:
            print(f"  ⚠️ InstantID error: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def translate_to_english(self, hebrew_text):
        """תרגום תיאור תמונה מעברית לאנגלית - מודע להקשר של ספרי ילדים"""
        try:
            if not CLAUDE_API_KEY:
                return hebrew_text  # Fallback
            
            prompt = f"""You are translating a scene description for a children's book illustration from Hebrew to English.

Hebrew description: "{hebrew_text}"

CRITICAL translation rules:
1. This is a CHILDREN'S BOOK scene - translate concretely and literally
2. Watch for animal body parts - translate them EXACTLY:
   - "חדק" = "trunk" (elephant's trunk) - NEVER "snake"!
   - "זנב" = "tail"
   - "כנף" = "wing"
   - "טלף" = "hoof"
   - "קרן" = "horn"
3. If an animal is mentioned, ALWAYS name the animal explicitly in English
4. Translate every object and creature mentioned - don't drop anything
5. Be vivid and specific so an illustrator can draw it accurately

Return ONLY the English translation, no explanations."""
            
            claude_request = {
                "model": "claude-sonnet-4-5",
                "max_tokens": 300,
                "messages": [{"role": "user", "content": prompt}]
            }
            
            headers = {
                'Content-Type': 'application/json',
                'x-api-key': CLAUDE_API_KEY,
                'anthropic-version': '2023-06-01'
            }
            
            req = urllib.request.Request(
                CLAUDE_API_URL,
                data=json.dumps(claude_request).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                response_data = json.loads(response.read().decode('utf-8'))
                english_text = response_data['content'][0]['text'].strip()
                print(f"  🌐 Translated: {english_text[:60]}...")
                return english_text
                
        except Exception as e:
            print(f"  ⚠️ Translation failed: {str(e)}, using original")
            return hebrew_text
    
    def _story_to_image_description(self, hebrew_story_text, character_bible=None):
        """
        🎯 ממיר טקסט סיפור בעברית לתיאור תמונה באנגלית.
        
        זה שונה מ-translate_to_english:
        - translate_to_english: תרגום ישר של תיאור תמונה
        - _story_to_image_description: מתחקר טקסט סיפור ומחזיר תיאור ויזואלי בלבד
        
        character_bible: מילון {שם: תיאור אנגלי} - עוזר לזהות דמויות בעלות שם.
        
        דוגמה:
        טקסט: "ציפור צהובה התקרבה לדולב והגישה לו פרח אדום"
        חוזר: "yellow bird offering red flower, garden, sunny day"
        """
        try:
            if not CLAUDE_API_KEY:
                return hebrew_story_text
            
            # 🔑 בניית הקשר דמויות - אם יש Character Bible
            character_context = ""
            if character_bible:
                lines = []
                for name, desc in character_bible.items():
                    lines.append(f'- "{name}" is: {desc}')
                if lines:
                    character_context = (
                        "\n\nKNOWN CHARACTERS (use these descriptions if the name appears):\n"
                        + "\n".join(lines)
                        + "\n(If the text mentions a character name, use its full description above!)"
                    )
            
            prompt = f"""Convert this Hebrew children's story sentence into an English image description (15-25 words).

CRITICAL RULES:
1. Describe what should be VISUALLY in the image (scene, action, objects, creatures)
2. DO NOT describe the child's appearance (hair, eyes, age, clothes) - we have a special model
3. DO NOT mention the child's name
4. INCLUDE every animal, object, and creature mentioned in the text - don't drop anything!

⚠️ ANIMAL BODY PARTS - translate EXACTLY:
- "חדק" = "trunk" (elephant trunk) - NEVER translate as "snake"!
- "זנב" = "tail",  "כנף" = "wing",  "טלף" = "hoof",  "קרן" = "horn"
- When an animal is mentioned, NAME the animal explicitly (elephant, dog, bird...){character_context}

Hebrew text: "{hebrew_story_text}"

Examples of good descriptions:
- "yellow bird offering red flower, garden, sunny day"
- "large grey elephant wrapping its trunk gently around child, jungle background"
- "small brown puppy jumping near child on green grass, afternoon light"
- "reaching up toward the moon, starry night sky"

Return ONLY the English description, nothing else."""
            
            claude_request = {
                "model": "claude-sonnet-4-5",
                "max_tokens": 100,
                "messages": [{"role": "user", "content": prompt}]
            }
            
            headers = {
                'Content-Type': 'application/json',
                'x-api-key': CLAUDE_API_KEY,
                'anthropic-version': '2023-06-01'
            }
            
            req = urllib.request.Request(
                CLAUDE_API_URL,
                data=json.dumps(claude_request).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                response_data = json.loads(response.read().decode('utf-8'))
                description = response_data['content'][0]['text'].strip()
                print(f"  🎨 Image description: {description}")
                return description
                
        except Exception as e:
            print(f"  ⚠️ Story-to-image conversion failed: {str(e)}, falling back to translation")
            return self.translate_to_english(hebrew_story_text)
    
    def generate_image_flux_with_face(self, prompt, child_photo=None):
        """יצירת תמונה עם FLUX + InstantID - הילד מצוייר באיור!"""
        try:
            if not FAL_KEY or not HAS_FAL:
                raise Exception('Fal.ai not configured')
            
            print(f"  🎨 FLUX + InstantID...")
            
            # Translate Hebrew to English if needed
            if any(ord(c) > 127 for c in prompt):
                prompt = self.translate_to_english(prompt)
            
            # FLUX prompt - emphasize illustration style
            full_prompt = f"{prompt}, children's book illustration style, colorful, friendly, warm, high quality, professional illustration"
            
            negative_prompt = "realistic photo, photographic, multiple people, crowd, side view, back view, profile view, hidden face, blurry, low quality"
            
            print(f"  📝 Prompt: {full_prompt[:80]}...")
            
            # Set API key
            os.environ["FAL_KEY"] = FAL_KEY
            
            # Note: InstantID requires specific Replicate model access
            # For now, using FLUX + Face Swap as reliable fallback
            # TODO: Get proper InstantID model access from Replicate
            
            # Fallback: FLUX + Face Swap
            handler = fal_client.submit(
                "fal-ai/flux/dev",
                arguments={
                    "prompt": full_prompt,
                    "image_size": "landscape_4_3",
                    "num_inference_steps": 28,
                    "guidance_scale": 3.5,
                    "num_images": 1,
                    "enable_safety_checker": False,
                    "negative_prompt": negative_prompt
                }
            )
            
            print(f"  ⏳ Waiting for FLUX...")
            
            result = handler.get()
            
            if result and 'images' in result and len(result['images']) > 0:
                output_url = result['images'][0]['url']
                
                # Download
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                
                req = urllib.request.Request(
                    output_url,
                    headers={'User-Agent': 'Mozilla/5.0'}
                )
                
                with urllib.request.urlopen(req, timeout=60, context=ctx) as response:
                    img_data = response.read()
                
                img_b64 = base64.b64encode(img_data).decode()
                image_data = f"data:image/jpeg;base64,{img_b64}"
                
                print(f"  ✅ FLUX done! ({len(img_data)} bytes)")
                
                # Apply face swap if child photo provided
                if child_photo:
                    print(f"  👤 Applying face swap...")
                    face_swapped = self.apply_fal_face_swap(image_data, child_photo)
                    if face_swapped:
                        print(f"  ✅ Child's face added to image!")
                        return face_swapped
                    else:
                        print(f"  ⚠️ Face swap failed, using original FLUX image")
                
                return image_data
            
            raise Exception("No output from FLUX")
            
        except Exception as e:
            print(f"  ⚠️ Image generation error: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
            
            # Fallback: Regular FLUX without face reference
            handler = fal_client.submit(
                "fal-ai/flux/dev",
                arguments={
                    "prompt": full_prompt,
                    "image_size": "landscape_4_3",
                    "num_inference_steps": 28,
                    "guidance_scale": 3.5,
                    "num_images": 1,
                    "enable_safety_checker": False
                }
            )
            
            print(f"  ⏳ Waiting for FLUX...")
            
            result = handler.get()
            
            if result and 'images' in result and len(result['images']) > 0:
                output_url = result['images'][0]['url']
                
                # Download
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                
                req = urllib.request.Request(
                    output_url,
                    headers={'User-Agent': 'Mozilla/5.0'}
                )
                
                with urllib.request.urlopen(req, timeout=60, context=ctx) as response:
                    img_data = response.read()
                
                img_b64 = base64.b64encode(img_data).decode()
                print(f"  ✅ FLUX done! ({len(img_data)} bytes)")
                return f"data:image/jpeg;base64,{img_b64}"
            
            raise Exception("No output from FLUX")
            
        except Exception as e:
            print(f"  ⚠️ FLUX error: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def generate_image_leonardo(self, prompt, character_reference=None):
        """יוצר תמונה עם Leonardo"""
        try:
            if not LEONARDO_API_KEY:
                raise Exception('Leonardo API key missing')
            
            if character_reference:
                print(f"  🎨 Leonardo (with character reference)...")
            else:
                print(f"  🎨 Leonardo...")
            
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            # Translate Hebrew to English if needed
            if any(ord(c) > 127 for c in prompt):  # Contains non-ASCII (Hebrew)
                prompt = self.translate_to_english(prompt)
            
            # Balanced prompt - clear facial features for face swap while maintaining illustration style
            full_prompt = f"{prompt}, illustrated children's book style, character with clear visible face and distinct facial features, expressive friendly eyes, recognizable human-like face, colorful vibrant illustration, warm and inviting, professional children's book art, digital illustration"
            
            negative_prompt = "no face, hidden face, side view, back view, abstract, overly simplified, stick figure, blurry, distorted, scary, dark, photorealistic, realistic photo"
            
            gen_data = {
                "prompt": full_prompt,
                "negative_prompt": negative_prompt,
                "modelId": "6bef9f1b-29cb-40c7-b9df-32b51c1f67d3",
                "width": 1024,
                "height": 1024,
                "num_images": 1,
                "seed": 123456789,
                "num_inference_steps": 30,  # ← Balanced detail
                "guidance_scale": 7.5,  # ← Balanced adherence
                "presetStyle": "ILLUSTRATION"
            }
            
            headers = {
                'Authorization': f'Bearer {LEONARDO_API_KEY}',
                'Content-Type': 'application/json'
            }
            
            req = urllib.request.Request(
                'https://cloud.leonardo.ai/api/rest/v1/generations',
                data=json.dumps(gen_data).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=30, context=ctx) as response:
                result = json.loads(response.read().decode('utf-8'))
                gen_id = result['sdGenerationJob']['generationId']
            
            # Wait for completion
            for _ in range(60):
                time.sleep(1)
                
                check_req = urllib.request.Request(
                    f'https://cloud.leonardo.ai/api/rest/v1/generations/{gen_id}',
                    headers=headers
                )
                
                with urllib.request.urlopen(check_req, timeout=30, context=ctx) as check_resp:
                    check_result = json.loads(check_resp.read().decode('utf-8'))
                    
                    if check_result['generations_by_pk']['status'] == 'COMPLETE':
                        img_url = check_result['generations_by_pk']['generated_images'][0]['url']
                        
                        # Download
                        img_req = urllib.request.Request(img_url, headers={'User-Agent': 'Mozilla/5.0'})
                        with urllib.request.urlopen(img_req, timeout=60, context=ctx) as img_resp:
                            img_data = img_resp.read()
                        
                        img_b64 = base64.b64encode(img_data).decode()
                        print(f"  ✅ Done ({len(img_data)} bytes)")
                        
                        return f"data:image/jpeg;base64,{img_b64}"
            
            raise Exception("Timeout")
            
        except Exception as e:
            print(f"  ⚠️  Leonardo error: {str(e)}")
            return None
    
    def generate_image_pollinations(self, prompt):
        """יוצר תמונה עם Pollinations"""
        try:
            import urllib.parse
            
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            full_prompt = f"{prompt}, children's book illustration, colorful"
            encoded = urllib.parse.quote(full_prompt)
            url = f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=1024&nologo=true"
            
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            
            with urllib.request.urlopen(req, timeout=90, context=ctx) as response:
                img_data = response.read()
            
            img_b64 = base64.b64encode(img_data).decode()
            return f"data:image/jpeg;base64,{img_b64}"
            
        except Exception as e:
            print(f"  ⚠️  Pollinations error: {str(e)}")
            return None
    
    def generate_with_trained_model(self, prompt, model_id):
        """יוצר תמונה עם המודל המאומן!"""
        try:
            if not REPLICATE_API_TOKEN:
                raise Exception('Replicate API token missing')
            
            print(f"  🤖 Using trained model...")
            
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            # Enhanced prompt for children's books
            full_prompt = f"{prompt}, children's book illustration style, colorful, friendly, warm and inviting, storybook art, high quality"
            
            prediction_data = {
                "version": model_id,
                "input": {
                    "prompt": full_prompt,
                    "num_outputs": 1,
                    "aspect_ratio": "1:1",
                    "output_format": "jpg",
                    "output_quality": 90
                }
            }
            
            headers = {
                'Authorization': f'Token {REPLICATE_API_TOKEN}',
                'Content-Type': 'application/json'
            }
            
            req = urllib.request.Request(
                'https://api.replicate.com/v1/predictions',
                data=json.dumps(prediction_data).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=30, context=ctx) as response:
                result = json.loads(response.read().decode('utf-8'))
                prediction_id = result['id']
            
            # Wait for completion
            for _ in range(60):
                time.sleep(2)
                
                check_req = urllib.request.Request(
                    f'https://api.replicate.com/v1/predictions/{prediction_id}',
                    headers=headers
                )
                
                with urllib.request.urlopen(check_req, timeout=30, context=ctx) as check_resp:
                    check_result = json.loads(check_resp.read().decode('utf-8'))
                    
                    if check_result['status'] == 'succeeded':
                        output_url = check_result['output'][0] if isinstance(check_result['output'], list) else check_result['output']
                        
                        # Download image
                        img_req = urllib.request.Request(output_url, headers={'User-Agent': 'Mozilla/5.0'})
                        with urllib.request.urlopen(img_req, timeout=60, context=ctx) as img_resp:
                            img_data = img_resp.read()
                        
                        img_b64 = base64.b64encode(img_data).decode()
                        print(f"  ✅ Image with trained model received!")
                        
                        return f"data:image/jpeg;base64,{img_b64}"
                    
                    elif check_result['status'] == 'failed':
                        raise Exception(f"Prediction failed: {check_result.get('error')}")
            
            raise Exception("Timeout waiting for trained model")
            
        except Exception as e:
            print(f"  ⚠️ Trained model error: {str(e)}")
            # Fallback to regular generation
            print(f"  ⚠️ Falling back to Leonardo...")
            return self.generate_image_leonardo(prompt)
    
    def apply_face_swap(self, target_image_b64, source_face_b64):
        """החלפת פנים עם Replicate"""
        try:
            if not REPLICATE_API_TOKEN:
                return None
            
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            swap_data = {
                "version": "278a81e7ebb22db98bcba54de985d22cc1abeead2754eb1f2af717247be69b34",
                "input": {
                    "target_image": target_image_b64,
                    "swap_image": source_face_b64
                }
            }
            
            headers = {
                'Authorization': f'Token {REPLICATE_API_TOKEN}',
                'Content-Type': 'application/json'
            }
            
            req = urllib.request.Request(
                'https://api.replicate.com/v1/predictions',
                data=json.dumps(swap_data).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=30, context=ctx) as response:
                result = json.loads(response.read().decode('utf-8'))
                pred_id = result['id']
            
            # Wait for result
            for _ in range(60):
                time.sleep(1)
                
                check_req = urllib.request.Request(
                    f'https://api.replicate.com/v1/predictions/{pred_id}',
                    headers=headers
                )
                
                with urllib.request.urlopen(check_req, timeout=30, context=ctx) as check_resp:
                    check_result = json.loads(check_resp.read().decode('utf-8'))
                    
                    if check_result['status'] == 'succeeded':
                        output_url = check_result['output']
                        
                        # Download
                        img_req = urllib.request.Request(output_url, headers={'User-Agent': 'Mozilla/5.0'})
                        with urllib.request.urlopen(img_req, timeout=60, context=ctx) as img_resp:
                            img_data = img_resp.read()
                        
                        img_b64 = base64.b64encode(img_data).decode()
                        return f"data:image/jpeg;base64,{img_b64}"
                    
                    elif check_result['status'] == 'failed':
                        return None
            
            return None
            
        except Exception as e:
            print(f"  ⚠️  Face swap error: {str(e)}")
            return None
    
    def build_story_prompt(self, data):
        """בונה prompt ל-Claude"""
        theme_names = {
            'animals': 'חיות וטבע',
            'family': 'משפחה ואהבה',
            'space': 'חלל וכוכבים',
            'magic': 'קסם ופנטזיה'
        }
        
        style_names = {
            'funny': 'מצחיק',
            'educational': 'חינוכי',
            'adventure': 'הרפתקאות',
            'bedtime': 'רגוע לפני שינה'
        }
        
        # 🎨 v5 (2026-09-26): הנחיות טון ספציפיות לכל סגנון כתיבה
        # ⚠️ חשוב: לא לכלול סימני פיסוק מיוחדים או מירכאות שיכולים לבלבל את Claude ב-JSON output
        style_instructions = {
            'funny': 'הסיפור צריך להיות מלא הומור, מצבים משעשעים, ומילים כיפיות. הקורא צריך לחייך ולצחוק כמה פעמים.',
            'educational': 'הסיפור צריך ללמד ערך מוסרי ברור - למשל שיתוף, אומץ, נדיבות, חברות, סבלנות או אכפתיות. הערך צריך להיות שזור בעלילה בצורה טבעית, לא מטיף - הילד לומד דרך החוויה.',
            'adventure': 'הסיפור צריך להיות מלא הרפתקה מרגשת - אתגרים, מקומות חדשים לגלות, פתרון בעיות, וגילויים מפתיעים. הקצב מהיר עם סוף מנצח.',
            'bedtime': 'הסיפור צריך להיות עדין ומרגיע - מתאים כסיפור לפני שינה. הטון רך, המצבים חמים ובטוחים, והסוף מרגיע. בלי הפתעות דרמטיות.'
        }
        
        # 📖 v5.13 (2026-12-08): scaled up to match real children's book lengths.
        # Research reference: "פלוטו", "הבית של יעל" and most modern Israeli
        # picture books are 24-30 pages. 8 pages felt like a brochure.
        # Trade-offs per age (each page ≈ 15s and ≈ $0.034 with Nano Banana):
        #   0-2:  12 pages → ~3 min, $0.40 (board-book length, 1 sentence each)
        #   3-5:  20 pages → ~5 min, $0.68 (standard picture book)
        #   6-8:  24 pages → ~6 min, $0.82 (classic "פלוטו" length)
        #   9-12: 28 pages → ~7 min, $0.95 (early chapter book)
        # The async polling (v5.7) tolerates the longer wait; frontend
        # maxWaitMs raised to 15 min in v5.13 to cover the biggest case.
        pages_by_age = {
            '0-2': '12',
            '3-5': '20',
            '6-8': '24',
            '9-12': '28'
        }

        # 🎨 v5.9 (2026-11-19): explicit text-length guidance per age.
        # Without this, Claude defaults to ~1 short sentence per page, which
        # feels thin. These values match typical picture-book / early-reader
        # conventions and scale naturally with age.
        text_length_by_age = {
            '0-2': 'משפט אחד פשוט וקצר, 10-20 מילים. מילים בסיסיות וחזרה על צליל שמופיע קודם זה טוב.',
            '3-5': '2-3 משפטים, 30-50 מילים לעמוד. משפטים קצרים וברורים, קצב נעים לקריאה בקול.',
            '6-8': '3-5 משפטים, 60-100 מילים לעמוד. אוצר מילים עשיר יותר, אפשר דיאלוג פשוט.',
            '9-12': '4-6 משפטים, 100-150 מילים לעמוד. דיאלוג, תיאור, פנימיות של הדמות.'
        }

        pages = pages_by_age.get(data.get('childAge', '3-5'), '1')
        text_length = text_length_by_age.get(data.get('childAge', '3-5'), text_length_by_age['3-5'])
        theme = theme_names.get(data.get('theme', ''), 'הרפתקאות')
        style = style_names.get(data.get('style', ''), 'מצחיק')
        style_instruction = style_instructions.get(data.get('style', ''), style_instructions['funny'])

        # 🎯 NEW: בדיקה אם משתמשים ב-LoRA - אם כן, נשנה את הוראות התמונות
        use_lora = bool(data.get('use_lora') and data.get('trigger_word'))

        prompt = f"""צור סיפור ילדים בעברית:

שם: {data.get('childName', 'ילד')}
גיל: {data.get('childAge', '3-5')}
מגדר: {'בת' if data.get('childGender') == 'girl' else 'בן'}
נושא: {theme}
סגנון: {style}
אורך: {pages} עמודים

🎨 הוראות סגנון כתיבה:
{style_instruction}

📏 אורך הטקסט בכל עמוד: {text_length}
"""
        
        if data.get('customInput'):
            prompt += f"פרטים: {data['customInput']}\n"
        
        # 🎯 שתי גרסאות שונות של הוראות תיאור התמונה - תלוי אם יש LoRA
        if use_lora:
            # 🎓 גרסה ל-LoRA: Character Bible + הוראות מחמירות לדמות יחידה
            prompt += """
חשוב מאוד! הוראות לכתיבת הסיפור:

📖 שלב ראשון - Character Bible (מילון דמויות):
לפני העמודים, צור מילון של כל הדמויות (מלבד הילד הראשי).
לכל דמות נוספת (חבר, חיה, יצור) - תן תיאור באנגלית קבוע ומפורט שיופיע בכל הספר.

⚠️⚠️ התיאור חייב להיות מאוד ספציפי - זו הסיבה #1 לחוסר אחידות!
חובה שכל תיאור חיה יכלול את 5 המרכיבים האלה, בסדר הזה:
1. גזע/מין מדויק - חובה! בלי גזע הכלב ייראה שונה לגמרי בכל עמוד.
   (golden retriever / chocolate labrador / beagle / cocker spaniel)
   ❌ אסור "dog" / "puppy" כללי - חייב גזע אמיתי.
   🐘 לחיות אקזוטיות: ציין את המין המדויק -
   "an African elephant" (אפריקאי - אוזניים גדולות, חיוורות יותר) או
   "an Asian elephant" (אסיאתי - אוזניים קטנות, גוף כהה יותר) -
   אחד מהם בלבד, ולעולם לא לערבב! בחר אחד וחזור עליו בכל עמוד.
2. צבע פרווה/עור מדויק (chocolate brown / golden / grey)
3. גודל (small / medium-sized / large / huge)
4. אורך וסוג פרווה/עור (short smooth coat / long fluffy coat / thick grey skin)
   ⚠️ קריטי! אם לא תציין - החיה תקבל מראה שונה בכל עמוד.
5. מאפיינים ייחודיים קבועים (floppy ears, blue collar, white tusks)
   ⚠️ אסור להזכיר סימני קישוט (פרחים בראש, צבעים כתומים על האוזניים, ורוד)
   אלא אם הם חלק קבוע של החיה. אחרת ייווצרו סימני קישוט שונים בכל עמוד!

דוגמה טובה (כלב): "a medium-sized chocolate labrador retriever, 
short smooth chocolate-brown coat, floppy ears, dark brown eyes, 
a blue collar with a gold tag"
דוגמה טובה (פיל): "a large adult African elephant, thick grey skin,
big wide flat ears, two short white tusks, long curling trunk,
NO decorative markings on ears, plain natural grey color"
דוגמה טובה (קוף): "a small brown spider monkey, fluffy brown fur,
long curling tail, small round monkey face with dark eyes,
animal monkey appearance (NOT human face), pink animal nose"
דוגמה רעה: "a small brown dog with floppy ears" 
(אין גזע! אין סוג פרווה! - ייצא כלב אחר בכל עמוד!)
דוגמה רעה: "a friendly elephant" 
(לא ברור איזה סוג פיל - יצא שונה בכל עמוד!)

🔒 כלל ברזל: ברגע שבחרת גזע + צבע + סוג פרווה לדמות - 
הם נעולים. אסור לשנות מילה. אותו תיאור מדויק חוזר בכל עמוד.

🐒 קוף, חיה דמוית-אדם: זהירות מיוחדת! קוף הוא חיה, לא אדם.
התיאור חייב להדגיש: "animal monkey appearance, animal face, NOT human face,
fluffy fur body, not wearing clothes". אחרת המודל עלול לצייר ילד-קוף.

🚫 כללים קריטיים:
1. אל תתאר את הילד הראשי בכלל - יש לו מודל מאומן!
2. דמויות אחרות חייבות להיות בעלות תיאור באנגלית מפורט וספציפי
3. לכל סצנה - בחר אם הילד לבד או עם דמות אחת אחרת (לא יותר!)
4. חיות לא לובשות בגדים! אל תזכיר ביגוד עבור חיות.

🔑 כלל זהב - דמויות בעלות שם:
אם דמות יש לה שם (למשל "פיצי הפיל", "פליק הכלב", "סבא מיכה", "סבתא רמית") -
בכל עמוד שהיא מופיעה, ה-illustration חייב לכלול תיאור מלא שלה!

🧓 חשוב במיוחד - בני אדם בעלי שם (סבא, סבתא, אמא, אבא, חברים):
חובה להכניס אותם ל-Character Bible עם תיאור מפורט וקבוע:
- סבא: "an elderly man, short grey hair, white beard, glasses,
  warm friendly face, green shirt"
- סבתא: "an elderly woman, short white wavy hair, kind gentle face, apron"
התיאור חייב להיות זהה בכל עמוד - אחרת סבא ייראה אדם אחר בכל עמוד!

❌ טעות נפוצה (בני אדם):
   text="סבא מיכה צוחק" / illustration="grandfather laughing"  ✗
   (כללי מדי - סבא ייראה שונה בכל עמוד!)
✅ נכון:
   Character Bible: "סבא מיכה" = "an elderly man with short grey hair
   and white beard, glasses, warm smile"
   ובכל עמוד שמופיע סבא - משתמשים בתיאור המלא הזה.

❌ טעות נפוצה (חיות):
   text="פיצי חיבק את דולב" / illustration="pitzi hugging child"  ✗
✅ נכון: illustration="the elephant hugging the child with its trunk"

📌 חוק: ב-illustration תמיד תכתוב תיאור מלא (elderly man with grey beard /
   golden retriever dog), אף פעם לא רק שם פרטי (סבא מיכה / פליק).

🚨 מניעת שכפול הילד:
אם בעמוד מופיעים הילד + דמויות נוספות (סבא, חבר) - ודא ש-illustration
מתאר את הילד פעם אחת בלבד. אל תכתוב "children" ברבים. תמיד "the child"
(יחיד) + הדמויות הנוספות בנפרד.

⭐ הכלל הכי חשוב - סנכרון טקסט-תמונה:
כל יצור, חיה, אובייקט או אלמנט שמוזכר ב-text (העברית)
חייב להופיע גם ב-illustration (האנגלית)!

דוגמה:
❌ טעות: text="הפיל חיבק את דולב בחדק" / illustration="hugging in jungle"
   (אין פיל בתיאור! התמונה תצא בלי פיל!)
✅ נכון: text="הפיל חיבק את דולב בחדק" / illustration="a large grey elephant 
   wrapping its trunk around the child, jungle background"

לפני שאתה כותב illustration - עבור על ה-text ושאל:
"אילו דברים מוזכרים? פיל? עץ? כדור? כולם חייבים להיות ב-illustration!"

⚠️ זהירות עם איברי גוף של חיות - תרגם נכון לאנגלית:
- חדק של פיל = "elephant trunk" (לא snake! לא נחש!)
- זנב = "tail",  כנף = "wing",  טלף = "hoof",  קרן = "horn"
- תמיד תכתוב את שם החיה במפורש: "elephant", "dog", "lion"
דוגמה: "הפיל הרים את דולב בחדק" → "an elephant lifting the child with its trunk"
(שים לב: trunk, ולא snake!)

📝 מבנה הסיפור:
- text (עברית): טקסט מתאים לגיל
- illustration (אנגלית): description שכולל את כל האלמנטים מהטקסט (15-25 words)

⚠️ כללים לתיאור תמונה:
✓ אם רק הילד בסצנה: "alone, [scene with all objects], medium shot"
✓ אם יש דמות/חיה: "with [full description], [scene with all objects]"
✗ אל תתאר את הילד: "boy with brown hair", "wearing blue" - אסור!
✗ אל תכתוב "another child" / "second kid" - גורם לשכפול פנים!
✗ אל תשכח אף יצור/אובייקט שמוזכר בטקסט!

📏 סוג צילום - השתמש ב-"medium shot" ברוב העמודים:
- "medium shot" - הילד נראה מהמותניים ומעלה (מומלץ ברירת מחדל)
- "wide shot" - סצנה מלאה (טוב לעמודי פתיחה/סיום)
- הימנע מ-"close-up" קיצוני - זה גורם לסגנון לא עקבי בין עמודים

✅ דוגמאות טובות:
   "alone, joyful in colorful zoo with lions and giraffes, medium shot, sunny day"
   "with a large grey elephant lifting the child with its trunk, jungle, wide shot"
   "alone, holding a red balloon, reaching toward a yellow butterfly, green park, medium shot"

❌ דוגמאות רעות:
   "with another child" → גורם לכפילות פנים!
   "playing happily" → איפה הפיל/הכלב שמוזכר בטקסט?!
   "A boy wearing green" → תיאור מיותר ואסור של הילד

פורמט JSON מדויק:
{
  "characters": [
    {
      "name": "פליק",
      "english_description": "a medium-sized chocolate labrador retriever, short smooth chocolate-brown coat, floppy ears, dark brown eyes, a blue collar with a gold tag",
      "type": "dog"
    }
  ],
  "pages": [
    {
      "text": "הטקסט בעברית...",
      "illustration": "alone, playing in colorful zoo with lions, joyful, close-up shot",
      "characters_in_scene": []
    },
    {
      "text": "דולב פגש את פליק הכלב ליד עץ גדול...",
      "illustration": "with the dog flick beside a big oak tree, green garden, sunny afternoon",
      "characters_in_scene": ["פליק"]
    }
  ]
}

חשוב: אם characters ריק - הילד לבד בכל הסיפור (פשוט יותר ובטוח יותר).
זכור: כל מה שבטקסט - חייב להיות גם בתיאור התמונה!

⚠️⚠️⚠️ חוקי JSON קריטיים - חובה לעקוב אחריהם! ⚠️⚠️⚠️
1. השתמש רק במירכאות רגילות " (0x22) - לא " ולא " (curly quotes)
2. לדיאלוגים בעברית - השתמש בגרשיים בעברית '' או ' לא ב-" (המירכאות של המחרוזת)
   ✅ נכון: "text": "אמר דולב: 'שלום!'"
   ❌ אסור: "text": "אמר דולב: "שלום!""
3. אין newlines בתוך מחרוזות! רק \\n מפורש
4. השתמש בגרש בודד ' לתחילת ולסוף ציטוט, לא במירכאות כפולות
5. הסיפור צריך להיות ב-JSON תקין 100% - שים לב לפסיקים, סוגריים
6. אל תשים פסיק אחרי הפריט האחרון ב-array או object
"""
        else:
            # גרסה רגילה: תיאור מפורט (לFLUX רגיל)
            prompt += """
חשוב מאוד!
1. הטקסט (text) בעברית בלבד!
2. תיאור התמונה (illustration) גם בעברית!
3. תאר דמויות באופן עקבי בכל העמודים
4. דוגמה: "ילד בן 4 עם שיער קצר וחום לובש חולצה כחולה..."

פורמט JSON:
{
  "pages": [
    {
      "text": "הטקסט בעברית כאן...",
      "illustration": "ילד בן 4 עם שיער קצר חום עומד בגן חיות צבעוני..."
    }
  ]
}
"""
        return prompt
    
    def handle_test_pulid(self):
        """
        🧪 POC: בדיקת PuLID-Flux לשמירת זהות בלי אימון.
        
        מקבל: child_image (base64), prompt, start_step (0-4)
        מחזיר: image_url, time_taken, cost_estimate
        
        מטרה: לבדוק אם PuLID יכול להחליף את ה-LoRA הנוכחי שלנו.
        אם זה עובד טוב, נטמיע במקום LoRA training (שלוקח 25 דק' + $0.80).
        """
        try:
            if not HAS_REPLICATE:
                raise Exception('Replicate not configured')
            
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            child_image_b64 = data.get('child_image')  # base64 data URL
            prompt = data.get('prompt', '').strip()
            start_step = data.get('start_step', 0)  # 0-1 לסטיילים, 4 לריאליסטי
            true_cfg = data.get('true_cfg', 1.0)  # 1.0 = fake CFG (default). מעל = true CFG
            
            if not child_image_b64:
                raise Exception('Missing child_image (base64 data URL required)')
            if not prompt:
                raise Exception('Missing prompt')
            
            # 🖼️ שמירה זמנית של התמונה ל-disk (Replicate צריך URL ציבורי)
            print(f"\n🧪 PuLID POC starting")
            print(f"   prompt: {prompt[:80]}...")
            print(f"   start_step: {start_step}, true_cfg: {true_cfg}")
            
            # 🖼️ פיענוח ה-base64 ושמירה ל-Cloudinary
            import base64 as _b64
            import cloudinary.uploader
            
            # מסיר את ה-prefix אם קיים: "data:image/jpeg;base64,..."
            if ',' in child_image_b64:
                child_image_b64 = child_image_b64.split(',', 1)[1]
            
            img_bytes = _b64.b64decode(child_image_b64)
            print(f"   image size: {len(img_bytes)} bytes")
            
            # שמירה לדיסק זמני
            import tempfile
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
                f.write(img_bytes)
                tmp_path = f.name
            
            try:
                # העלאה ל-Cloudinary
                print(f"   ☁️  Uploading reference image to Cloudinary...")
                upload_result = cloudinary.uploader.upload(
                    tmp_path,
                    folder="pulid_test",
                    public_id=f"pulid_ref_{int(time.time())}",
                    access_mode="public",
                    overwrite=True
                )
                ref_image_url = upload_result['secure_url']
                print(f"   ✅ Reference uploaded: {ref_image_url}")
                
                # 🚀 קריאה ל-PuLID-Flux ב-Replicate
                print(f"   🎨 Calling bytedance/flux-pulid...")
                start_time = time.time()
                
                # הפרמטרים הקריטיים — לפי schema של Replicate:
                # https://replicate.com/bytedance/flux-pulid/versions/8baa7ef2.../api
                input_params = {
                    "main_face_image": ref_image_url,
                    "prompt": prompt,
                    "num_steps": 20,           # quality vs speed
                    "start_step": start_step,  # 0-1 stylized, 4 realistic
                    "guidance_scale": 4,       # default
                    "true_cfg": true_cfg,
                    "width": 1024,
                    "height": 1024,
                    "max_sequence_length": 128,
                    "id_weight": 1,            # זהות חזק (default)
                    "output_format": "webp",
                    "output_quality": 90,
                    "num_outputs": 1,
                }
                
                output = replicate.run(
                    "bytedance/flux-pulid:8baa7ef2255075b46f4d91cd238c21d31181b3e6a864463f967960bb0112525b",
                    input=input_params
                )
                
                elapsed = time.time() - start_time
                print(f"   ✅ PuLID done in {elapsed:.1f}s")
                
                # output הוא list או iterator של URLs
                if hasattr(output, '__iter__') and not isinstance(output, str):
                    output_list = list(output)
                    result_url = output_list[0] if output_list else None
                else:
                    result_url = output
                
                if not result_url:
                    raise Exception('PuLID returned no image')
                
                # אם זה FileOutput object, נמיר ל-string
                if hasattr(result_url, 'url'):
                    result_url = result_url.url
                
                print(f"   🖼️  Result: {result_url}")
                
                self.send_json_response({
                    'success': True,
                    'image_url': str(result_url),
                    'reference_url': ref_image_url,  # לbדיקה ויזואלית
                    'elapsed_seconds': round(elapsed, 1),
                    'cost_estimate_usd': 0.021,
                    'params_used': {
                        'start_step': start_step,
                        'true_cfg': true_cfg,
                        'prompt': prompt
                    }
                })
                
            finally:
                # ניקוי הקובץ הזמני
                try:
                    import os as _os
                    if _os.path.exists(tmp_path):
                        _os.remove(tmp_path)
                except Exception:
                    pass
        
        except Exception as e:
            print(f"   ❌ PuLID test error: {str(e)}")
            import traceback
            traceback.print_exc()
            self.send_json_response({
                'success': False,
                'error': str(e)
            }, status=500)
    
    def handle_test_nano_banana(self):
        """
        🍌 POC: בדיקת Google Nano Banana - endpoint לתמונה בודדת.
        
        Last modified by Claude: 2026-09-19 18:00 (Israel time)
        
        משמש ע"י test-nano-banana.html ו-test-nano-book.html.
        """
        try:
            if not HAS_GEMINI:
                raise Exception('google-genai not installed')
            
            api_key = os.environ.get('GEMINI_API_KEY')
            if not api_key:
                raise Exception('GEMINI_API_KEY not set in environment')
            
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            child_image_b64 = data.get('child_image')
            reference_images = data.get('reference_images')
            prompt = data.get('prompt', '').strip()
            model = data.get('model', 'gemini-3.1-flash-image')
            
            if not reference_images and child_image_b64:
                reference_images = [child_image_b64]
            
            if not reference_images or len(reference_images) == 0:
                raise Exception('Missing reference images')
            if not prompt:
                raise Exception('Missing prompt')
            
            print(f"\n🍌 Nano Banana POC starting")
            print(f"   model: {model} | refs: {len(reference_images)}")
            
            # 🖼️ פענוח base64
            import base64 as _b64
            import cloudinary.uploader
            from io import BytesIO as _BytesIO
            from PIL import Image as PILImage
            
            all_img_bytes = []
            for img_b64 in reference_images:
                clean_b64 = img_b64.split(',', 1)[1] if ',' in img_b64 else img_b64
                all_img_bytes.append(_b64.b64decode(clean_b64))
            
            # העלאת התמונה הראשית ל-Cloudinary לצפייה
            import tempfile
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
                f.write(all_img_bytes[0])
                tmp_path = f.name
            
            try:
                upload_result = cloudinary.uploader.upload(
                    tmp_path,
                    folder="nano_banana_test",
                    public_id=f"nano_ref_{int(time.time())}",
                    access_mode="public",
                    overwrite=True
                )
                ref_image_url = upload_result['secure_url']
                
                # קריאה ל-Nano Banana
                start_time = time.time()
                client = google_genai.Client(api_key=api_key)
                ref_pil_images = [PILImage.open(_BytesIO(b)) for b in all_img_bytes]
                
                response = client.models.generate_content(
                    model=model,
                    contents=[prompt] + ref_pil_images,
                )
                elapsed = time.time() - start_time
                
                # חילוץ תמונה
                result_bytes = None
                text_response = ""
                for candidate in response.candidates:
                    for part in candidate.content.parts:
                        if hasattr(part, 'inline_data') and part.inline_data is not None:
                            result_bytes = part.inline_data.data
                            break
                        elif hasattr(part, 'text') and part.text:
                            text_response += part.text
                    if result_bytes:
                        break
                
                if not result_bytes:
                    raise Exception(f'No image returned. Text: {text_response[:200]}')
                
                # העלאת התוצאה
                with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f_out:
                    f_out.write(result_bytes)
                    result_tmp_path = f_out.name
                
                try:
                    result_upload = cloudinary.uploader.upload(
                        result_tmp_path,
                        folder="nano_banana_test",
                        public_id=f"nano_result_{int(time.time())}",
                        access_mode="public",
                        overwrite=True
                    )
                    result_url = result_upload['secure_url']
                finally:
                    import os as _os
                    if _os.path.exists(result_tmp_path):
                        _os.remove(result_tmp_path)
                
                cost_map = {
                    'gemini-3-pro-image': 0.134,
                    'gemini-3.1-flash-image': 0.034,
                    'gemini-3.1-flash-lite-image': 0.017,
                    'gemini-2.5-flash-image': 0.02,
                }
                cost = cost_map.get(model, 0.05)
                
                self.send_json_response({
                    'success': True,
                    'image_url': result_url,
                    'reference_url': ref_image_url,
                    'reference_count': len(all_img_bytes),
                    'elapsed_seconds': round(elapsed, 1),
                    'cost_estimate_usd': cost,
                    'model_used': model,
                    'prompt': prompt
                })
            finally:
                try:
                    import os as _os
                    if _os.path.exists(tmp_path):
                        _os.remove(tmp_path)
                except Exception:
                    pass
        
        except Exception as e:
            print(f"   ❌ Nano Banana test error: {str(e)}")
            import traceback
            traceback.print_exc()
            self.send_json_response({
                'success': False,
                'error': str(e)
            }, status=500)
    
    def handle_analyze_outfit(self):
        """
        👕 Claude Vision - זיקוק לבוש מתמונת רפרנס.
        
        Last modified by Claude: 2026-09-19 18:00 (Israel time)
        """
        try:
            if not CLAUDE_API_KEY:
                raise Exception('CLAUDE_API_KEY not set')
            
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            image_b64 = data.get('image')
            if not image_b64:
                raise Exception('Missing image')
            
            media_type = 'image/jpeg'
            if ',' in image_b64:
                header = image_b64.split(',', 1)[0]
                if 'png' in header:
                    media_type = 'image/png'
                elif 'webp' in header:
                    media_type = 'image/webp'
                image_b64 = image_b64.split(',', 1)[1]
            
            print(f"\n👕 Analyzing outfit from reference image...")
            
            outfit_prompt = """Look at this photo of a child. Describe ONLY what the child is wearing in a short, concrete way that could be used to consistently draw the child in illustrations.

Include:
- Top garment (shirt/t-shirt/sweater) with color and any pattern
- Bottom garment (pants/shorts/dress) with color
- Any distinctive accessories visible (hat, glasses, jacket)

Format as a single short English phrase, e.g.:
- "gray t-shirt and blue jeans"
- "red striped shirt with khaki shorts"

If clothing is unclear or only face is visible, respond with: "simple casual clothes"

Return ONLY the clothing phrase, nothing else."""
            
            claude_request = {
                "model": "claude-sonnet-4-5",
                "max_tokens": 100,
                "messages": [{
                    "role": "user",
                    "content": [
                        {"type": "image", "source": {
                            "type": "base64", "media_type": media_type, "data": image_b64
                        }},
                        {"type": "text", "text": outfit_prompt}
                    ]
                }]
            }
            
            headers = {
                'Content-Type': 'application/json',
                'x-api-key': CLAUDE_API_KEY,
                'anthropic-version': '2023-06-01'
            }
            
            req = urllib.request.Request(
                CLAUDE_API_URL,
                data=json.dumps(claude_request).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                response_data = json.loads(response.read().decode('utf-8'))
                outfit_text = response_data['content'][0]['text'].strip()
                outfit_text = outfit_text.strip('"\'.').strip()
                print(f"   👕 Detected: {outfit_text}")
                
                self.send_json_response({
                    'success': True,
                    'outfit_description': outfit_text
                })
        
        except Exception as e:
            print(f"   ❌ Analyze outfit error: {str(e)}")
            self.send_json_response({
                'success': False,
                'error': str(e),
                'outfit_description': 'simple casual clothes'
            }, status=500)
    
    def handle_test_style_prompts(self):
        """
        🧪 TEMP: endpoint לטסט פרומפטים. רץ 4 קריאות במקביל ומחזיר URLs.
        מטרה: לבדוק LoRA על פרומפטים שונים, לבודד משתנים.
        """
        # 📚 ============================================================
        # 🍌 START of Nano Banana Pipeline (added 2026-09-19 18:00 Israel)
        # ============================================================
        # NOTE: The three methods below (_nano_style_config, generate_image_with_nano_banana,
        # handle_generate_book_nano) are actually placed AFTER handle_test_style_prompts
        # ends. This comment marks the section boundary for future readers.
        # ============================================================
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            lora_url = data.get('lora_url')
            trigger_word = data.get('trigger_word')
            lora_version = data.get('lora_version')
            
            if not lora_url or not trigger_word:
                raise Exception('Missing lora_url or trigger_word')
            
            test_prompts = data.get('prompts') or [
                {
                    'label': 'control_realistic',
                    'prompt': 'realistic photograph portrait of an adult man, professional photo, plain background, looking at viewer',
                    'style_name': 'warm_realistic'
                },
                {
                    'label': 'oil_painting',
                    'prompt': 'detailed oil painting portrait of a middle-aged man, classical art style, painterly, plain background, looking at viewer',
                    'style_name': 'warm_realistic'
                },
                {
                    'label': 'comic_book',
                    'prompt': 'comic book illustration portrait of an adult man, graphic novel art style, bold outlines, vivid colors, plain background',
                    'style_name': 'warm_realistic'
                },
                {
                    'label': 'soft_watercolor',
                    'prompt': 'soft watercolor painting portrait of an adult man, gentle painterly style, warm tones, plain background',
                    'style_name': 'warm_realistic'
                },
            ]
            
            import random
            fixed_seed = data.get('seed') or random.randint(1, 999999)
            lora_scale = data.get('lora_scale', 1.0)
            
            print(f"\n🧪 STYLE PROMPT TEST")
            print(f"   Trigger: {trigger_word}")
            print(f"   Seed (fixed): {fixed_seed}")
            print(f"   LoRA scale: {lora_scale}")
            print(f"   Testing {len(test_prompts)} prompts...")
            
            import threading
            results = [None] * len(test_prompts)
            
            def generate_one(index, test):
                try:
                    print(f"   🖼️  [{index+1}/{len(test_prompts)}] {test['label']}: {test['prompt'][:60]}...")
                    img = self.generate_image_with_lora(
                        prompt=test['prompt'],
                        lora_url=lora_url,
                        trigger_word=trigger_word,
                        lora_version=lora_version,
                        style_name=test.get('style_name', 'warm_realistic'),
                        seed=fixed_seed,
                        lora_scale=lora_scale,
                        child_gender='boy'
                    )
                    if img:
                        results[index] = {
                            'label': test['label'],
                            'prompt': test['prompt'],
                            'image_url': img,
                            'seed': fixed_seed
                        }
                        print(f"   ✅ [{index+1}] done")
                    else:
                        print(f"   ❌ [{index+1}] returned None")
                except Exception as e:
                    print(f"   ❌ [{index+1}] error: {e}")
                    results[index] = {
                        'label': test['label'],
                        'prompt': test['prompt'],
                        'error': str(e)
                    }
            
            threads = []
            for i, test in enumerate(test_prompts):
                t = threading.Thread(target=generate_one, args=(i, test))
                t.start()
                threads.append(t)
            
            for t in threads:
                t.join()
            
            successful = [r for r in results if r and 'image_url' in r]
            print(f"   📊 Completed: {len(successful)}/{len(test_prompts)} successful")
            
            self.send_json_response({
                'success': True,
                'seed': fixed_seed,
                'lora_scale': lora_scale,
                'trigger_word': trigger_word,
                'results': [r for r in results if r is not None]
            })
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.send_json_response({'success': False, 'error': str(e)}, status=500)
    
    # ============================================================
    # 🍌 NANO BANANA PIPELINE - הצינור החדש למערכת הראשית
    # Last modified by Claude: 2026-09-19 18:00 (Israel time)
    # ============================================================
    
    def _nano_style_config(self, style_key):
        """
        מחזיר את התצורה של סגנון (prefix, suffix, model).
        style_key: 'pixar' | 'realistic' | 'disney' | 'detailed'

        v5.12 (2026-12-05): back to the full 4-style palette. v5.11 had
        replaced 'realistic' with 'disney' but Micha wants both offered -
        so all four styles are now first-class, and the preview carousel
        renders all four side by side (2x2 on desktop, stacked on mobile).
        """
        styles = {
            'pixar': {
                'name': 'פיקסר 3D',
                'prefix': "A Pixar-style 3D animated illustration of the child from the reference photo(s) ",
                'suffix': ". Cinematic Pixar animation style, vibrant colors, expressive character, detailed 3D rendering. Preserve the child's exact facial features, eye color, hair, and skin tone with high accuracy.",
                'model': 'gemini-3.1-flash-image',
                'cost': 0.034
            },
            'realistic': {
                'name': 'ריאליסטי',
                'prefix': "A photorealistic portrait of the child from the reference photo(s) ",
                'suffix': ". Natural cinematic lighting, shallow depth of field, professional photography style. Preserve the child's exact facial features, eye color, hair, and skin tone.",
                'model': 'gemini-3-pro-image',
                'cost': 0.134
            },
            'disney': {
                # 🏰 v5.11: classic Disney 2D animation style.
                # Distinct from Pixar (3D CGI) and 'detailed' (flat watercolor).
                # The references (Lion King, Little Mermaid, Beauty and the Beast)
                # are era-defining 2D hand-drawn features that readers recognize
                # immediately; the explicit "NOT 3D, NOT Pixar, NOT CGI" line keeps
                # Nano Banana from drifting into Pixar territory.
                'name': 'דיסני קלאסי',
                'prefix': "A classic Disney 2D hand-drawn animation style illustration of the child from the reference photo(s), in the tradition of The Lion King, The Little Mermaid, and Beauty and the Beast. ",
                'suffix': ". Style: bold inked character outlines, rich saturated flat colors with painterly background, large expressive eyes, fluid Disney feature-animation look, warm cinematic storybook lighting. STRICT: 2D hand-drawn animation only, NOT 3D, NOT Pixar, NOT CGI, no computer-rendered dimensionality, no glossy shaders, no text or letters in the image. Preserve the child's exact facial features, eye color, hair, and skin tone.",
                'model': 'gemini-3.1-flash-image',
                'cost': 0.034
            },
            'detailed': {
                'name': 'איור קלאסי מפורט',
                'prefix': "A 2D hand-drawn watercolor children's book illustration of the child from the reference photo(s). CRITICAL: this must be a flat 2D illustration, ABSOLUTELY NOT 3D, NOT Pixar, NOT CGI, NOT digital 3D rendering. ",
                'suffix': ". Style: traditional watercolor painting on textured paper, visible pencil outlines and brush strokes, soft pastel washes, flat storybook art in the classic style of Beatrix Potter, Eric Carle, or Oliver Jeffers. Hand-painted feel, imperfect edges, warm muted tones. Preserve the child's exact facial features, eye color, hair, and skin tone. STRICT REQUIREMENTS: no 3D rendering, no CGI, no Pixar style, no glossy surfaces, no computer-generated look, no text or letters in the image. Think printed storybook from the 1990s, not Pixar movie still.",
                'model': 'gemini-3.1-flash-image',
                'cost': 0.034
            }
        }
        return styles.get(style_key, styles['pixar'])
    
    def generate_image_with_nano_banana(self, scene_description, reference_images_bytes, 
                                          style='pixar', outfit=None, child_age=None,
                                          character_bible=None, characters_in_scene=None):
        """
        🍌 יוצר תמונה עם Nano Banana - פונקציה הליבה של הצינור החדש.
        
        Last modified by Claude: 2026-09-19 18:00 (Israel time)
        
        Parameters:
            scene_description: str - תיאור הסצנה באנגלית (מ-Claude)
            reference_images_bytes: list of bytes - תמונות הרפרנס של הילד
            style: 'realistic' | 'pixar' | 'detailed'
            outfit: str - תיאור הלבוש באנגלית (עקביות)
            child_age: str - גיל הילד (למשל '3-5')
            character_bible: dict - {name: english_description} - Character Bible
            characters_in_scene: list - שמות הדמויות שמופיעות בסצנה זו
        
        Returns:
            dict with 'success', 'image_url', 'error', 'model', 'elapsed_seconds'
        """
        try:
            if not HAS_GEMINI:
                raise Exception('google-genai not installed')
            
            api_key = os.environ.get('GEMINI_API_KEY')
            if not api_key:
                raise Exception('GEMINI_API_KEY not set')
            
            if not reference_images_bytes or len(reference_images_bytes) == 0:
                raise Exception('No reference images provided')
            
            style_cfg = self._nano_style_config(style)
            
            # 🎨 בניית הפרומפט המלא
            # מבנה: [STYLE_PREFIX] + [OUTFIT] + [SCENE] + [CHARACTERS] + [AGE] + [STYLE_SUFFIX]
            prompt_parts = [style_cfg['prefix']]
            
            # לבוש - חשוב במיוחד להעביר אותו קרוב להתחלה, המודל נותן לו יותר משקל
            if outfit:
                prompt_parts.append(f"wearing {outfit}, ")
            
            # הסצנה
            prompt_parts.append(scene_description)
            
            # דמויות נוספות מ-Character Bible
            if character_bible and characters_in_scene:
                char_descs = []
                for char_name in characters_in_scene:
                    if char_name in character_bible:
                        char_descs.append(f"with {character_bible[char_name]}")
                if char_descs:
                    prompt_parts.append(", " + ", ".join(char_descs))
            
            # גיל
            if child_age:
                # ממפה טווח גיל למספר משוער
                age_map = {'0-2': 2, '3-5': 4, '6-8': 7, '9-12': 10}
                age_num = age_map.get(child_age, 4)
                prompt_parts.append(f". The child looks age {age_num}")
            
            # מניעת כפילויות
            prompt_parts.append(". Exactly one child in the scene, no duplicates.")
            
            # סיומת הסגנון
            prompt_parts.append(style_cfg['suffix'])
            
            full_prompt = "".join(prompt_parts)
            
            print(f"\n🍌 Nano Banana [{style}] generating...")
            print(f"   scene: {scene_description[:80]}...")
            print(f"   outfit: {outfit}")
            print(f"   refs: {len(reference_images_bytes)}")
            
            # 🖼️ טעינת התמונות
            from io import BytesIO as _BytesIO
            from PIL import Image as PILImage
            
            ref_pil_images = [PILImage.open(_BytesIO(b)) for b in reference_images_bytes]
            
            # קריאה למודל
            start_time = time.time()
            client = google_genai.Client(api_key=api_key)
            
            response = client.models.generate_content(
                model=style_cfg['model'],
                contents=[full_prompt] + ref_pil_images,
            )
            elapsed = time.time() - start_time
            
            # 🖼️ חילוץ התמונה
            result_bytes = None
            text_response = ""
            for candidate in response.candidates:
                for part in candidate.content.parts:
                    if hasattr(part, 'inline_data') and part.inline_data is not None:
                        result_bytes = part.inline_data.data
                        break
                    elif hasattr(part, 'text') and part.text:
                        text_response += part.text
                if result_bytes:
                    break
            
            if not result_bytes:
                raise Exception(f'No image returned. Text: {text_response[:200]}')
            
            # 📤 העלאה ל-Cloudinary
            import cloudinary.uploader
            import tempfile
            
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f_out:
                f_out.write(result_bytes)
                tmp_path = f_out.name
            
            try:
                upload_result = cloudinary.uploader.upload(
                    tmp_path,
                    folder="nano_banana_books",
                    public_id=f"page_{int(time.time() * 1000)}",
                    access_mode="public",
                    overwrite=True
                )
                image_url = upload_result['secure_url']
                print(f"   ✅ Done in {elapsed:.1f}s → {image_url}")
                
                return {
                    'success': True,
                    'image_url': image_url,
                    'model': style_cfg['model'],
                    'elapsed_seconds': round(elapsed, 1),
                    'cost': style_cfg['cost'],
                    'prompt': full_prompt
                }
            finally:
                import os as _os
                if _os.path.exists(tmp_path):
                    _os.remove(tmp_path)
        
        except Exception as e:
            print(f"   ❌ Nano Banana error: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'model': style_cfg['model'] if 'style_cfg' in locals() else 'unknown',
                'elapsed_seconds': 0
            }
    
    def handle_generate_book_nano(self):
        """
        📚 (sync, legacy) יצירת ספר מלא עם Nano Banana.
        Last modified by Claude: 2026-11-16 (v5.7: delegates to _run_book_generation)

        Behaves identically to the pre-v5.7 handler, so the existing desktop flow
        keeps working. For mobile, prefer POST /api/start-book-generation and
        poll /api/job-status/<job_id> — the two call the same worker underneath.
        """
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            result = self._run_book_generation(data)
            self.send_json_response(result)
        except Exception as e:
            print(f"❌ Book generation (sync) error: {str(e)}")
            import traceback
            traceback.print_exc()
            self.send_json_response({
                'success': False,
                'error': str(e)
            }, status=500)

    def _run_book_generation(self, data, on_progress=None):
        """
        📚 v5.7 (2026-11-16): Pure-work implementation extracted from
        handle_generate_book_nano, callable from both the sync HTTP handler
        and an async background thread.

        Args:
            data: parsed JSON input (same shape as the sync endpoint expected)
            on_progress: optional callable (pct:int, label:str) called at
                milestones so an async job thread can publish progress.

        Returns: result dict with success=True on happy path.
        Raises: Exception on fatal error (caller decides how to report it).
        """
        def _report(pct, label):
            if on_progress:
                try:
                    on_progress(pct, label)
                except Exception:
                    pass

        # 📥 קלט
        reference_images_b64 = data.get('reference_images', [])
        if not reference_images_b64 and data.get('child_image'):
            reference_images_b64 = [data['child_image']]  # backward compat

        if not reference_images_b64:
            raise Exception('No reference images provided')

        child_name = data.get('childName', 'הילד')
        child_age = data.get('childAge', '3-5')
        child_gender = data.get('childGender', 'boy')
        theme = data.get('theme', 'animals')
        style = data.get('style', 'pixar')
        outfit = data.get('outfit', '')
        custom_input = data.get('customInput', '')
        writing_style = data.get('writing_style', 'funny')
        prewritten_story = data.get('prewritten_story')
        first_page_url = data.get('first_page_url')

        print(f"\n📚 ============================================")
        print(f"📚 GENERATING BOOK: {child_name} (age {child_age})")
        print(f"📚 Theme: {theme} | Style: {style}")
        print(f"📚 Outfit: {outfit}")
        print(f"📚 References: {len(reference_images_b64)}")
        print(f"📚 ============================================")

        book_start = time.time()

        # 🖼️ פענוח תמונות הרפרנס
        import base64 as _b64
        reference_images_bytes = []
        for img_b64 in reference_images_b64:
            clean_b64 = img_b64.split(',', 1)[1] if ',' in img_b64 else img_b64
            reference_images_bytes.append(_b64.b64decode(clean_b64))

        # 📝 שלב 1: סיפור מ-Claude (או שימוש בקיים)
        if prewritten_story:
            _report(10, "📝 משתמש בסיפור הקיים...")
            print(f"\n📝 Step 1: Using prewritten story (continue mode)...")
            story = prewritten_story
        else:
            _report(5, "📝 Claude כותב את הסיפור...")
            print(f"\n📝 Step 1: Creating story with Claude...")
            print(f"   Writing style: {writing_style}")
            story_data_input = {
                'childName': child_name,
                'childAge': child_age,
                'childGender': child_gender,
                'theme': theme,
                'style': writing_style,
                'customInput': custom_input,
                'use_lora': True,
                'trigger_word': 'x'
            }
            try:
                story = self.create_story_with_claude(story_data_input)
            except Exception as claude_err:
                raise Exception(f'Claude story generation failed: {claude_err}')

        pages = story.get('pages', [])
        if not pages:
            raise Exception('Claude returned no pages')

        # 📖 Character Bible
        characters = story.get('characters', [])
        character_bible = {}
        for char in characters:
            name = char.get('name', '').strip()
            desc = char.get('english_description', '').strip()
            if name and desc:
                character_bible[name] = desc

        total_pages = len(pages)
        print(f"   ✅ Story ready: {total_pages} pages, {len(character_bible)} characters in bible")
        _report(20, f"✅ הסיפור מוכן · {total_pages} עמודים")

        # 🍌 שלב 2: יצירת תמונות לכל עמוד ברצף
        print(f"\n🍌 Step 2: Generating {total_pages} images with Nano Banana...")

        result_pages = []
        total_cost = 0.0
        successful = 0

        for idx, page in enumerate(pages):
            page_num = idx + 1
            text_he = page.get('text', '')
            illustration = page.get('illustration', '')
            chars_in_scene = page.get('characters_in_scene', [])

            # Progress: 20% to 95% spread across all pages
            pct = 20 + int((idx / total_pages) * 75)
            _report(pct, f"🎨 מצייר עמוד {page_num}/{total_pages}...")

            print(f"\n   📄 Page {page_num}/{total_pages}: {text_he[:50]}...")

            # 🎨 v5: אם יש first_page_url וזה עמוד 1 - השתמש בו
            if page_num == 1 and first_page_url:
                print(f"   ♻️  Reusing preview image for page 1: {first_page_url}")
                page_result = {
                    'page_num': page_num,
                    'text': text_he,
                    'illustration_prompt': illustration,
                    'success': True,
                    'elapsed_seconds': 0,
                    'image_url': first_page_url,
                    'characters_in_scene': chars_in_scene
                }
                successful += 1
                result_pages.append(page_result)
                continue

            img_result = self.generate_image_with_nano_banana(
                scene_description=illustration,
                reference_images_bytes=reference_images_bytes,
                style=style,
                outfit=outfit,
                child_age=child_age,
                character_bible=character_bible,
                characters_in_scene=chars_in_scene
            )

            page_result = {
                'page_num': page_num,
                'text': text_he,
                'illustration_prompt': illustration,
                'success': img_result['success'],
                'elapsed_seconds': img_result['elapsed_seconds'],
                'characters_in_scene': chars_in_scene
            }

            if img_result['success']:
                page_result['image_url'] = img_result['image_url']
                total_cost += img_result.get('cost', 0)
                successful += 1
            else:
                page_result['error'] = img_result.get('error', 'unknown')

            result_pages.append(page_result)

        total_time = time.time() - book_start

        print(f"\n📚 ============================================")
        print(f"📚 BOOK COMPLETE: {successful}/{total_pages} pages")
        print(f"📚 Total time: {total_time:.1f}s | Cost: ${total_cost:.3f}")
        print(f"📚 ============================================\n")

        _report(100, "✅ הספר מוכן!")

        return {
            'success': True,
            'book_title': f'ההרפתקה של {child_name}',
            'pages': result_pages,
            'characters_bible': character_bible,
            'style_used': style,
            'total_pages': total_pages,
            'successful_pages': successful,
            'total_cost_usd': round(total_cost, 3),
            'total_time_seconds': round(total_time, 1)
        }
    
    def translate_visual_improvement(self, hebrew_improvement, character_bible=None):
        """
        💡 v5.6 (2026-11-15): Translate a short Hebrew visual tweak to English for Nano Banana.
        
        Used when the parent wants to improve the image without changing the story text
        (e.g. "תוסיף כובע לדולב" -> "the child is wearing a red baseball cap").
        
        Returns a short English phrase to be APPENDED to the existing scene description.
        """
        try:
            if not CLAUDE_API_KEY:
                return hebrew_improvement
            
            bible_desc = ""
            if character_bible:
                bible_lines = [f"- {name}: {desc}" for name, desc in character_bible.items()]
                bible_desc = "\nCharacter Bible:\n" + "\n".join(bible_lines)
            
            prompt = f"""Translate this short Hebrew visual instruction to a concise English phrase for AI image generation.

Hebrew instruction: {hebrew_improvement}
{bible_desc}

Rules:
1. This is a VISUAL TWEAK to add to an existing scene, not a replacement.
2. Return a short English phrase (one sentence, under 20 words) that can be APPENDED to a scene description.
3. Start with a concrete visual element (e.g., "the child is wearing...", "add a...", "the lighting is...").
4. Keep the child's appearance preserved - don't describe face/hair/skin.
5. If instruction is about a character in the bible, use the exact bible description.

Return ONLY the English phrase, no preamble.

Examples:
- Hebrew: "תוסיף כובע לדולב" -> "The child is wearing a red baseball cap"
- Hebrew: "שנה את הצבע של הכדור לכחול" -> "The ball is bright blue instead"
- Hebrew: "תוסיף רקע של שקיעה" -> "Golden sunset sky in the background"
"""
            
            claude_request = {
                "model": "claude-sonnet-4-5",
                "max_tokens": 150,
                "messages": [{"role": "user", "content": prompt}]
            }
            
            headers = {
                'Content-Type': 'application/json',
                'x-api-key': CLAUDE_API_KEY,
                'anthropic-version': '2023-06-01'
            }
            
            req = urllib.request.Request(
                CLAUDE_API_URL,
                data=json.dumps(claude_request).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                response_data = json.loads(response.read().decode('utf-8'))
                improvement_en = response_data['content'][0]['text'].strip()
                improvement_en = improvement_en.strip('"\'').strip()
                print(f"   💡 Translated improvement: {improvement_en[:100]}")
                return improvement_en
        
        except Exception as e:
            print(f"   ⚠️ Visual improvement translation failed: {e}")
            return hebrew_improvement
    
    def translate_hebrew_to_scene_description(self, hebrew_text, previous_scene=None, character_bible=None):
        """
        🌐 v5.3 (2026-09-26): תרגום טקסט עברי לתיאור סצנה באנגלית ל-Nano Banana.
        
        משמש כשההורה עורך טקסט של עמוד וקורא ל-regenerate.
        מקבל את הטקסט העברי החדש + תיאור הסצנה הישן (לbase-line סטייל) +
        Character Bible (כדי לדעת מי הדמויות).
        
        מחזיר תיאור סצנה קצר באנגלית שמתאים לפרומפט של Nano Banana.
        """
        try:
            if not CLAUDE_API_KEY:
                # אם אין Claude, נחזיר את התיאור הישן (fallback)
                return previous_scene or hebrew_text
            
            # בונים תיאור של הדמויות למקרה שקיימות
            bible_desc = ""
            if character_bible:
                bible_lines = [f"- {name}: {desc}" for name, desc in character_bible.items()]
                bible_desc = "\nCharacter Bible (use these exact descriptions if the character appears):\n" + "\n".join(bible_lines)
            
            prev_desc = f"\nPrevious scene description (for style reference): {previous_scene}" if previous_scene else ""
            
            prompt = f"""Translate this Hebrew children's book text to an English scene description for image generation.

Hebrew text: {hebrew_text}
{prev_desc}
{bible_desc}

Rules:
1. Focus on VISUAL elements only (who's in the scene, what they're doing, expressions, setting)
2. Keep it short (1-2 sentences)
3. Start with "with" or the action - do NOT describe the child (image gen already has reference photo)
4. If character bible has a character mentioned in text, describe their action but keep their exact appearance from bible
5. Include: what everyone is doing, expressions, and background/setting
6. Do NOT include: child's clothing, child's face details, or generic phrases like "playing happily"

Return ONLY the English scene description, no preamble or explanation.

Example good responses:
- "with a small brown-and-white monkey holding a green lunchbox in its paws, surprised expression, zoo pathway with cages in background"
- "reaching up to feed one single tall giraffe with one long neck, holding green leaves, savanna sunset background"
"""
            
            claude_request = {
                "model": "claude-sonnet-4-5",
                "max_tokens": 300,
                "messages": [{"role": "user", "content": prompt}]
            }
            
            headers = {
                'Content-Type': 'application/json',
                'x-api-key': CLAUDE_API_KEY,
                'anthropic-version': '2023-06-01'
            }
            
            req = urllib.request.Request(
                CLAUDE_API_URL,
                data=json.dumps(claude_request).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                response_data = json.loads(response.read().decode('utf-8'))
                new_scene = response_data['content'][0]['text'].strip()
                # מנקה מירכאות סביב אם יש
                new_scene = new_scene.strip('"\'').strip()
                print(f"   🌐 Translated Hebrew → English scene:")
                print(f"      Hebrew: {hebrew_text[:80]}...")
                print(f"      English: {new_scene[:100]}...")
                return new_scene
        
        except Exception as e:
            print(f"   ⚠️ Translation failed, using previous scene: {e}")
            return previous_scene or hebrew_text
    
    def handle_regenerate_page_image(self):
        """
        🔄 יצירת תמונה בודדת מחדש - כשעמוד לא יצא טוב.
        
        Version: v3 | 2026-09-25 20:15 (Israel time)
        
        מקבל: reference_images, style, outfit, child_age, scene_description,
              character_bible (dict), characters_in_scene (list)
        מחזיר: image_url, elapsed_seconds, cost
        """
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            reference_images_b64 = data.get('reference_images', [])
            if not reference_images_b64 and data.get('child_image'):
                reference_images_b64 = [data['child_image']]
            
            if not reference_images_b64:
                raise Exception('No reference images provided')
            
            scene_description = data.get('scene_description', '').strip()
            if not scene_description:
                raise Exception('No scene description provided')
            
            style = data.get('style', 'pixar')
            outfit = data.get('outfit', '')
            child_age = data.get('child_age', '3-5')
            character_bible = data.get('character_bible', {})
            characters_in_scene = data.get('characters_in_scene', [])
            
            # 🌐 v5.3: אם ההורה שלח טקסט עברי חדש, נתרגם אותו לתיאור סצנה חדש
            hebrew_text = data.get('hebrew_text', '').strip()
            if hebrew_text:
                print(f"\n🌐 Hebrew text provided - translating for updated scene...")
                new_scene = self.translate_hebrew_to_scene_description(
                    hebrew_text=hebrew_text,
                    previous_scene=scene_description,
                    character_bible=character_bible
                )
                if new_scene and new_scene != scene_description:
                    scene_description = new_scene
                    print(f"   ✅ Using updated scene from Hebrew text")
            
            # 🎨 v5.6 (2026-11-15): visual-only improvement - adds visual tweak
            # (e.g. "תוסיף כובע לדולב") WITHOUT changing the story text.
            # The Hebrew improvement is translated to English and APPENDED to scene.
            visual_improvement = data.get('visual_improvement', '').strip()
            if visual_improvement:
                print(f"\n💡 Visual improvement provided: {visual_improvement[:80]}...")
                improvement_en = self.translate_visual_improvement(
                    hebrew_improvement=visual_improvement,
                    character_bible=character_bible
                )
                if improvement_en:
                    scene_description = scene_description + ". " + improvement_en
                    print(f"   ✅ Appended visual improvement: {improvement_en[:80]}...")
            
            print(f"\n🔄 REGENERATING single page image (style: {style})")
            
            # 🖼️ פענוח תמונות הרפרנס
            import base64 as _b64
            reference_images_bytes = []
            for img_b64 in reference_images_b64:
                clean_b64 = img_b64.split(',', 1)[1] if ',' in img_b64 else img_b64
                reference_images_bytes.append(_b64.b64decode(clean_b64))
            
            # 🍌 יצירה
            result = self.generate_image_with_nano_banana(
                scene_description=scene_description,
                reference_images_bytes=reference_images_bytes,
                style=style,
                outfit=outfit,
                child_age=child_age,
                character_bible=character_bible,
                characters_in_scene=characters_in_scene
            )
            
            if result['success']:
                self.send_json_response({
                    'success': True,
                    'image_url': result['image_url'],
                    'elapsed_seconds': result['elapsed_seconds'],
                    'cost_estimate_usd': result.get('cost', 0),
                    'updated_scene_description': scene_description  # 🌐 v5.3: מחזיר את התיאור המעודכן
                })
            else:
                self.send_json_response({
                    'success': False,
                    'error': result.get('error', 'unknown')
                }, status=500)
        
        except Exception as e:
            print(f"❌ Regenerate page error: {str(e)}")
            import traceback
            traceback.print_exc()
            self.send_json_response({
                'success': False,
                'error': str(e)
            }, status=500)
    
    def handle_generate_style_preview(self):
        """
        🎨 (sync, legacy) 3-style preview.
        Last modified by Claude: 2026-11-16 (v5.7: delegates to _run_style_preview)

        Behaves identically to the pre-v5.7 handler. Mobile should prefer
        POST /api/start-style-preview and poll /api/job-status/<job_id>.
        """
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            result = self._run_style_preview(data)
            self.send_json_response(result)
        except Exception as e:
            print(f"❌ Style preview (sync) error: {str(e)}")
            import traceback
            traceback.print_exc()
            self.send_json_response({
                'success': False,
                'error': str(e)
            }, status=500)

    def _run_style_preview(self, data, on_progress=None):
        """
        🎨 v5.7 (2026-11-16): Pure-work implementation extracted from
        handle_generate_style_preview, callable sync or from a background thread.

        Returns the same result dict the sync endpoint returned. Raises on fatal
        error.
        """
        def _report(pct, label):
            if on_progress:
                try:
                    on_progress(pct, label)
                except Exception:
                    pass

        # 📥 קלט
        reference_images_b64 = data.get('reference_images', [])
        if not reference_images_b64 and data.get('child_image'):
            reference_images_b64 = [data['child_image']]

        if not reference_images_b64:
            raise Exception('No reference images provided')

        child_name = data.get('childName', 'הילד')
        child_age = data.get('childAge', '3-5')
        child_gender = data.get('childGender', 'boy')
        theme = data.get('theme', 'animals')
        outfit = data.get('outfit', '')
        custom_input = data.get('customInput', '')
        writing_style = data.get('writing_style', 'funny')

        print(f"\n🎨 ============================================")
        print(f"🎨 STYLE PREVIEW: {child_name} (age {child_age})")
        print(f"🎨 Theme: {theme} | Writing style: {writing_style}")
        print(f"🎨 ============================================")

        preview_start = time.time()

        # 🖼️ פענוח תמונות הרפרנס
        import base64 as _b64
        reference_images_bytes = []
        for img_b64 in reference_images_b64:
            clean_b64 = img_b64.split(',', 1)[1] if ',' in img_b64 else img_b64
            reference_images_bytes.append(_b64.b64decode(clean_b64))

        # 📝 שלב 1: יצירת סיפור עם Claude
        _report(5, "📝 Claude כותב את הסיפור...")
        print(f"\n📝 Step 1: Creating story with Claude ({writing_style})...")
        story_data_input = {
            'childName': child_name,
            'childAge': child_age,
            'childGender': child_gender,
            'theme': theme,
            'style': writing_style,
            'customInput': custom_input,
            'use_lora': True,
            'trigger_word': 'x'
        }

        try:
            story = self.create_story_with_claude(story_data_input)
        except Exception as claude_err:
            raise Exception(f'Claude story generation failed: {claude_err}')

        pages = story.get('pages', [])
        if not pages:
            raise Exception('Claude returned no pages')

        # 📖 Character Bible
        characters = story.get('characters', [])
        character_bible = {}
        for char in characters:
            name = char.get('name', '').strip()
            desc = char.get('english_description', '').strip()
            if name and desc:
                character_bible[name] = desc

        print(f"   ✅ Story ready: {len(pages)} pages, {len(character_bible)} characters")
        _report(30, "🎨 מצייר 3 סגנונות במקביל...")

        # 🎨 שלב 2: עמוד 1 ב-3 סגנונות במקביל
        first_page = pages[0]
        illustration = first_page.get('illustration', '')
        chars_in_scene = first_page.get('characters_in_scene', [])

        print(f"\n🎨 Step 2: Generating page 1 in 3 visual styles (parallel)...")
        print(f"   Scene: {illustration[:80]}...")

        style_previews = {}
        total_cost = 0.0
        completed = [0]  # mutable counter for the closure

        import concurrent.futures

        def generate_one_style(visual_style):
            """פונקציית עזר - יוצרת תמונה בסגנון אחד."""
            print(f"   🎨 [{visual_style}] starting...")
            result = self.generate_image_with_nano_banana(
                scene_description=illustration,
                reference_images_bytes=reference_images_bytes,
                style=visual_style,
                outfit=outfit,
                child_age=child_age,
                character_bible=character_bible,
                characters_in_scene=chars_in_scene
            )
            return (visual_style, result)

        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            # v5.12 (2026-12-05): all 4 styles in the preview carousel
            futures = [executor.submit(generate_one_style, s) for s in ['pixar', 'realistic', 'disney', 'detailed']]
            for future in concurrent.futures.as_completed(futures):
                try:
                    visual_style, img_result = future.result()
                    if img_result['success']:
                        style_previews[visual_style] = {
                            'image_url': img_result['image_url'],
                            'elapsed_seconds': img_result['elapsed_seconds'],
                            'cost': img_result.get('cost', 0)
                        }
                        total_cost += img_result.get('cost', 0)
                        print(f"   ✅ [{visual_style}] done in {img_result['elapsed_seconds']}s")
                    else:
                        style_previews[visual_style] = {
                            'success': False,
                            'error': img_result.get('error', 'unknown')
                        }
                        print(f"   ❌ [{visual_style}] failed: {img_result.get('error', 'unknown')}")
                    completed[0] += 1
                    # Progress: 30 -> 95 as the 3 styles land
                    pct = 30 + int((completed[0] / 3) * 65)
                    _report(pct, f"🎨 סגנון {completed[0]}/3 מוכן...")
                except Exception as parallel_err:
                    print(f"   ❌ Style generation exception: {parallel_err}")
                    completed[0] += 1

        total_time = time.time() - preview_start

        print(f"\n🎨 ============================================")
        print(f"🎨 PREVIEW COMPLETE: {len(style_previews)} styles")
        print(f"🎨 Total time: {total_time:.1f}s | Cost: ${total_cost:.3f}")
        print(f"🎨 ============================================\n")

        _report(100, "✅ 3 הסגנונות מוכנים!")

        return {
            'success': True,
            'story': story,
            'style_previews': style_previews,
            'characters_bible': character_bible,
            'first_page_scene': illustration,
            'first_page_characters': chars_in_scene,
            'first_page_text': first_page.get('text', ''),
            'total_cost_usd': round(total_cost, 3),
            'total_time_seconds': round(total_time, 1)
        }
    
    # ============================================================
    # 🔄 v5.7 (2026-11-16): Async wrappers for mobile-friendly flow
    # ------------------------------------------------------------
    # Each POST /api/start-* handler:
    #   1. parses the request body (same shape as the sync endpoint)
    #   2. creates a job record (status=pending)
    #   3. spawns a daemon thread that runs the matching _run_* method
    #      with a progress callback that updates the job record
    #   4. returns {"job_id": "..."} immediately (well under any timeout)
    # The client then polls GET /api/job-status/<job_id> until status is
    # done or failed. Legacy sync endpoints remain for backward compat.
    # ============================================================

    def _spawn_job(self, job_type, data, work_fn):
        """
        Create a job + start a daemon thread running work_fn(data, on_progress).
        Returns the job_id (caller sends it back to the client).
        """
        job_id = create_job(job_type)
        update_job(job_id, status='running', progress_pct=1, progress_label='מתחיל...')
        print(f"🚀 job {job_id} ({job_type}) STARTED")

        def _runner():
            thread_start = time.time()
            def _on_progress(pct, label):
                try:
                    # Clamp to [1, 99] - 100 is reserved for the final "done" write
                    pct_clamped = max(1, min(99, int(pct)))
                    update_job(job_id, progress_pct=pct_clamped, progress_label=str(label))
                except Exception as e:
                    print(f"⚠️ job {job_id} progress write failed: {e}")

            try:
                result = work_fn(data, on_progress=_on_progress)

                # ✉️ v5.14: if this is a book_generation job with an email,
                # persist the book under a shareable token and email the link.
                # Both steps are best-effort - failures don't fail the job.
                if job_type == 'book_generation' and data.get('notify_email'):
                    try:
                        notify_email = data.get('notify_email', '').strip()
                        child_name = data.get('childName', 'הילד')
                        base_url = data.get('_base_url', '')
                        code = data.get('_access_code', '')
                        friend_name = data.get('_friend_name', '')
                        token = save_book_result(result, code, friend_name, notify_email, child_name)
                        if token:
                            share_url = (base_url.rstrip('/') + '/book/' + token) if base_url else ('/book/' + token)
                            result['share_token'] = token
                            result['share_url'] = share_url
                            result['notify_email'] = notify_email
                            email_result = send_book_ready_email(notify_email, child_name, share_url)
                            result['email_sent'] = bool(email_result.get('sent'))
                    except Exception as post_err:
                        print(f"⚠️ post-save/email step failed: {post_err}")

                update_job(
                    job_id,
                    status='done',
                    progress_pct=100,
                    progress_label='✅ הסתיים',
                    result=result,
                )
                elapsed = time.time() - thread_start
                print(f"✅ job {job_id} ({job_type}) DONE in {elapsed:.1f}s")
            except Exception as e:
                import traceback
                elapsed = time.time() - thread_start
                print(f"❌ job {job_id} ({job_type}) FAILED after {elapsed:.1f}s: {type(e).__name__}: {e}")
                traceback.print_exc()
                update_job(
                    job_id,
                    status='failed',
                    error=f"{type(e).__name__}: {e}",
                    progress_label='❌ נכשל',
                )

        t = _threading.Thread(target=_runner, name=f"job-{job_id}", daemon=True)
        t.start()
        return job_id

    def handle_start_book_generation(self):
        """POST /api/start-book-generation → {job_id}; use GET /api/job-status/<id> to poll.

        v5.14 (2026-12-10): optional notify_email in body → book is saved to
        /tmp/lilush_books/<token>.json when done, and an email is sent with
        the /book/<token> link. If SMTP isn't configured the email is skipped
        (logged) but the token is still returned so the user can share the URL.
        """
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            # Validate the email early - a bad address should fail loudly,
            # not silently when the book finishes.
            notify_email = (data.get('notify_email') or '').strip()
            if notify_email and not is_valid_email(notify_email):
                self.send_json_response({
                    'success': False,
                    'error': 'כתובת המייל לא נראית תקינה. נא לבדוק.'
                }, status=400)
                return

            # Stash the access code + friend name + base URL for the runner
            # to use when it saves the book and composes the email.
            data['_access_code'] = (data.get('access_code') or '').strip().upper()
            data['_friend_name'] = (data.get('friend_name') or '').strip()
            host_header = self.headers.get('Host', '')
            scheme = 'https' if host_header and not host_header.startswith('localhost') else 'http'
            data['_base_url'] = f"{scheme}://{host_header}" if host_header else ''

            job_id = self._spawn_job('book_generation', data, self._run_book_generation)
            self.send_json_response({'success': True, 'job_id': job_id})
        except Exception as e:
            print(f"❌ start-book-generation error: {e}")
            self.send_json_response({'success': False, 'error': str(e)}, status=500)

    def handle_start_style_preview(self):
        """POST /api/start-style-preview → {job_id}; use GET /api/job-status/<id> to poll."""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            job_id = self._spawn_job('style_preview', data, self._run_style_preview)
            self.send_json_response({'success': True, 'job_id': job_id})
        except Exception as e:
            print(f"❌ start-style-preview error: {e}")
            self.send_json_response({'success': False, 'error': str(e)}, status=500)

    def handle_job_status(self, job_id):
        """GET /api/job-status/<id> → {status, progress_pct, progress_label, result?, error?}."""
        try:
            job = read_job(job_id)
            if not job:
                self.send_json_response({
                    'success': False,
                    'status': 'not_found',
                    'error': 'job not found (expired or invalid id)'
                }, status=404)
                return
            payload = {
                'success': True,
                'job_id': job.get('job_id'),
                'status': job.get('status'),
                'progress_pct': job.get('progress_pct', 0),
                'progress_label': job.get('progress_label', ''),
            }
            # Include result only when it's ready, to keep poll responses small.
            if job.get('status') == 'done':
                payload['result'] = job.get('result')
            elif job.get('status') == 'failed':
                payload['error'] = job.get('error') or 'unknown error'
            self.send_json_response(payload)
        except Exception as e:
            print(f"❌ job-status error for {job_id}: {e}")
            self.send_json_response({'success': False, 'error': str(e)}, status=500)

    # ============================================================
    # 🔐 v5.8 (2026-11-16): Beta access-code endpoints
    # ============================================================

    def handle_verify_access_code(self):
        """POST /api/verify-access-code with {code}. Returns status dict (valid, remaining, …)."""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            code = data.get('code', '')
            status = beta_get_status(code)
            if not status.get('valid'):
                self.send_json_response({
                    'success': False,
                    'valid': False,
                    'error': 'קוד הגישה לא זוהה. בדוק אם הקלדת נכון או בקש קוד חדש.'
                })
                return
            if status.get('remaining', 0) <= 0:
                self.send_json_response({
                    'success': True,
                    'valid': True,
                    'exhausted': True,
                    'code': status['code'],
                    'friend_name': status.get('friend_name', ''),
                    'used': status['used'],
                    'max': status['max'],
                    'remaining': 0,
                    'message': 'כבר השתמשת בכל הספרים שהוקצו לך בבטא. תודה על הניסיון! אתה מוזמן לשלוח פידבק.'
                })
                return
            self.send_json_response({
                'success': True,
                'valid': True,
                'exhausted': False,
                'code': status['code'],
                'friend_name': status.get('friend_name', ''),
                'used': status['used'],
                'max': status['max'],
                'remaining': status['remaining']
            })
        except Exception as e:
            print(f"❌ verify-access-code error: {e}")
            self.send_json_response({'success': False, 'error': str(e)}, status=500)

    def handle_track_book_completion(self):
        """POST /api/track-book-completion with {code}. Increments counter; returns new status."""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            code = data.get('code', '')
            status_before = beta_get_status(code)
            if not status_before.get('valid'):
                self.send_json_response({'success': False, 'error': 'invalid code'}, status=400)
                return
            new_status = beta_increment(code)
            print(f"📚 book completed for {new_status['code']} ({new_status.get('friend_name', '')}): {new_status['used']}/{new_status['max']}")
            self.send_json_response({
                'success': True,
                'code': new_status['code'],
                'friend_name': new_status.get('friend_name', ''),
                'used': new_status['used'],
                'max': new_status['max'],
                'remaining': new_status['remaining']
            })
        except Exception as e:
            print(f"❌ track-book-completion error: {e}")
            self.send_json_response({'success': False, 'error': str(e)}, status=500)

    def handle_submit_feedback(self):
        """POST /api/submit-feedback with {code, rating, worked_well, needs_work, notes}."""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            # Trim to reasonable sizes and only accept the fields we expect
            def _clip(s, n):
                if not isinstance(s, str):
                    return ''
                return s.strip()[:n]
            record = {
                'code': _clip(data.get('code', ''), 32).upper(),
                'rating': _clip(str(data.get('rating', '')), 8),
                'worked_well': _clip(data.get('worked_well', ''), 2000),
                'needs_work': _clip(data.get('needs_work', ''), 2000),
                'notes': _clip(data.get('notes', ''), 4000),
                'user_agent': _clip(self.headers.get('User-Agent', ''), 500)
            }
            ok = beta_save_feedback(record)
            self.send_json_response({'success': bool(ok)})
        except Exception as e:
            print(f"❌ submit-feedback error: {e}")
            self.send_json_response({'success': False, 'error': str(e)}, status=500)

    # ============================================================
    # ✉️  v5.14 (2026-12-10): Saved-book retrieval endpoints
    # ============================================================

    def handle_book_view(self, token):
        """GET /book/<token> - the email-link endpoint. Serves nano-book.html
        if the token is valid (the JS loads /api/get-saved-book/<token> to get
        the data). Shows a 'book expired' page if the token is missing,
        malformed, or over 24 hours old."""
        record = load_book_result(token) if token else None
        if record:
            # Valid token - hand the user the regular app page. The frontend
            # notices the /book/ URL pattern and skips the form to show the
            # saved book directly.
            self.serve_file('nano-book.html', 'text/html')
            return
        # Not found or expired - friendly Hebrew page
        self.send_response(404)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        html = (
            '<!DOCTYPE html>\n'
            '<html lang="he" dir="rtl">\n'
            '<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<title>הקישור לא תקף - לילוש טובוש</title>\n'
            '<style>body{font-family:sans-serif;background:linear-gradient(135deg,#fff9e6,#ffe8a8);'
            'min-height:100vh;margin:0;padding:40px 20px;color:#2d2416;}'
            '.wrap{max-width:460px;margin:40px auto;background:white;padding:32px 28px;'
            'border-radius:16px;box-shadow:0 8px 32px rgba(0,0,0,0.08);text-align:right;}'
            'h1{color:#c2660a;font-size:1.5rem;margin:0 0 12px;}'
            'p{line-height:1.6;color:#5a4f38;}'
            '.btn{display:inline-block;background:#f59e0b;color:white;padding:12px 24px;'
            'border-radius:10px;text-decoration:none;font-weight:700;margin-top:16px;}'
            '</style></head>\n'
            '<body><div class="wrap">\n'
            '<h1>⏰ הקישור לא תקף יותר</h1>\n'
            '<p>הקישור לספר הזה תקף ל-24 שעות ואז נמחק אוטומטית, או שהשרת אותחל ואיבד את הספר.</p>\n'
            '<p>לא נורא - אפשר ליצור ספר חדש. אם התחלת ספר קודם, הטיוטה שלך (תמונות + פרטים) עדיין שם.</p>\n'
            '<a class="btn" href="/">חזרה לדף הבית ←</a>\n'
            '</div></body></html>\n'
        )
        self.wfile.write(html.encode('utf-8'))

    def handle_get_saved_book(self, token):
        """GET /api/get-saved-book/<token> - returns the saved book JSON."""
        record = load_book_result(token) if token else None
        if not record:
            self.send_json_response({
                'success': False,
                'error': 'הקישור פג תוקף או לא נמצא. הספרים נשמרים ל-24 שעות בלבד.'
            }, status=404)
            return
        self.send_json_response({
            'success': True,
            'book_data': record.get('book_data'),
            'friend_name': record.get('friend_name'),
            'child_name': record.get('child_name'),
            'created_at': record.get('created_at'),
        })

    # ============================================================
    # 🍌 END OF NANO BANANA PIPELINE
    # ============================================================

    def handle_suggest_alternative(self):
        """מציע חלופות לטקסט"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            prompt = f"""הצע 3 חלופות:
"{data['currentText']}"

פורמט:
1. ...
2. ...
3. ...
"""
            
            claude_request = {
                "model": "claude-sonnet-4-5",
                "max_tokens": 500,
                "messages": [{"role": "user", "content": prompt}]
            }
            
            headers = {
                'Content-Type': 'application/json',
                'x-api-key': CLAUDE_API_KEY,
                'anthropic-version': '2023-06-01'
            }
            
            req = urllib.request.Request(
                CLAUDE_API_URL,
                data=json.dumps(claude_request).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=60) as response:
                response_data = json.loads(response.read().decode('utf-8'))
                content = response_data['content'][0]['text']
                
                lines = content.strip().split('\n')
                alternatives = []
                for line in lines:
                    clean = line.strip()
                    if clean and len(clean) > 5:
                        if clean[0].isdigit() and '. ' in clean:
                            clean = clean.split('. ', 1)[1]
                        alternatives.append(clean)
                
                self.send_json_response({
                    'success': True,
                    'alternatives': alternatives[:3]
                })
                
        except Exception as e:
            self.send_json_response({'error': str(e)}, status=500)
    
    def handle_regenerate_image(self):
        """מייצר תמונה מחדש עם הנחיות מהמשתמש - תומך ב-LoRA"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            page_text = data.get('page_text', '')
            user_prompt = data.get('user_prompt', '').strip()
            child_photo = data.get('child_photo')
            
            # 🎓 LoRA parameters
            lora_url = data.get('lora_url')
            trigger_word = data.get('trigger_word')
            lora_version = data.get('lora_version')
            outfit = data.get('outfit')
            character_descriptions = data.get('character_descriptions', [])  # 🆕
            character_bible = data.get('character_bible', {})  # 🆕 מילון מלא
            use_lora = bool(lora_url and trigger_word)
            
            # 🎨 NEW: הסגנון, ה-seed וה-scale שנבחרו - לעקביות עם הספר!
            chosen_style = data.get('chosen_style', 'classic_illustration')
            chosen_seed = data.get('chosen_seed')
            chosen_lora_scale = data.get('chosen_lora_scale', 1.0)
            child_gender = 'girl' if data.get('child_gender') == 'girl' else 'boy'
            
            print(f"\n🎨 Regenerating image...")
            if use_lora:
                print(f"  🎓 Using LoRA: {trigger_word}")
                print(f"  🎨 Style: {chosen_style}, scale: {chosen_lora_scale}")
                if chosen_seed is not None:
                    print(f"  🎲 Seed: {chosen_seed}")
            if character_descriptions:
                print(f"  📖 Characters in scene: {len(character_descriptions)}")
            if user_prompt:
                print(f"  👤 User request: {user_prompt[:50]}...")
            print(f"  📖 Page text: {page_text[:80]}...")
            
            # 🎯 NEW: אם הטקסט בעברית - בקש מ-Claude להפוך אותו לתיאור תמונה
            # מעבירים גם את ה-Character Bible כדי שידע ש"פיצי" = פיל
            if any(ord(c) > 127 for c in page_text):
                print(f"  🔄 Converting Hebrew story text to image description...")
                image_description = self._story_to_image_description(page_text, character_bible)
                print(f"  📝 Image description: {image_description[:80]}...")
            else:
                image_description = page_text
            
            # Combine user prompt with image description
            if user_prompt:
                final_prompt = f"{user_prompt}, {image_description}"
            else:
                final_prompt = image_description
            
            print(f"  📝 Final prompt: {final_prompt[:100]}...")
            
            # 🎓 STRATEGY 1: Use LoRA if available (preferred!)
            if use_lora:
                image_url = self.generate_image_with_lora(
                    prompt=final_prompt,
                    lora_url=lora_url,
                    trigger_word=trigger_word,
                    lora_version=lora_version,
                    style_name=chosen_style,  # 🎨 אותו סגנון כמו הספר!
                    outfit=outfit,
                    character_descriptions=character_descriptions,  # 🆕
                    seed=chosen_seed,  # 🎲 אותו seed
                    lora_scale=chosen_lora_scale,  # 💪 אותו scale
                    child_gender=child_gender  # 🚻
                )
                
                if not image_url:
                    print(f"  ⚠️  LoRA failed, falling back to FLUX...")
                    image_url = self.generate_image_flux_with_face(final_prompt, child_photo)
            else:
                # STRATEGY 2: Fallback to FLUX + face swap
                image_url = self.generate_image_flux_with_face(final_prompt, child_photo)
            
            if not image_url:
                raise Exception("Failed to generate image")
            
            # Apply face swap only if NOT using LoRA (LoRA already includes the child)
            if not use_lora and child_photo and FAL_KEY and HAS_FAL:
                print(f"  👤 Applying Fal.ai face swap...")
                face_swapped = self.apply_fal_face_swap(image_url, child_photo)
                if face_swapped:
                    image_url = face_swapped
                    print(f"  ✅ Child added to image!")
                else:
                    print(f"  ⚠️ Face swap failed, using original image")
            
            print(f"  ✅ Image regenerated successfully!")
            
            self.send_json_response({
                'success': True,
                'imageUrl': image_url
            })
            
        except Exception as e:
            error_msg = str(e)
            print(f"  ❌ Regeneration error: {error_msg}")
            import traceback
            traceback.print_exc()
            self.send_json_response({
                'success': False,
                'error': error_msg
            }, status=500)
    
    def handle_test_face_swap(self):
        """בודק face swap עם תמונת בדיקה - מהיר!"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            child_photo = data.get('child_photo')
            child_name = data.get('child_name', 'ילד')
            
            if not child_photo:
                raise Exception('No child photo provided')
            
            print(f"\n🧪 Testing face swap for {child_name}...")
            
            # Test prompt - simple scene
            test_prompt = f"A cheerful child in a colorful playground, playing happily, sunny day"
            
            print(f"  📝 Test prompt: {test_prompt}")
            
            # Generate test image with FLUX
            image_url = self.generate_image_flux_with_face(test_prompt, child_photo)
            
            if not image_url:
                raise Exception("Failed to generate test image")
            
            print(f"  ✅ Test complete!")
            
            self.send_json_response({
                'success': True,
                'imageUrl': image_url,
                'message': 'Test image generated successfully!'
            })
            
        except Exception as e:
            error_msg = str(e)
            print(f"  ❌ Test error: {error_msg}")
            import traceback
            traceback.print_exc()
            self.send_json_response({
                'success': False,
                'error': error_msg
            }, status=500)
    
    def handle_start_lora_training(self):
        """מתחיל אימון LoRA עם Cloudinary + Replicate - גרסה מתוקנת"""
        try:
            if not HAS_REPLICATE or not REPLICATE_API_TOKEN:
                raise Exception('Replicate not configured')
            
            if not CLOUDINARY_CLOUD_NAME or not CLOUDINARY_API_KEY:
                raise Exception('Cloudinary not configured')
            
            if not REPLICATE_USERNAME:
                raise Exception('REPLICATE_USERNAME not configured in environment variables')
            
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            child_photos = data.get('child_photos', [])
            child_name_raw = data.get('child_name', '').strip()
            
            if not child_name_raw:
                raise Exception('Child name required')
            
            if len(child_photos) < 5:
                raise Exception(f'Need at least 5 photos, got {len(child_photos)}')
            
            # 🔧 FIX 1: שם בטוח ל-URL (פותר בעיית עברית בURL)
            child_slug = safe_slug(child_name_raw)
            
            print(f"\n🎓 Starting LoRA training")
            print(f"  👤 Child name (display): {child_name_raw}")
            print(f"  🔗 Child slug (API): {child_slug}")
            print(f"  📸 Photos: {len(child_photos)}")
            
            # Configure Cloudinary
            import cloudinary
            import cloudinary.uploader
            
            cloudinary.config(
                cloud_name=CLOUDINARY_CLOUD_NAME,
                api_key=CLOUDINARY_API_KEY,
                api_secret=CLOUDINARY_API_SECRET
            )
            
            # 🔧 FIX 2: trigger_word באנגלית בלבד
            # 🔬 23/5: הוסר הסיומת "_kid" — היא יצרה bias חזק לקונספט "ילד" וגרמה
            # ל-LoRA לדחוף תוצאות לכיוון איורי-ילד גם כשהפרומפט אומר אחרת.
            # סיומת ניטרלית "_subj" נותנת ל-FLUX להחליט לפי הפרומפט.
            trigger_word = f"{child_slug.replace('-', '_')}_subj"
            print(f"  🏷️  Trigger word: {trigger_word}")
            
            # Create ZIP
            import tempfile
            import zipfile
            
            temp_dir = tempfile.mkdtemp()
            zip_path = os.path.join(temp_dir, 'training_images.zip')
            
            print(f"  💾 Creating ZIP...")
            
            with zipfile.ZipFile(zip_path, 'w') as zipf:
                for i, photo_b64 in enumerate(child_photos):
                    if ',' in photo_b64:
                        photo_b64 = photo_b64.split(',')[1]
                    
                    photo_data = base64.b64decode(photo_b64)
                    
                    photo_filename = f"image_{i+1}.jpg"
                    photo_path = os.path.join(temp_dir, photo_filename)
                    
                    with open(photo_path, 'wb') as f:
                        f.write(photo_data)
                    
                    zipf.write(photo_path, photo_filename)
            
            print(f"  📦 ZIP: {os.path.getsize(zip_path)} bytes")
            
            # 🔧 FIX 4: העלאה ל-Cloudinary כקובץ ציבורי
            # type="upload" + access_mode="public" מבטיחים שReplicate יוכל להוריד
            print(f"  ☁️  Uploading to Cloudinary (public)...")
            upload_result = cloudinary.uploader.upload(
                zip_path,
                resource_type="raw",
                type="upload",
                folder="lora_training",
                public_id=f"{child_slug}_{int(time.time())}",
                access_mode="public",
                use_filename=False,
                unique_filename=False
            )
            
            zip_url = upload_result['secure_url']
            print(f"  ✅ Uploaded: {zip_url}")
            
            # 🔧 FIX 5: ודא שה-URL נגיש לפני שולח ל-Replicate
            # אם Cloudinary מחזיר 401, נכשל מהר ובהבנה
            print(f"  🔍 Verifying URL is publicly accessible...")
            try:
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                
                req = urllib.request.Request(
                    zip_url,
                    headers={'User-Agent': 'Mozilla/5.0'},
                    method='HEAD'
                )
                with urllib.request.urlopen(req, timeout=10, context=ctx) as resp:
                    if resp.status == 200:
                        print(f"  ✅ URL is publicly accessible (HTTP 200)")
                    else:
                        print(f"  ⚠️  URL returned HTTP {resp.status}")
            except urllib.error.HTTPError as he:
                if he.code == 401 or he.code == 403:
                    raise Exception(
                        f'Cloudinary URL not publicly accessible (HTTP {he.code}). '
                        f'Check Cloudinary settings: Settings → Security → '
                        f'"Restricted media types" should NOT include "raw", '
                        f'and "Resource list" delivery should be allowed.'
                    )
                else:
                    print(f"  ⚠️  HEAD check returned {he.code}, continuing anyway...")
            except Exception as verify_error:
                print(f"  ⚠️  Could not verify URL ({verify_error}), continuing anyway...")
            
            # 🔧 FIX 3: יצור את המודל ב-Replicate לפני training
            # זה הפתרון לבעיית 404 "destination does not exist"
            model_name = f"{child_slug}-lora"
            destination = f"{REPLICATE_USERNAME}/{model_name}"
            
            print(f"  📍 Destination: {destination}")
            print(f"  🏗️  Ensuring model exists at Replicate...")
            
            try:
                replicate.models.create(
                    owner=REPLICATE_USERNAME,
                    name=model_name,
                    visibility="private",
                    hardware="gpu-t4",
                    description=f"LoRA model for child book - {child_name_raw}"
                )
                print(f"  ✅ Model created: {destination}")
            except Exception as model_error:
                err_str = str(model_error).lower()
                # אם המודל כבר קיים - זה בסדר, ממשיכים
                if "already exists" in err_str or "already taken" in err_str or "422" in err_str:
                    print(f"  ℹ️  Model already exists: {destination}")
                else:
                    print(f"  ❌ Failed to create model: {model_error}")
                    raise Exception(f'Could not create Replicate model: {model_error}')
            
            # Start Replicate training
            print(f"  🎓 Starting Replicate training...")
            
            # 🎯 פרמטרים אופטימליים לפנים של ילדים:
            # - steps: 1500 (במקום 1000) - הכרחי לזיהוי פנים חזק; 1000 = under-trained
            # - lora_rank: 32 (במקום default 16) - יותר "קיבולת" ללמוד פרטים עדינים של פנים
            # - caption_dropout_rate: 0.05 - מונע overfit לרקעים/אביזרים, מתמקד בפנים
            # ⏱️  זמן אימון: ~25-30 דק' (במקום ~15); עלות: ~$0.80 (במקום ~$0.50)
            training = replicate.trainings.create(
                version="ostris/flux-dev-lora-trainer:e440909d3512c31646ee2e0c7d6f6f4923224863a6a10c494606e79fb5844497",
                input={
                    "input_images": zip_url,
                    "trigger_word": trigger_word,
                    "steps": 1500,
                    "learning_rate": 0.0004,
                    "lora_rank": 32,
                    "caption_dropout_rate": 0.05,
                    "resolution": "512,768,1024",
                    "autocaption": True
                },
                destination=destination
            )
            
            print(f"  ✅ Training started: {training.id}")
            
            # 🔥 שמירת meta לקובץ — דרוש ל-pre-warming כשהאימון מסתיים.
            # בלי זה, ב-handle_lora_status אין לנו את ה-trigger_word.
            try:
                import os as _os
                _os.makedirs('/tmp/previews', exist_ok=True)
                _meta_path = f'/tmp/previews/{training.id}.meta.json'
                with open(_meta_path, 'w', encoding='utf-8') as _f:
                    json.dump({
                        'trigger_word': trigger_word,
                        'child_name': child_name_raw,
                        'child_gender': data.get('child_gender', 'boy'),
                        'started_at': time.time()
                    }, _f, ensure_ascii=False)
                print(f"  💾 Saved training meta to {_meta_path}")
            except Exception as _e:
                print(f"  ⚠️  Could not save training meta (pre-warming disabled for this training): {_e}")
            
            self.send_json_response({
                'success': True,
                'training_id': training.id,
                'trigger_word': trigger_word,
                'destination': destination,
                'child_name': child_name_raw,
                'child_slug': child_slug,
                'estimated_time': 1500  # ~25 דק' עבור 1500 steps + rank 32
            })
            
        except Exception as e:
            error_msg = str(e)
            print(f"  ❌ Training error: {error_msg}")
            import traceback
            traceback.print_exc()
            self.send_json_response({
                'success': False,
                'error': error_msg
            }, status=500)
    
    def handle_lora_status(self, training_id):
        """בודק סטטוס אימון LoRA"""
        try:
            if not HAS_REPLICATE:
                raise Exception('Replicate not configured')
            
            print(f"  🔍 Checking LoRA training: {training_id}")
            
            training = replicate.trainings.get(training_id)
            
            response = {
                'training_id': training_id,
                'status': training.status
            }
            
            if training.status == 'succeeded':
                response['lora_url'] = training.output.get('weights')
                response['version'] = training.output.get('version')
                print(f"  ✅ Training completed!")
                
                # 🔥 PRE-WARMING: מתחיל לייצר 3 פריוויו ברקע ברגע שזיהינו succeeded.
                # ההורה כנראה לוקח לפחות עוד דקה לרענן/לפתוח את הדפדפן — מספיק לסיים.
                # פעם אחת בלבד פר training_id (ראה _prewarming_already_started).
                self._maybe_start_prewarming(
                    training_id=training_id,
                    lora_url=response['lora_url'],
                    lora_version=response['version']
                )
            elif training.status == 'failed':
                response['error'] = training.error
                print(f"  ❌ Training failed: {training.error}")
            else:
                print(f"  ⏳ Status: {training.status}")
            
            self.send_json_response(response)
            
        except Exception as e:
            print(f"  ❌ Status error: {str(e)}")
            self.send_json_response({
                'status': 'error',
                'error': str(e)
            }, status=500)
    
    def _maybe_start_prewarming(self, training_id, lora_url, lora_version):
        """🔥 מפעיל pre-warming של 3 תמונות פריוויו ברקע.
        משתמש בקובץ lock כדי לא להפעיל פעמיים. נשמור את התוצאה ב-/tmp/previews/.
        """
        import os, json, threading
        
        previews_dir = '/tmp/previews'
        os.makedirs(previews_dir, exist_ok=True)
        
        lock_path = os.path.join(previews_dir, f'{training_id}.lock')
        result_path = os.path.join(previews_dir, f'{training_id}.json')
        
        # אם התוצאה כבר קיימת — לא להתחיל שוב
        if os.path.exists(result_path):
            print(f"  🔥 Pre-warming: cached results already exist for {training_id}")
            return
        
        # אם lock כבר תפוס (יש thread רץ) — לא להתחיל שוב
        if os.path.exists(lock_path):
            print(f"  🔥 Pre-warming: already in progress for {training_id} (lock exists)")
            return
        
        # נדרשים trigger_word + child_gender — נטענים מהקובץ של start_training
        meta_path = os.path.join(previews_dir, f'{training_id}.meta.json')
        if not os.path.exists(meta_path):
            print(f"  🔥 Pre-warming SKIP: no meta file at {meta_path} (training started before this code?)")
            return
        try:
            with open(meta_path, 'r', encoding='utf-8') as f:
                meta = json.load(f)
        except Exception as e:
            print(f"  🔥 Pre-warming: failed to read meta: {e}")
            return
        
        trigger_word = meta.get('trigger_word')
        child_gender = meta.get('child_gender', 'boy')
        child_name = meta.get('child_name', '')
        
        if not trigger_word:
            print(f"  🔥 Pre-warming SKIP: no trigger_word in meta")
            return
        
        # יצירת lock
        try:
            with open(lock_path, 'w') as f:
                f.write(str(os.getpid()))
        except Exception as e:
            print(f"  🔥 Pre-warming: failed to create lock: {e}")
            return
        
        # רצים ברקע — לא חוסם את התגובה ל-Status
        def prewarm():
            try:
                print(f"\n🔥 PRE-WARMING starting for {training_id} ({child_name})")
                clean_scene = (
                    "standing against a simple soft pastel background, "
                    "plain clean background, happy smile, looking at viewer"
                )
                
                import random
                variations = [
                    {'seed': random.randint(1, 999999), 'lora_scale': 1.0, 'style': 'warm_realistic', 'label': 'warm_realistic'},
                    {'seed': random.randint(1, 999999), 'lora_scale': 1.0, 'style': 'classic_illustration', 'label': 'classic_illustration'},
                    {'seed': random.randint(1, 999999), 'lora_scale': 1.0, 'style': 'soft_illustration', 'label': 'soft_illustration'},
                ]
                
                results = [None, None, None]
                
                def generate_one(index, variation):
                    try:
                        img = self.generate_image_with_lora(
                            prompt=f"medium shot, {clean_scene}",
                            lora_url=lora_url,
                            trigger_word=trigger_word,
                            lora_version=lora_version,
                            style_name=variation['style'],
                            seed=variation['seed'],
                            lora_scale=variation['lora_scale'],
                            child_gender=child_gender
                        )
                        if img:
                            results[index] = {
                                'image': img,
                                'seed': variation['seed'],
                                'lora_scale': variation['lora_scale'],
                                'style': variation['style'],
                                'label': variation['label']
                            }
                    except Exception as e:
                        print(f"  🔥 Pre-warm option {index+1} failed: {e}")
                
                threads = []
                for i, v in enumerate(variations):
                    t = threading.Thread(target=generate_one, args=(i, v))
                    threads.append(t)
                    t.start()
                for t in threads:
                    t.join()
                
                options = [r for r in results if r and r.get('image')]
                if not options:
                    print(f"  🔥 Pre-warming: no successful options — aborting")
                    return
                
                # שמירה לקובץ
                with open(result_path, 'w', encoding='utf-8') as f:
                    json.dump({
                        'training_id': training_id,
                        'child_name': child_name,
                        'options': options,
                        'created_at': __import__('time').time()
                    }, f, ensure_ascii=False)
                
                print(f"  🔥 Pre-warming COMPLETE: saved {len(options)} options to {result_path}")
            
            except Exception as e:
                print(f"  🔥 Pre-warming THREAD ERROR: {e}")
                import traceback
                traceback.print_exc()
            finally:
                # שחרור lock
                try:
                    if os.path.exists(lock_path):
                        os.remove(lock_path)
                except Exception:
                    pass
        
        threading.Thread(target=prewarm, daemon=True).start()
        print(f"  🔥 Pre-warming thread spawned for {training_id}")
    
    def generate_image_with_lora(self, prompt, lora_url, trigger_word, style_name="illustration", lora_version=None, outfit=None, character_descriptions=None, seed=None, lora_scale=1.0, child_gender='boy'):
        """יוצר תמונה עם LoRA מאומן.
        
        אם lora_version קיים - משתמשים במודל המאומן ישירות (האסטרטגיה הטובה יותר!)
        אחרת - נופלים חזרה ל-ostris/flux-dev-lora (legacy)
        
        אם outfit ניתן - הילד ילבש את אותו ביגוד בכל התמונות בספר.
        אם character_descriptions ניתן - מוסיפים תיאור דמויות נלוות (כלב, חבר, וכו').
        """
        try:
            if not HAS_REPLICATE:
                raise Exception('Replicate not configured')
            
            # Style-specific prompts - מותאם ל-3 הסגנונות החדשים
            style_prompts = {
                # 3 הסגנונות החדשים - צבעים חיים ועשירים
                "warm_realistic": "high quality, detailed, warm vivid tones, rich natural colors",
                "classic_illustration": "children's book illustration style, vibrant saturated colors, bright cheerful palette, soft lighting, detailed",
                "soft_illustration": "hand-drawn watercolor illustration, soft pastel washes, painterly, dreamy, NOT photorealistic",
                # legacy
                "illustration": "children's book illustration style, vibrant colors, soft lighting, detailed",
                "watercolor": "watercolor painting, soft colors, artistic, gentle",
                "cartoon": "cartoon style, bold colors, playful, fun",
                "realistic": "realistic digital art, detailed, professional",
                "comic": "comic book style, bold lines, vibrant"
            }
            
            style_prompt = style_prompts.get(style_name, style_prompts["classic_illustration"])
            
            # Translate Hebrew to English if needed (still useful for legacy/non-LoRA mode)
            if any(ord(c) > 127 for c in prompt):
                prompt = self.translate_to_english(prompt)
            
            # 🎯 בניית פרומפט אופטימלית עבור LoRA
            outfit_part = f"{outfit}" if outfit else ""
            
            # 📖 הוספת Character Bible descriptions
            char_part = ""
            has_other_chars = False
            if character_descriptions:
                # הפרדה ברורה: כל דמות מתוארת בנפרד
                char_list = ". ".join(character_descriptions)
                char_part = char_list
                has_other_chars = True
            
            # 🧹 ניקוי שוליים - למנוע רגליים/ידיים חתוכות
            clean_composition = (
                "clean composition, well-framed, centered subjects, "
                "full scene visible, no cropped people, no body parts at edges"
            )
            
            # 🎨 עיגון סגנון - 3 וריאציות מובחנות לפי style_name
            # מ"צילום ריאליסטי" עד "איור רך"
            style_anchors = {
                # 📷 ריאליסטי - נראה כמו צילום אמיתי של הילד
                'warm_realistic': {
                    'start': "a realistic photograph, professional portrait photography, ",
                    'end': (
                        ", photorealistic, natural skin texture, realistic lighting, "
                        "shot on DSLR camera, sharp focus, lifelike, "
                        "real photograph quality, warm natural tones"
                    )
                },
                # 🎨 איור קלאסי - ספר ילדים סטנדרטי
                'classic_illustration': {
                    'start': "a classic children's book illustration, ",
                    'end': (
                        ", traditional storybook illustration art, "
                        "vibrant rich colors, bright and cheerful palette, "
                        "clean illustration style, "
                        "professional children's book art"
                    )
                },
                # ✏️ איור רך - עדין, חלומי, painterly
                # 🔬 24/5: חוזק עם "watercolor" + "hand-drawn" + "not photorealistic"
                # כדי שה-LoRA הריאליסטי לא ינצח. בלי המילים האלה — FLUX מחזיר ריאליזם.
                'soft_illustration': {
                    'start': "a hand-drawn watercolor children's book illustration, soft painterly storybook art, ",
                    'end': (
                        ", traditional watercolor painting on paper, "
                        "visible brush strokes, soft pastel washes, "
                        "delicate hand-painted illustration, "
                        "dreamy storybook art, NOT photorealistic, NOT a photograph, "
                        "artistic illustration style"
                    )
                },
            }
            # ברירת מחדל - איור קלאסי
            anchor = style_anchors.get(style_name, style_anchors['classic_illustration'])
            style_anchor_start = anchor['start']
            style_anchor_end = anchor['end']
            
            # 🎨 24/5: STYLE HARDENING — תזכורת אנטי-ריאליסטית עבור סגנונות איור
            # בפרומפטים מורכבים (סצנה עם דרקון, ים, וכו'), ה-anchor הראשי "נשכח".
            # הוספת חיזוק שמופיע 3 פעמים בפרומפט מבטיחה שהסגנון יישמר.
            if style_name in ('classic_illustration', 'soft_illustration'):
                style_hardener = (
                    " — this is an ILLUSTRATION not a photograph, "
                    "drawn/painted art style, NOT photorealistic, NOT a real photo"
                )
            else:
                style_hardener = ""
            
            # 🎯 24/5: TRIGGER REINFORCEMENT — ה-trigger מופיע 3 פעמים בפרומפט
            # במקום פעם אחת. בלי זה, בפרומפטים מורכבים FLUX לפעמים "שוכח" להפעיל את ה-LoRA
            # והתוצאה היא ילד גנרי במקום הילד האמיתי.
            trigger_strong = f"{trigger_word}, {trigger_word}"
            
            # 🎯 בניית הפרומפט - מבנה מובנה עם הפרדה ברורה בין דמויות
            # 🚻 מילת מגדר - מונעת "החלקה" של הילד למגדר אחר
            gender_word = "young girl" if child_gender == 'girl' else "young boy"
            
            if has_other_chars:
                # 🐕 יש דמות נוספת (כלב/חבר) - מבנה מפורש שמפריד ביניהן
                # חשוב: מתארים את הילד כיחידה סגורה, ואז הדמות כיחידה נפרדת
                # כדי שה-outfit לא "ידלוף" לכלב
                child_block = (
                    f"ONE human {gender_word} as main character "
                    f"({trigger_strong}), the child wearing {outfit_part}, "
                    f"detailed facial features, recognizable face"
                    if outfit_part else
                    f"ONE human {gender_word} as main character "
                    f"({trigger_strong}), detailed facial features, recognizable face"
                )
                # 🐕 חיזוק הדמות הנלווית: התיאור מוזכר פעמיים -
                # פעם כהגדרה מלאה ופעם כתזכורת בסוף - כדי שה-LoRA
                # (שמאומן בכבדות על הילד) לא "יבלע" אותה.
                # 🚨 הוראות אנטי-זליגה: ה-LoRA המאומן על הילד נוטה
                # להחיל את פני הילד גם על דמויות אחרות (חיות, קופים).
                # ההוראות החזקות למטה מונעות זאת.
                full_prompt = (
                    f"{style_anchor_start}"
                    f"a scene with exactly ONE human child and ONE non-human animal: "
                    f"FIRST: {child_block}. "
                    f"SECOND: an animal companion - {char_part}. "
                    f"CRITICAL: the animal has the head and face of {char_part} - "
                    f"NOT a human face, NOT the child's face, the animal is fully animal. "
                    f"The animal MUST look exactly like this description "
                    f"in every detail: {char_part}. "
                    f"The animal is a separate creature with its own animal head, "
                    f"the animal wears no clothes, the animal is not anthropomorphic. "
                    f"IMPORTANT: only ONE single human child in the entire image, "
                    f"the trigger word ({trigger_word}) applies ONLY to the human child, "
                    f"absolutely no second child, no duplicate child, "
                    f"no other kids, no children in the background, "
                    f"no human face on the animal. "
                    f"Scene: {prompt}, "
                    f"the human child is {trigger_word}, "  # 🎯 חיזוק שלישי של trigger
                    f"{style_prompt}, {clean_composition}"
                    f"{style_anchor_end}{style_hardener}, "
                    f"consistent animal appearance: {char_part}, "
                    f"exactly one human child only, the animal has an animal face"
                )
            else:
                # 👤 רק הילד לבד
                outfit_clause = f"the child wearing {outfit_part}, " if outfit_part else ""
                full_prompt = (
                    f"{style_anchor_start}"
                    f"solo portrait of ONE single human {gender_word}, "
                    f"exactly one child in the entire image, "
                    f"only one person, no duplicate figures, "
                    f"no second child, no twin, no other kids in the background, "
                    f"{trigger_strong}, {outfit_clause}"
                    f"detailed facial features, recognizable face, expressive eyes, "
                    f"the child is the main focus of the scene, "
                    f"{prompt}, "
                    f"the child is {trigger_word}, "  # 🎯 חיזוק שלישי של trigger
                    f"{style_prompt}, {clean_composition}"
                    f"{style_anchor_end}{style_hardener}, "
                    f"exactly one human child only, single child"
                )
            
            print(f"  🎨 Generating with LoRA...")
            print(f"  📝 Prompt: {full_prompt[:280]}...")
            
            # 🔄 Retry logic for rate limit (429) errors
            def _run_with_retry(model_target, input_params, max_retries=3):
                """מריץ replicate.run עם retry אוטומטי במקרה של rate limit"""
                last_error = None
                for attempt in range(max_retries):
                    try:
                        return replicate.run(model_target, input=input_params)
                    except Exception as e:
                        last_error = e
                        err_str = str(e).lower()
                        # אם זה rate limit - חכה ונסה שוב
                        if '429' in err_str or 'throttled' in err_str or 'rate limit' in err_str:
                            wait_time = 30 if attempt == 0 else 60
                            print(f"  ⏸️  Rate limit hit (attempt {attempt+1}/{max_retries}), waiting {wait_time}s...")
                            time.sleep(wait_time)
                            continue
                        # שגיאה אחרת - נזרק מיד
                        raise
                # אם הגענו לכאן - כל הניסיונות נכשלו
                raise last_error
            
            # 🎲 בניית input params - עם seed אם ניתן (לעקביות)
            base_input = {
                "num_outputs": 1,
                "aspect_ratio": "4:3",
                "output_format": "jpg",
                "guidance_scale": 3.5,
                "output_quality": 90,
                "num_inference_steps": 28,
                "disable_safety_checker": True
            }
            if seed is not None:
                base_input["seed"] = int(seed)
                print(f"  🎲 Using fixed seed: {seed}")
            
            # 🐕 הורדה אוטומטית של lora_scale כשיש דמות נוספת (חיה/חבר):
            # ה-LoRA נוטה "להחיל" את פני הילד גם על דמויות אחרות.
            # הורדה של 0.1 ב-scale מספיקה כדי לתת לדמות השנייה נשימה,
            # בלי לאבד את הדמיון של הילד הראשי.
            effective_lora_scale = lora_scale
            if has_other_chars and effective_lora_scale > 0.85:
                effective_lora_scale = round(effective_lora_scale - 0.1, 2)
                print(f"  🐕 Other character in scene - reducing lora_scale "
                      f"from {lora_scale} to {effective_lora_scale}")
            
            print(f"  💪 LoRA scale: {effective_lora_scale}")
            
            # 🎯 STRATEGY 1 (Preferred): Use the trained model directly
            if lora_version:
                print(f"  📌 Using trained model directly (best quality)")
                strategy1_input = dict(base_input)
                strategy1_input["prompt"] = full_prompt
                strategy1_input["lora_scale"] = effective_lora_scale
                output = _run_with_retry(lora_version, strategy1_input)
            else:
                # 🔧 STRATEGY 2 (Fallback/Legacy): Use ostris/flux-dev-lora with weights URL
                print(f"  ⚠️  No version, using legacy ostris/flux-dev-lora")
                strategy2_input = dict(base_input)
                strategy2_input["prompt"] = full_prompt
                strategy2_input["lora_url"] = lora_url
                strategy2_input["lora_scale"] = effective_lora_scale
                output = _run_with_retry("ostris/flux-dev-lora", strategy2_input)
            
            if output and len(output) > 0:
                image_url = output[0]
                
                # Download
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                
                req = urllib.request.Request(
                    image_url,
                    headers={'User-Agent': 'Mozilla/5.0'}
                )
                
                with urllib.request.urlopen(req, timeout=60, context=ctx) as response:
                    img_data = response.read()
                
                img_b64 = base64.b64encode(img_data).decode()
                print(f"  ✅ LoRA image generated! ({len(img_data)} bytes)")
                return f"data:image/jpeg;base64,{img_b64}"
            
            raise Exception("No output from LoRA generation")
            
        except Exception as e:
            print(f"  ❌ LoRA generation error: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def handle_generate_pdf(self):
        """יוצר PDF עם תמונות ועברית - גרסה משופרת"""
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            from reportlab.lib.utils import simpleSplit, ImageReader
            from PIL import Image as PILImage
            
            try:
                # עברית צריכה רק bidi - לא arabic_reshaper!
                from bidi.algorithm import get_display
                has_bidi = True
            except:
                has_bidi = False
                print("  ⚠️ python-bidi not available - Hebrew will be reversed!")
            
            def clean_text_for_pdf(text):
                """מנקה תווים מיוחדים שהפונט NotoSansHebrew לא תומך בהם"""
                if not text:
                    return text
                # מילון החלפות - תווים בעייתיים → תווים רגילים שיש בכל פונט
                replacements = {
                    # ציטוטים מתולתלים → ציטוטים רגילים
                    '\u201C': '"',  # left double quotation mark
                    '\u201D': '"',  # right double quotation mark
                    '\u2018': "'",  # left single quotation mark
                    '\u2019': "'",  # right single quotation mark
                    '\u201E': '"',  # double low-9 quotation mark
                    '\u201A': "'",  # single low-9 quotation mark
                    # גרש וגרשיים עבריים → תווים רגילים
                    '\u05F3': "'",  # Hebrew geresh
                    '\u05F4': '"',  # Hebrew gershayim
                    # נקודות, מקפים מיוחדים
                    '\u2026': '...',  # ellipsis
                    '\u2013': '-',    # en dash
                    '\u2014': '-',    # em dash
                    '\u2012': '-',    # figure dash
                    '\u2015': '-',    # horizontal bar
                    '\u00A0': ' ',    # non-breaking space
                    '\u200E': '',     # left-to-right mark (invisible)
                    '\u200F': '',     # right-to-left mark (invisible)
                    '\u200B': '',     # zero-width space
                    '\u200C': '',     # zero-width non-joiner
                    '\u200D': '',     # zero-width joiner
                    '\u2028': ' ',    # line separator
                    '\u2029': ' ',    # paragraph separator
                    '\uFEFF': '',     # byte order mark
                    '\u061C': '',     # arabic letter mark
                }
                for old, new in replacements.items():
                    text = text.replace(old, new)
                
                # 🛡️ שלב הגנה אחרון - מסיר כל תו שהפונט העברי לא מכיר.
                # NotoSansHebrew תומך בעברית + לטינית בסיסית + פיסוק נפוץ,
                # אבל תווים אחרים (סמלים, אמוג'י, פיסוק נדיר) יוצאים ריבועים.
                # נשמור רק: עברית, לטינית בסיסית, ספרות, רווחים ופיסוק נפוץ.
                # 🔧 FIX (2026-09-25 20:15): הרחבה של רשימת פיסוק מותר
                allowed_punct = set(' .,!?;:\'"()[]{}-/\n\t<>=+*%&@#~`^|\\$_')
                # פיסוק עברי מיוחד שלא תמיד מזוהה
                allowed_hebrew_punct = {
                    '\u05BE',  # Hebrew punctuation MAQAF (-)
                    '\u05C0',  # Hebrew punctuation PASEQ
                    '\u05C3',  # Hebrew punctuation SOF PASUQ
                    '\u05C6',  # Hebrew punctuation NUN HAFUKHA
                }
                cleaned_chars = []
                for ch in text:
                    code = ord(ch)
                    is_hebrew = 0x0590 <= code <= 0x05FF
                    is_basic_latin = code < 0x0080
                    if is_hebrew or is_basic_latin or ch in allowed_punct or ch in allowed_hebrew_punct:
                        cleaned_chars.append(ch)
                    # אחרת - מדלגים על התו (במקום להציג ריבוע)
                return ''.join(cleaned_chars)
            
            def fix_hebrew(text):
                """מסדר עברית לימין-לשמאל.
                
                ⚠️ חשוב: עברית צריכה רק bidi (סידור RTL), ולא arabic_reshaper!
                arabic_reshaper מיועד לערבית - שם האותיות משנות צורה לפי מיקום.
                עברית לא עושה את זה. הרצת reshaper על עברית מוסיפה תווים
                מיוחדים שהפונט לא תומך בהם → ריבועים בפלט!
                """
                # ניקוי תווים מיוחדים תחילה
                text = clean_text_for_pdf(text)
                
                if not has_bidi:
                    return text
                try:
                    # רק bidi - בלי reshaper! זה הפתרון לריבועים.
                    return get_display(text)
                except Exception as e:
                    print(f"  ⚠️ Hebrew bidi failed: {e}")
                    return text
            
            def load_image_for_pdf(image_url):
                """מקבל URL של תמונה (יכול להיות base64 או http) ומחזיר ImageReader"""
                if not image_url:
                    return None
                try:
                    if image_url.startswith('data:image'):
                        # base64
                        header, b64data = image_url.split(',', 1)
                        img_bytes = base64.b64decode(b64data)
                    elif image_url.startswith('http'):
                        # הורד מ-URL
                        ctx = ssl.create_default_context()
                        ctx.check_hostname = False
                        ctx.verify_mode = ssl.CERT_NONE
                        req = urllib.request.Request(image_url, headers={'User-Agent': 'Mozilla/5.0'})
                        with urllib.request.urlopen(req, timeout=30, context=ctx) as response:
                            img_bytes = response.read()
                    else:
                        return None
                    
                    img_buffer = BytesIO(img_bytes)
                    pil_img = PILImage.open(img_buffer)
                    # Convert to RGB if needed (for transparency issues)
                    if pil_img.mode in ('RGBA', 'LA', 'P'):
                        pil_img = pil_img.convert('RGB')
                    output = BytesIO()
                    pil_img.save(output, format='JPEG', quality=85)
                    output.seek(0)
                    return ImageReader(output)
                except Exception as e:
                    print(f"  ⚠️ Could not load image: {e}")
                    return None
            
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            story_data = json.loads(post_data.decode('utf-8'))
            
            child_name = story_data.get('childName', 'ילד')
            pages = story_data.get('pages', [])
            # 🔧 FIX (2026-09-25 20:15): allow custom book_title from frontend
            book_title = story_data.get('book_title') or f"הספר של {child_name}"
            
            print(f"📄 PDF for: {child_name}")
            print(f"   Pages: {len(pages)}")
            print(f"   Hebrew support: {'✅' if has_bidi else '❌'}")
            
            buffer = BytesIO()
            c = canvas.Canvas(buffer, pagesize=A4)
            width, height = A4
            
            # 🇮🇱 v4 FIX (2026-09-25 20:45): החלפת פונט מ-NotoSansHebrew (עברית בלבד) ל-Rubik (עברית + לטינית + פיסוק + ספרות)
            # הפונט הישן NotoSansHebrew לא כלל glyphs לפיסוק (.,!?"') וספרות (0-9),
            # לכן הם נעלמו מה-PDF. Rubik הוא פונט Google מודרני שכולל את הכל.
            HEBREW_FONT_PATH = '/tmp/Rubik-Regular.ttf'
            
            if not os.path.exists(HEBREW_FONT_PATH):
                try:
                    print(f"   🌐 Downloading Rubik font (full Hebrew + Latin + punctuation)...")
                    font_url = "https://github.com/google/fonts/raw/main/ofl/rubik/Rubik%5Bwght%5D.ttf"
                    
                    ctx = ssl.create_default_context()
                    ctx.check_hostname = False
                    ctx.verify_mode = ssl.CERT_NONE
                    
                    req = urllib.request.Request(
                        font_url,
                        headers={'User-Agent': 'Mozilla/5.0'}
                    )
                    with urllib.request.urlopen(req, timeout=30, context=ctx) as response:
                        font_data = response.read()
                    
                    with open(HEBREW_FONT_PATH, 'wb') as f:
                        f.write(font_data)
                    print(f"   ✅ Rubik font downloaded: {len(font_data)} bytes")
                except Exception as font_err:
                    print(f"   ⚠️ Failed to download Rubik font: {font_err}")
            
            # Register Hebrew font - first try the downloaded Rubik, then system fonts as fallback
            hebrew_font = 'Helvetica'
            font_paths = [
                HEBREW_FONT_PATH,  # 🥇 First try our downloaded Rubik font (full support)
                '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',  # DejaVu also has Hebrew + Latin
                '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
                '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
                '/usr/share/fonts/truetype/freefont/FreeSans.ttf',
                'C:\\Windows\\Fonts\\arial.ttf'
            ]
            
            for font_path in font_paths:
                try:
                    if os.path.exists(font_path):
                        pdfmetrics.registerFont(TTFont('Hebrew', font_path))
                        hebrew_font = 'Hebrew'
                        print(f"   📝 Font registered: {font_path}")
                        break
                except Exception as e:
                    print(f"   ⚠️ Font failed: {font_path} - {e}")
                    continue
            
            # ====== Cover Page ======
            # 🎨 v5.6 (2026-11-15): cover now shows a HERO image (first page's illustration)
            # followed by the title and tagline. Falls back to text-only if image unavailable.
            c.setFillColorRGB(0.99, 0.96, 0.89)  # cream
            c.rect(0, 0, width, height, stroke=0, fill=1)
            
            # Try to load the hero image — use dedicated cover_image_url if provided,
            # otherwise fall back to the first page's image
            hero_url = story_data.get('cover_image_url')
            if not hero_url and pages:
                hero_url = pages[0].get('imageUrl') or pages[0].get('image_url')
            
            hero_reader = load_image_for_pdf(hero_url) if hero_url else None
            
            if hero_reader:
                # Layout: hero image top 55%, title below, subtitle below title
                hero_margin = 50
                hero_width = width - (hero_margin * 2)
                hero_height = height * 0.55
                hero_x = hero_margin
                hero_y = height - hero_height - 70  # 70pt from top
                
                try:
                    c.drawImage(
                        hero_reader,
                        hero_x, hero_y,
                        width=hero_width,
                        height=hero_height,
                        preserveAspectRatio=True,
                        anchor='c'
                    )
                    print(f"   ✅ Cover hero image added")
                except Exception as img_err:
                    print(f"   ⚠️ Cover image draw failed: {img_err}")
                
                # Title below image
                c.setFillColorRGB(0.16, 0.13, 0.09)  # dark
                c.setFont(hebrew_font, 36)
                title = fix_hebrew(book_title)
                title_width = c.stringWidth(title, hebrew_font, 36)
                title_y = hero_y - 60  # 60pt below image
                c.drawString((width - title_width) / 2, title_y, title)
                
                # Subtitle below title
                c.setFont(hebrew_font, 16)
                subtitle = fix_hebrew("מבית לילוש טובוש")
                sub_width = c.stringWidth(subtitle, hebrew_font, 16)
                c.drawString((width - sub_width) / 2, title_y - 40, subtitle)
            else:
                # Fallback: text-only cover (same as before)
                print(f"   ⚠️ No hero image available, using text-only cover")
                c.setFillColorRGB(0.16, 0.13, 0.09)  # dark
                c.setFont(hebrew_font, 36)
                title = fix_hebrew(book_title)
                title_width = c.stringWidth(title, hebrew_font, 36)
                c.drawString((width - title_width) / 2, height - 200, title)
                
                c.setFont(hebrew_font, 16)
                subtitle = fix_hebrew("מבית לילוש טובוש")
                sub_width = c.stringWidth(subtitle, hebrew_font, 16)
                c.drawString((width - sub_width) / 2, height - 240, subtitle)
            
            c.showPage()
            
            # ====== Story Pages ======
            for i, page in enumerate(pages):
                print(f"   🖼️ Adding page {i+1}/{len(pages)}...")
                
                # Page number - fix bidi issue with digit
                c.setFillColorRGB(0.36, 0.29, 0.21)
                c.setFont(hebrew_font, 10)
                # 🔧 FIX (2026-09-25 20:15): draw number and text separately
                # so bidi doesn't eat the digit
                page_num_text = fix_hebrew("עמוד")
                page_num_digit = str(i + 1)
                c.drawString(width - 100, 30, f"{page_num_digit} {page_num_text}")
                
                # ===== IMAGE =====
                # 🔧 FIX (2026-09-25 20:15): support both imageUrl (old) and image_url (new)
                image_url = page.get('imageUrl') or page.get('image_url')
                if image_url:
                    img_reader = load_image_for_pdf(image_url)
                    if img_reader:
                        # Image position - top half of page
                        img_width = width - 80  # margin 40 each side
                        img_height = height * 0.55  # top 55% of page
                        img_x = 40
                        img_y = height - img_height - 60  # 60 from top
                        
                        try:
                            c.drawImage(
                                img_reader,
                                img_x, img_y,
                                width=img_width,
                                height=img_height,
                                preserveAspectRatio=True,
                                anchor='c'
                            )
                            print(f"      ✅ Image added")
                        except Exception as img_err:
                            print(f"      ⚠️ Image draw failed: {img_err}")
                
                # ===== TEXT =====
                c.setFillColorRGB(0.16, 0.13, 0.09)
                c.setFont(hebrew_font, 16)
                text = page.get('text', '')
                
                # Split and reverse for Hebrew (each line individually)
                if has_bidi and any(ord(ch) > 127 for ch in text):
                    # Hebrew: split, fix each line, then layout
                    raw_lines = simpleSplit(text, hebrew_font, 16, width - 100)
                    text_lines = [fix_hebrew(line) for line in raw_lines]
                else:
                    text_lines = simpleSplit(text, hebrew_font, 16, width - 100)
                
                # Text in bottom half
                y_position = height * 0.35  # ~35% from bottom
                for line in text_lines:
                    line_width = c.stringWidth(line, hebrew_font, 16)
                    c.drawString((width - line_width) / 2, y_position, line)
                    y_position -= 24
                
                c.showPage()
            
            c.save()
            
            pdf_data = buffer.getvalue()
            buffer.close()
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/pdf')
            
            # 🔧 FIX: תמיכה בשמות קבצים בעברית ע"פ RFC 5987
            try:
                child_name.encode('latin-1')
                self.send_header('Content-Disposition', f'attachment; filename="lilush_{child_name}.pdf"')
            except UnicodeEncodeError:
                from urllib.parse import quote
                ascii_fallback = "lilush_book.pdf"
                utf8_filename = quote(f"lilush_{child_name}.pdf", safe='')
                self.send_header(
                    'Content-Disposition',
                    f'attachment; filename="{ascii_fallback}"; filename*=UTF-8\'\'{utf8_filename}'
                )
            
            self.send_header('Content-Length', len(pdf_data))
            self.end_headers()
            self.wfile.write(pdf_data)
            
            print(f"✅ PDF done ({len(pdf_data)} bytes)")
            
        except Exception as e:
            print(f"❌ PDF error: {str(e)}")
            import traceback
            traceback.print_exc()
            self.send_json_response({'error': str(e)}, status=500)
    
    def send_json_response(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    
    def log_message(self, format, *args):
        if self.path.startswith('/api/'):
            return
        SimpleHTTPRequestHandler.log_message(self, format, *args)
    
    # ==========================================
    # 🤖 AI Training Endpoints (NEW!)
    # ==========================================
    
    def handle_train_model(self):
        """מאמן מודל AI על בסיס תמונות הילד"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            photos = data.get('photos', [])
            child_name = data.get('child_name', 'child')
            
            print(f"\n🤖 Starting AI Training")
            print(f"📸 Photos: {len(photos)}")
            print(f"👤 Name: {child_name}")
            
            if not REPLICATE_API_TOKEN:
                raise Exception('Replicate API token not configured')
            
            if len(photos) < 5:
                raise Exception('Need at least 5 photos for training')
            
            # Start training
            training_id = self.start_replicate_training(photos, child_name)
            
            if training_id:
                print(f"✅ Training started: {training_id}")
                
                self.send_json_response({
                    'success': True,
                    'training_id': training_id,
                    'message': 'Training started successfully',
                    'estimated_time': '5-10 minutes'
                })
            else:
                raise Exception('Failed to start training')
                
        except Exception as e:
            print(f"❌ Training error: {str(e)}")
            import traceback
            traceback.print_exc()
            self.send_json_response({'error': str(e)}, status=500)
    
    def start_replicate_training(self, photos, child_name):
        """מתחיל אימון ב-Replicate - גרסה פשוטה"""
        try:
            if not REPLICATE_API_TOKEN:
                raise Exception('No Replicate token')
            
            print(f"  🚀 REAL Replicate Training starting...")
            print(f"  📸 Photos: {len(photos)}")
            
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            # Create ZIP from photos
            zip_b64 = self.create_zip_from_photos(photos)
            if not zip_b64:
                raise Exception('Failed to create ZIP')
            
            # Simplified Training - try without specific version first
            print(f"  🔍 Checking available training options...")
            
            # Try simple prediction first to test
            training_data = {
                "input": {
                    "input_images": f"data:application/zip;base64,{zip_b64}",
                    "steps": 500,
                    "trigger_word": child_name
                }
            }
            
            headers = {
                'Authorization': f'Token {REPLICATE_API_TOKEN}',
                'Content-Type': 'application/json'
            }
            
            # Try the trainings endpoint
            training_url = 'https://api.replicate.com/v1/models/ostris/flux-dev-lora-trainer/versions/4a78013f38e8c316fb9bdb7b8b7f81c0059fc7e127e60f03c90fd639b3e6408c/trainings'
            
            req = urllib.request.Request(
                'https://api.replicate.com/v1/trainings',
                data=json.dumps(training_data).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            print(f"  📤 Sending training request to Replicate...")
            
            with urllib.request.urlopen(req, timeout=60, context=ctx) as response:
                result = json.loads(response.read().decode('utf-8'))
                training_id = result['id']
            
            print(f"  ✅ Training started: {training_id}")
            print(f"  ⏱️  This will take ~10 minutes...")
            
            return training_id
                
        except Exception as e:
            print(f"  ❌ Training error: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def create_zip_from_photos(self, photos):
        """יוצר ZIP מתמונות base64"""
        try:
            import zipfile
            from io import BytesIO
            
            zip_buffer = BytesIO()
            
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                for i, photo_b64 in enumerate(photos):
                    # Remove data:image/... prefix
                    if ',' in photo_b64:
                        photo_b64 = photo_b64.split(',')[1]
                    
                    photo_data = base64.b64decode(photo_b64)
                    zip_file.writestr(f'photo_{i+1}.jpg', photo_data)
            
            zip_data = zip_buffer.getvalue()
            return base64.b64encode(zip_data).decode()
            
        except Exception as e:
            print(f"  ⚠️ ZIP creation error: {str(e)}")
            return None
    
    def handle_training_status(self, training_id):
        """בודק סטטוס של training"""
        try:
            # Mock implementation for MVP
            # In production, this would check real Replicate API
            
            if training_id.startswith('mock_training_'):
                # Simulate training completion after a short delay
                # In real implementation, this would poll Replicate
                
                # Extract model ID from training ID
                model_id = training_id.replace('mock_training_', '')
                
                # For demo purposes, mark as succeeded immediately
                response_data = {
                    'status': 'succeeded',
                    'id': training_id,
                    'model_id': model_id
                }
                
                print(f"✅ Mock training completed: {model_id}")
                
                self.send_json_response(response_data)
                return
            
            # If it's a real Replicate training ID, check it properly
            if not REPLICATE_API_TOKEN:
                raise Exception('Replicate API token not configured')
            
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            headers = {
                'Authorization': f'Token {REPLICATE_API_TOKEN}',
                'Content-Type': 'application/json'
            }
            
            req = urllib.request.Request(
                f'https://api.replicate.com/v1/trainings/{training_id}',
                headers=headers
            )
            
            with urllib.request.urlopen(req, timeout=30, context=ctx) as response:
                result = json.loads(response.read().decode('utf-8'))
                
                status = result.get('status')
                
                response_data = {
                    'status': status,
                    'id': training_id
                }
                
                if status == 'succeeded':
                    model_version = result.get('output', {}).get('version')
                    if model_version:
                        response_data['model_id'] = model_version
                        print(f"✅ Training completed: {model_version}")
                
                elif status == 'failed':
                    error = result.get('error', 'Unknown error')
                    response_data['error'] = error
                    print(f"❌ Training failed: {error}")
                
                self.send_json_response(response_data)
                
        except Exception as e:
            print(f"❌ Status check error: {str(e)}")
            self.send_json_response({'error': str(e)}, status=500)


def run_server(port=None):
    if port is None:
        port = int(os.environ.get('PORT', 8000))
    
    print("\n" + "="*60)
    print("🚀 לילוש טובוש")
    print("="*60)
    print(f"🍌 Nano Banana (Gemini): {'ON' if HAS_GEMINI else 'OFF - CHECK GEMINI_API_KEY!'}")
    print(f"🧠 Claude API: {'ON' if CLAUDE_API_KEY and CLAUDE_API_KEY != 'YOUR_CLAUDE_KEY_HERE' else 'OFF - CHECK CLAUDE_API_KEY!'}")
    print(f"☁️  Cloudinary: {'ON (' + CLOUDINARY_CLOUD_NAME + ')' if CLOUDINARY_CLOUD_NAME else 'OFF'}")
    print(f"🔄 Legacy /app engine (IMAGE_MODE): {IMAGE_MODE}")
    print(f"📡 Port: {port}")
    print("="*60 + "\n")
    
    server_address = ('', port)
    httpd = HTTPServer(server_address, CORSRequestHandler)
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Stopped!")


if __name__ == '__main__':
    run_server()
