"""
Memory Manager - Dual-layer memory: Redis (fast, session) + SQLite (persistent, long-term).
Falls back gracefully to SQLite-only if Redis is not available.
"""

import json
import os
import sqlite3
import uuid
from datetime import datetime
from typing import Optional
from src.utils.logger import get_logger

logger = get_logger(__name__)

DB_PATH = os.getenv("MEMORY_DB_PATH", "data/orchestrator_memory.db")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
MEMORY_TTL = int(os.getenv("MEMORY_TTL_SECONDS", "3600"))


class MemoryManager:
    def __init__(self):
        self.redis = self._init_redis()
        self._init_sqlite()

    def _init_redis(self):
        try:
            import redis
            r = redis.from_url(REDIS_URL, decode_responses=True)
            r.ping()
            logger.info("Redis connected — using dual-layer memory")
            return r
        except Exception:
            logger.info("Redis unavailable — using SQLite-only memory")
            return None

    def _init_sqlite(self):
        os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    task TEXT NOT NULL,
                    plan TEXT,
                    final_answer TEXT NOT NULL,
                    agents_used TEXT,
                    tokens_used INTEGER,
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_session ON memories(session_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_task ON memories(task)")
            conn.commit()

    def save(self, session_id: str, task: str, plan: dict, results: dict, final_answer: str) -> str:
        """Persist a completed orchestration run to memory."""
        memory_id = str(uuid.uuid4())
        agents_used = list({r["agent"] for r in results.values()})
        tokens_used = sum(r["tokens"]["input"] + r["tokens"]["output"] for r in results.values())
        created_at = datetime.utcnow().isoformat()

        # SQLite (persistent)
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO memories VALUES (?,?,?,?,?,?,?,?)",
                (memory_id, session_id, task, json.dumps(plan), final_answer,
                 json.dumps(agents_used), tokens_used, created_at)
            )
            conn.commit()

        # Redis (fast session cache)
        if self.redis:
            try:
                key = f"session:{session_id}:memories"
                entry = json.dumps({"task": task, "answer": final_answer[:500], "created_at": created_at})
                self.redis.lpush(key, entry)
                self.redis.ltrim(key, 0, 19)  # Keep last 20 per session
                self.redis.expire(key, MEMORY_TTL)
            except Exception as e:
                logger.warning(f"Redis save failed: {e}")

        logger.info(f"Saved memory {memory_id} for session {session_id}")
        return memory_id

    def get_relevant(self, task: str, session_id: str, max_items: int = 5) -> str:
        """Retrieve relevant past context for a new task."""
        memories = []

        # Try Redis first (fast)
        if self.redis:
            try:
                key = f"session:{session_id}:memories"
                items = self.redis.lrange(key, 0, max_items - 1)
                for item in items:
                    m = json.loads(item)
                    memories.append(f"Past task: {m['task']}\nAnswer snippet: {m['answer']}")
            except Exception:
                pass

        # Fallback to SQLite keyword search
        if not memories:
            keywords = [w for w in task.lower().split() if len(w) > 4][:3]
            if keywords:
                with sqlite3.connect(DB_PATH) as conn:
                    placeholders = " OR ".join(["task LIKE ?" for _ in keywords])
                    rows = conn.execute(
                        f"SELECT task, final_answer FROM memories WHERE session_id=? AND ({placeholders}) ORDER BY created_at DESC LIMIT ?",
                        [session_id] + [f"%{k}%" for k in keywords] + [max_items]
                    ).fetchall()
                    for row in rows:
                        memories.append(f"Past task: {row[0]}\nAnswer snippet: {row[1][:300]}")

        if not memories:
            return ""

        return "RELEVANT MEMORY FROM PAST INTERACTIONS:\n" + "\n---\n".join(memories)

    def get_session_history(self, session_id: str, limit: int = 20) -> list[dict]:
        """Get full history for a session."""
        with sqlite3.connect(DB_PATH) as conn:
            rows = conn.execute(
                "SELECT id, task, agents_used, tokens_used, created_at FROM memories WHERE session_id=? ORDER BY created_at DESC LIMIT ?",
                (session_id, limit)
            ).fetchall()
        return [{"id": r[0], "task": r[1], "agents_used": json.loads(r[2] or "[]"), "tokens_used": r[3], "created_at": r[4]} for r in rows]

    def list_sessions(self, limit: int = 20) -> list[dict]:
        """List all sessions with summary stats."""
        with sqlite3.connect(DB_PATH) as conn:
            rows = conn.execute(
                """SELECT session_id, COUNT(*) as runs, SUM(tokens_used) as total_tokens, MAX(created_at) as last_active
                   FROM memories GROUP BY session_id ORDER BY last_active DESC LIMIT ?""",
                (limit,)
            ).fetchall()
        return [{"session_id": r[0], "total_runs": r[1], "total_tokens": r[2], "last_active": r[3]} for r in rows]

    def clear_session(self, session_id: str):
        """Clear all memory for a session."""
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("DELETE FROM memories WHERE session_id=?", (session_id,))
            conn.commit()
        if self.redis:
            try:
                self.redis.delete(f"session:{session_id}:memories")
            except Exception:
                pass
        logger.info(f"Cleared memory for session {session_id}")
