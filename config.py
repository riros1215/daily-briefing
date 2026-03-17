RSS_FEEDS = {
    "주식": {
        "미장": [
            {"name": "Yahoo Finance",  "url": "https://finance.yahoo.com/rss/topfinstories"},
            {"name": "CNBC Markets",   "url": "https://www.cnbc.com/id/20910258/device/rss/rss.html"},
            {"name": "Reuters 비즈니스","url": "https://feeds.reuters.com/reuters/businessNews"},
            {"name": "MarketWatch",    "url": "https://feeds.content.dowjones.io/public/rss/mw_topstories"},
            {"name": "Investing.com",  "url": "https://www.investing.com/rss/news_25.rss"},
        ],
        "국장": [
            {"name": "연합뉴스 경제",  "url": "https://www.yna.co.kr/rss/economy.xml"},
            {"name": "한국경제",       "url": "https://www.hankyung.com/feed/economy"},
            {"name": "매일경제",       "url": "https://www.mk.co.kr/rss/30000001/"},
            {"name": "이데일리",       "url": "https://rss.edaily.co.kr/edaily/section/economy_stock.xml"},
            {"name": "서울경제",       "url": "https://www.sedaily.com/RSS/S0101"},
        ],
    },
    "AI": {
        "영상제작": [
            {"name": "NoFilmSchool",      "url": "https://nofilmschool.com/rss"},
            {"name": "PremiumBeat",       "url": "https://www.premiumbeat.com/blog/feed/"},
            {"name": "Videomaker",        "url": "https://www.videomaker.com/feed/"},
            {"name": "FilmmakerMag",      "url": "https://filmmakermagazine.com/feed/"},
            {"name": "Motionographer",    "url": "https://motionographer.com/feed/"},
        ],
        "카메라 구도": [
            {"name": "PetaPixel",         "url": "https://petapixel.com/feed/"},
            {"name": "FStoppers",         "url": "https://fstoppers.com/rss.xml"},
            {"name": "DP School",         "url": "https://digital-photography-school.com/feed/"},
            {"name": "Photography Life",  "url": "https://photographylife.com/feed"},
            {"name": "ISO 1200",          "url": "https://www.iso1200.com/feeds/posts/default"},
        ],
        "대사": [
            {"name": "ScreenCraft",       "url": "https://screencraft.org/blog/feed/"},
            {"name": "Script Magazine",   "url": "https://scriptmag.com/feed"},
            {"name": "Bang2Write",        "url": "https://bang2write.com/feed"},
            {"name": "The Script Lab",    "url": "https://thescriptlab.com/feed/"},
            {"name": "Industrial Scripts","url": "https://industrialscripts.com/feed/"},
        ],
        "움직임": [
            {"name": "School of Motion",  "url": "https://www.schoolofmotion.com/blog/rss.xml"},
            {"name": "Motion Array",      "url": "https://motionarray.com/blog/feed/"},
            {"name": "Greyscalegorilla",  "url": "https://greyscalegorilla.com/blog/feed/"},
            {"name": "AEJuice Blog",      "url": "https://aejuice.com/blog/feed/"},
            {"name": "Lesterbanks",       "url": "https://lesterbanks.com/feed/"},
        ],
        "코딩": [
            {"name": "GitHub Blog",       "url": "https://github.blog/feed/"},
            {"name": "Dev.to",            "url": "https://dev.to/feed/"},
            {"name": "Stack Overflow",    "url": "https://stackoverflow.blog/feed/"},
            {"name": "Hacker News",       "url": "https://news.ycombinator.com/rss"},
            {"name": "freeCodeCamp",      "url": "https://www.freecodecamp.org/news/rss/"},
        ],
        "자동화": [
            {"name": "Zapier Blog",       "url": "https://zapier.com/blog/feeds/latest/"},
            {"name": "Make Blog",         "url": "https://www.make.com/en/blog/feed"},
            {"name": "InfoQ AI/ML",       "url": "https://www.infoq.com/ai-ml-data-eng/rss/"},
            {"name": "Towards DS",        "url": "https://towardsdatascience.com/feed"},
            {"name": "AI Business",       "url": "https://aibusiness.com/rss.xml"},
        ],
    },
}

# 뉴스 수집 설정
MAX_ARTICLES_PER_FEED = 15   # 피드당 최대 수집 수
NEWS_RETENTION_DAYS   = 30   # DB에 보관할 일수
DAILY_FETCH_HOUR      = 7    # 매일 오전 몇 시에 업데이트 (24h)
DAILY_FETCH_MINUTE    = 0
