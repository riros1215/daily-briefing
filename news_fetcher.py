import feedparser
import sqlite3
import re
import os
import time
import logging
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

# ── 번역기 초기화 ─────────────────────────────────────────────────────────────
try:
    from deep_translator import GoogleTranslator
    _translator = GoogleTranslator(source="auto", target="ko")
    TRANSLATOR_OK = True
    log.info("GoogleTranslator 로드 성공")
except ImportError:
    TRANSLATOR_OK = False
    log.warning("deep-translator 패키지 없음 — 번역 비활성화")

from config import RSS_FEEDS, MAX_ARTICLES_PER_FEED, NEWS_RETENTION_DAYS


class NewsFetcher:
    def __init__(self, db_path="data/news.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_db()

    # ── DB 초기화 & 마이그레이션 ─────────────────────────────────────────────
    def _init_db(self):
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS articles (
                    id           INTEGER PRIMARY KEY AUTOINCREMENT,
                    title        TEXT    NOT NULL,
                    url          TEXT    UNIQUE NOT NULL,
                    summary      TEXT,
                    source       TEXT,
                    category     TEXT,
                    subcategory  TEXT,
                    published_at TEXT,
                    fetched_at   TEXT    DEFAULT (datetime('now','localtime')),
                    is_read      INTEGER DEFAULT 0,
                    title_ko     TEXT,
                    summary_ko   TEXT
                );
                CREATE TABLE IF NOT EXISTS fetch_log (
                    id           INTEGER PRIMARY KEY AUTOINCREMENT,
                    fetched_at   TEXT    DEFAULT (datetime('now','localtime')),
                    new_articles INTEGER DEFAULT 0,
                    status       TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_cat  ON articles(category, subcategory);
                CREATE INDEX IF NOT EXISTS idx_read ON articles(is_read);
            """)
            for col in ["title_ko TEXT", "summary_ko TEXT"]:
                try:
                    conn.execute(f"ALTER TABLE articles ADD COLUMN {col}")
                except Exception:
                    pass

    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    # ── 텍스트 정제 ──────────────────────────────────────────────────────────
    @staticmethod
    def _clean(text: str, max_len=500) -> str:
        if not text:
            return ""
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"&\w+;", " ", text)        # HTML 엔티티 제거
        text = re.sub(r"\s+", " ", text).strip()
        return text[:max_len]

    @staticmethod
    def _parse_date(entry) -> str:
        for key in ("published", "updated", "created"):
            val = entry.get(key, "")
            if val:
                try:
                    return parsedate_to_datetime(val).strftime("%Y-%m-%d %H:%M:%S")
                except Exception:
                    pass
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ── 한국어 감지 ──────────────────────────────────────────────────────────
    @staticmethod
    def _is_korean(text: str) -> bool:
        """한국어 비율이 10% 이상이면 True"""
        if not text:
            return True
        korean_chars = len(re.findall(r"[\uAC00-\uD7A3]", text))
        total_alpha  = len(re.findall(r"[a-zA-Z\uAC00-\uD7A3]", text))
        if total_alpha == 0:
            return True
        return korean_chars / total_alpha > 0.3

    # ── 번역 (재시도 3회) ────────────────────────────────────────────────────
    def _translate(self, text: str) -> str:
        """영어 → 한국어 번역. 실패 시 None 반환 (원문과 구분하기 위해)"""
        if not text or len(text.strip()) < 3:
            return text or ""

        if self._is_korean(text):
            return text  # 이미 한국어

        if not TRANSLATOR_OK:
            return None  # 번역기 없으면 None

        for attempt in range(3):
            try:
                result = _translator.translate(text[:4900])
                if result and isinstance(result, str) and len(result.strip()) > 0:
                    time.sleep(0.2)  # 구글 과부하 방지
                    log.debug(f"번역 성공: {text[:30]}... → {result[:30]}...")
                    return result
                else:
                    log.warning(f"번역 빈 결과 (시도 {attempt+1}/3): {text[:40]}...")
            except Exception as e:
                log.warning(f"번역 실패 (시도 {attempt+1}/3): {e}")
                time.sleep(1.0 * (attempt + 1))  # 점점 오래 대기

        log.error(f"번역 최종 실패: {text[:50]}...")
        return None  # 3회 모두 실패

    # ── 피드 하나 파싱 ───────────────────────────────────────────────────────
    def _fetch_feed(self, feed_info: dict, category: str, subcategory: str) -> list:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        }
        try:
            feed = feedparser.parse(feed_info["url"], request_headers=headers)
            if not feed.entries:
                log.warning(f"피드 비어있음: {feed_info['name']} ({feed_info['url']})")
                return []

            articles = []
            for entry in feed.entries[:MAX_ARTICLES_PER_FEED]:
                url = entry.get("link", "").strip()
                if not url:
                    continue

                title   = self._clean(entry.get("title", "제목 없음"), 200)
                summary = self._clean(
                    entry.get("summary", entry.get("description", "")), 500
                )

                # 한국어 번역
                title_ko   = self._translate(title)
                summary_ko = self._translate(summary)

                articles.append({
                    "title":        title,
                    "url":          url,
                    "summary":      summary,
                    "source":       feed_info["name"],
                    "category":     category,
                    "subcategory":  subcategory,
                    "published_at": self._parse_date(entry),
                    "fetched_at":   datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "title_ko":     title_ko,
                    "summary_ko":   summary_ko,
                })
            return articles
        except Exception as e:
            log.warning(f"피드 오류 [{feed_info['name']}]: {e}")
            return []

    # ── DB 저장 (중복 URL 무시) ───────────────────────────────────────────────
    def _save(self, articles: list) -> int:
        new_count = 0
        with self._conn() as conn:
            for a in articles:
                cur = conn.execute(
                    """INSERT OR IGNORE INTO articles
                       (title, url, summary, source, category, subcategory,
                        published_at, fetched_at, title_ko, summary_ko)
                       VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (a["title"], a["url"], a["summary"], a["source"],
                     a["category"], a["subcategory"], a["published_at"],
                     a["fetched_at"], a["title_ko"], a["summary_ko"]),
                )
                if cur.rowcount:
                    new_count += 1
        return new_count

    # ── 기존 미번역 기사 번역 ─────────────────────────────────────────────────
    def translate_untranslated(self) -> int:
        """title_ko가 NULL이거나 원문과 동일한(=번역 안 된) 기사 재번역"""
        with self._conn() as conn:
            rows = conn.execute("""
                SELECT id, title, summary FROM articles
                WHERE title_ko IS NULL
                   OR title_ko = ''
                   OR title_ko = title
            """).fetchall()

        if not rows:
            log.info("미번역 기사 없음")
            return 0

        log.info(f"===  미번역 기사 {len(rows)}건 번역 시작  ===")
        translated = 0

        for i, row in enumerate(rows):
            title_ko   = self._translate(row["title"])
            summary_ko = self._translate(row["summary"])

            # 번역 성공한 것만 업데이트
            if title_ko and title_ko != row["title"]:
                with self._conn() as conn:
                    conn.execute(
                        "UPDATE articles SET title_ko=?, summary_ko=? WHERE id=?",
                        (title_ko, summary_ko or "", row["id"]),
                    )
                translated += 1

            if (i + 1) % 10 == 0:
                log.info(f"번역 진행: {i+1}/{len(rows)} (성공 {translated}건)")

        log.info(f"===  미번역 기사 번역 완료: {translated}/{len(rows)}건  ===")
        return translated

    # ── 만료 기사 정리 ───────────────────────────────────────────────────────
    def _cleanup_old(self):
        cutoff = (datetime.now() - timedelta(days=NEWS_RETENTION_DAYS)).strftime("%Y-%m-%d")
        with self._conn() as conn:
            conn.execute("DELETE FROM articles WHERE fetched_at < ?", (cutoff,))

    # ── 전체 피드 수집 ───────────────────────────────────────────────────────
    def fetch_all(self) -> int:
        log.info("=== 뉴스 수집 시작 ===")
        total_new = 0
        for category, subcats in RSS_FEEDS.items():
            for subcategory, feeds in subcats.items():
                for feed_info in feeds:
                    arts = self._fetch_feed(feed_info, category, subcategory)
                    new  = self._save(arts)
                    total_new += new
                    log.info(f"[{category}/{subcategory}] {feed_info['name']}: +{new}건")
        self._cleanup_old()
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO fetch_log (new_articles, status) VALUES (?,?)",
                (total_new, "ok"),
            )
        log.info(f"=== 수집 완료: 신규 {total_new}건 ===")
        return total_new

    # ── 기사 조회 ─────────────────────────────────────────────────────────────
    def get_news(self, category=None, subcategory=None, page=1, per_page=20) -> dict:
        offset = (page - 1) * per_page
        where, params = "1=1", []
        if category:
            where += " AND category=?"; params.append(category)
        if subcategory:
            where += " AND subcategory=?"; params.append(subcategory)

        with self._conn() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) FROM articles WHERE {where}", params
            ).fetchone()[0]
            rows = conn.execute(
                f"""SELECT * FROM articles WHERE {where}
                    ORDER BY published_at DESC, fetched_at DESC
                    LIMIT ? OFFSET ?""",
                params + [per_page, offset],
            ).fetchall()

        return {
            "total":    total,
            "page":     page,
            "per_page": per_page,
            "items":    [dict(r) for r in rows],
        }

    def mark_as_read(self, article_id: int):
        with self._conn() as conn:
            conn.execute("UPDATE articles SET is_read=1 WHERE id=?", (article_id,))

    def mark_all_read(self, category=None, subcategory=None):
        where, params = "1=1", []
        if category:
            where += " AND category=?"; params.append(category)
        if subcategory:
            where += " AND subcategory=?"; params.append(subcategory)
        with self._conn() as conn:
            conn.execute(f"UPDATE articles SET is_read=1 WHERE {where}", params)

    def get_stats(self) -> dict:
        with self._conn() as conn:
            rows = conn.execute("""
                SELECT category, subcategory,
                       COUNT(*) as total,
                       SUM(CASE WHEN is_read=0 THEN 1 ELSE 0 END) as unread
                FROM articles GROUP BY category, subcategory
            """).fetchall()
        stats = {}
        for r in rows:
            cat, sub = r["category"], r["subcategory"]
            stats.setdefault(cat, {})[sub] = {"total": r["total"], "unread": r["unread"]}
        return stats

    def get_last_fetch(self) -> str:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT fetched_at FROM fetch_log ORDER BY id DESC LIMIT 1"
            ).fetchone()
        return row["fetched_at"] if row else None

    def get_total_count(self) -> int:
        with self._conn() as conn:
            return conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
