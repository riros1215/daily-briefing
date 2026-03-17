import os
import threading
import logging
from flask import Flask, render_template, jsonify, request
from apscheduler.schedulers.background import BackgroundScheduler
from news_fetcher import NewsFetcher
from config import DAILY_FETCH_HOUR, DAILY_FETCH_MINUTE

log = logging.getLogger(__name__)

app = Flask(__name__)
fetcher = NewsFetcher()

# ── 스케줄러: 매일 오전 자동 수집 ────────────────────────────────────────────
scheduler = BackgroundScheduler(timezone="Asia/Seoul")
scheduler.add_job(
    func=fetcher.fetch_all,
    trigger="cron",
    hour=DAILY_FETCH_HOUR,
    minute=DAILY_FETCH_MINUTE,
    id="daily_fetch",
)
scheduler.start()


# ── 서버 시작 후 백그라운드에서 뉴스 수집 ─────────────────────────────────────
def _initial_fetch():
    """서버가 먼저 켜진 뒤, 뒤에서 뉴스를 가져옴"""
    import time
    time.sleep(2)  # 서버 완전히 뜰 때까지 잠깐 대기
    if fetcher.get_total_count() == 0:
        log.info("첫 실행: 뉴스 수집 + 번역 시작")
        fetcher.fetch_all()
    else:
        fetcher.translate_untranslated()

threading.Thread(target=_initial_fetch, daemon=True).start()


# ── 라우트 ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/news")
def api_news():
    category    = request.args.get("category")
    subcategory = request.args.get("subcategory")
    page        = int(request.args.get("page", 1))
    per_page    = int(request.args.get("per_page", 20))
    result = fetcher.get_news(category, subcategory, page, per_page)
    return jsonify(result)


@app.route("/api/refresh", methods=["POST"])
def api_refresh():
    new_count = fetcher.fetch_all()
    fetcher.translate_untranslated()
    return jsonify({
        "status":     "ok",
        "new_count":  new_count,
        "message":    f"신규 {new_count}건 업데이트 완료",
        "last_fetch": fetcher.get_last_fetch(),
    })


@app.route("/api/read/<int:article_id>", methods=["POST"])
def api_mark_read(article_id):
    fetcher.mark_as_read(article_id)
    return jsonify({"status": "ok"})


@app.route("/api/read-all", methods=["POST"])
def api_mark_all_read():
    data        = request.get_json(silent=True) or {}
    category    = data.get("category")
    subcategory = data.get("subcategory")
    fetcher.mark_all_read(category, subcategory)
    return jsonify({"status": "ok"})


@app.route("/api/stats")
def api_stats():
    return jsonify({
        "stats":      fetcher.get_stats(),
        "last_fetch": fetcher.get_last_fetch(),
        "total":      fetcher.get_total_count(),
    })


# ── 로컬 실행 ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print()
    print("=" * 50)
    print(f"  서버 시작! http://localhost:{port}")
    print("  뉴스 수집은 백그라운드에서 진행됩니다")
    print("=" * 50)
    print()
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
