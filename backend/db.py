import datetime
import json
import os
import sqlite3

from dotenv import load_dotenv

try:
    import mysql.connector
except Exception:
    mysql = None

try:
    import redis
except Exception:
    redis = None

load_dotenv()

DEFAULT_DB_PATH = os.path.join(os.path.dirname(__file__), "intel.db")


def _resolve_sqlite_path():
    env_path = os.getenv("DB_PATH")
    if env_path:
        if os.path.isabs(env_path):
            return env_path
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(project_root, env_path)
    return DEFAULT_DB_PATH


DB_PATH = _resolve_sqlite_path()
DB_BACKEND = os.getenv("DB_BACKEND", "auto").lower()

MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "sentinel_iot")

REDIS_URL = os.getenv("REDIS_URL")
REDIS_HOST = os.getenv("REDIS_HOST", "127.0.0.1")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
CACHE_TTL_SECONDS = int(os.getenv("REDIS_CACHE_TTL_SECONDS", "10"))

FEED_CACHE_KEY = "threat:feed:ips"
STATS_CACHE_KEY = "threat:dashboard:stats"


def _mysql_credentials_present():
    return bool(MYSQL_HOST and MYSQL_USER and MYSQL_DATABASE)


def _use_mysql():
    if DB_BACKEND == "mysql":
        return True
    if DB_BACKEND == "sqlite":
        return False
    return _mysql_credentials_present() and mysql is not None


def _get_mysql_connection(database_name=None):
    if mysql is None:
        raise RuntimeError("mysql-connector-python is not installed")
    return mysql.connector.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=database_name or MYSQL_DATABASE,
        autocommit=True,
    )


def _get_sqlite_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _get_cache_client():
    if redis is None:
        return None
    try:
        if REDIS_URL:
            client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
        else:
            client = redis.Redis(
                host=REDIS_HOST,
                port=REDIS_PORT,
                db=REDIS_DB,
                decode_responses=True,
            )
        client.ping()
        return client
    except Exception:
        return None


def _cache_get_json(key):
    client = _get_cache_client()
    if not client:
        return None
    try:
        raw = client.get(key)
        if not raw:
            return None
        return json.loads(raw)
    except Exception:
        return None


def _cache_set_json(key, value, ttl_seconds=CACHE_TTL_SECONDS):
    client = _get_cache_client()
    if not client:
        return
    try:
        client.setex(key, ttl_seconds, json.dumps(value))
    except Exception:
        return


def invalidate_threat_cache():
    client = _get_cache_client()
    if not client:
        return
    try:
        keys = list(client.scan_iter(f"{FEED_CACHE_KEY}:*"))
        if keys:
            client.delete(*keys)
        client.delete(STATS_CACHE_KEY)
    except Exception:
        return


def init_db():
    if _use_mysql():
        conn = _get_mysql_connection(database_name=None)
        try:
            cursor = conn.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}`")
            cursor.close()
        finally:
            conn.close()

        conn = _get_mysql_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS attacks (
                    id BIGINT PRIMARY KEY AUTO_INCREMENT,
                    ip VARCHAR(64) NOT NULL,
                    type VARCHAR(64) NOT NULL,
                    timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_attacks_ip (ip),
                    INDEX idx_attacks_ts (timestamp),
                    INDEX idx_attacks_type (type)
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS malware (
                    id BIGINT PRIMARY KEY AUTO_INCREMENT,
                    hash VARCHAR(128) NOT NULL,
                    family VARCHAR(128),
                    timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_malware_hash (hash)
                )
                """
            )
            cursor.close()
        finally:
            conn.close()
        return

    conn = _get_sqlite_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS attacks (
                id INTEGER PRIMARY KEY,
                ip TEXT,
                type TEXT,
                timestamp TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS malware (
                id INTEGER PRIMARY KEY,
                hash TEXT,
                family TEXT,
                timestamp TEXT
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def record_attack(ip, attack_type, timestamp=None):
    ts = timestamp or datetime.datetime.utcnow()

    if _use_mysql():
        conn = _get_mysql_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO attacks (ip, type, timestamp) VALUES (%s, %s, %s)",
                (ip, attack_type, ts),
            )
            cursor.close()
        finally:
            conn.close()
    else:
        conn = _get_sqlite_connection()
        try:
            ts_str = ts.isoformat()
            conn.execute(
                "INSERT INTO attacks (ip, type, timestamp) VALUES (?, ?, ?)",
                (ip, attack_type, ts_str),
            )
            conn.commit()
        finally:
            conn.close()

    invalidate_threat_cache()


def get_top_ips(limit=100):
    if _use_mysql():
        conn = _get_mysql_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT ip, COUNT(*) AS count FROM attacks GROUP BY ip ORDER BY count DESC LIMIT %s",
                (limit,),
            )
            rows = cursor.fetchall()
            cursor.close()
            return [{"ip": r["ip"], "count": int(r["count"])} for r in rows]
        finally:
            conn.close()

    conn = _get_sqlite_connection()
    try:
        rows = conn.execute(
            "SELECT ip, count(*) as count FROM attacks GROUP BY ip ORDER BY count DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [{"ip": r["ip"], "count": r["count"]} for r in rows]
    finally:
        conn.close()


def get_top_ips_cached(limit=100):
    cache_key = f"{FEED_CACHE_KEY}:{limit}"
    cached = _cache_get_json(cache_key)
    if cached is not None:
        return cached

    data = get_top_ips(limit=limit)
    _cache_set_json(cache_key, data)
    return data


def get_dashboard_stats():
    if _use_mysql():
        conn = _get_mysql_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT COUNT(*) AS c FROM attacks")
            total = int(cursor.fetchone()["c"])

            cursor.execute("SELECT COUNT(*) AS c FROM attacks WHERE DATE(timestamp) = UTC_DATE()")
            today_count = int(cursor.fetchone()["c"])

            cursor.execute("SELECT COUNT(DISTINCT type) AS c FROM attacks")
            campaigns = int(cursor.fetchone()["c"])

            cursor.execute("SELECT ip, COUNT(*) AS c FROM attacks GROUP BY ip ORDER BY c DESC LIMIT 1")
            top_ip_row = cursor.fetchone()
            top_source = f"{top_ip_row['ip']}" if top_ip_row else "None"

            cursor.execute("SELECT ip, type, timestamp FROM attacks ORDER BY id DESC LIMIT 5")
            recent_rows = cursor.fetchall()
            cursor.close()
        finally:
            conn.close()

        recent_activity = [
            {
                "source": r["ip"],
                "port": "23/22",
                "signature": f"Auth.Brute.{r['type']}",
                "status": "Logged",
                "timestamp": r["timestamp"].isoformat() if hasattr(r["timestamp"], "isoformat") else str(r["timestamp"]),
            }
            for r in recent_rows
        ]

        return {
            "attacks_today": today_count,
            "total_attacks": total,
            "active_campaigns": campaigns,
            "top_country": top_source,
            "recent_activity": recent_activity,
        }

    conn = _get_sqlite_connection()
    try:
        total = conn.execute("SELECT count(*) as c FROM attacks").fetchone()["c"]

        today_str = datetime.datetime.utcnow().strftime("%Y-%m-%d")
        today_count = conn.execute(
            "SELECT count(*) as c FROM attacks WHERE timestamp LIKE ?",
            (f"{today_str}%",),
        ).fetchone()["c"]

        campaigns = conn.execute("SELECT count(DISTINCT type) as c FROM attacks").fetchone()["c"]

        top_ip_row = conn.execute(
            "SELECT ip, count(*) as c FROM attacks GROUP BY ip ORDER BY c DESC LIMIT 1"
        ).fetchone()
        top_source = f"{top_ip_row['ip']}" if top_ip_row else "None"

        recent_rows = conn.execute(
            "SELECT ip, type, timestamp FROM attacks ORDER BY id DESC LIMIT 5"
        ).fetchall()

        recent_activity = [
            {
                "source": r["ip"],
                "port": "23/22",
                "signature": f"Auth.Brute.{r['type']}",
                "status": "Logged",
                "timestamp": r["timestamp"],
            }
            for r in recent_rows
        ]

        return {
            "attacks_today": today_count,
            "total_attacks": total,
            "active_campaigns": campaigns,
            "top_country": top_source,
            "recent_activity": recent_activity,
        }
    finally:
        conn.close()


def get_dashboard_stats_cached():
    cached = _cache_get_json(STATS_CACHE_KEY)
    if cached is not None:
        return cached

    data = get_dashboard_stats()
    _cache_set_json(STATS_CACHE_KEY, data)
    return data
