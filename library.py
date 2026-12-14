# library.py
"""
SQLite data layer for the music player.

Tables:
  tracks          - every song the app has ever seen, one row per file path
  playlists       - user-created playlists
  playlist_tracks - join table: which tracks are in which playlist, and in what order

A song can live in any number of playlists. Tracks are referenced by integer id,
so renaming or moving a file only breaks that one row, not every playlist entry.
"""

import os
import sqlite3
from contextlib import contextmanager

DB_VERSION = 1


class Library:
    def __init__(self, db_path=None):
        if db_path is None:
            # Sits next to the app; swap for QStandardPaths later if you want it
            # in AppData instead.
            db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library.db")
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._create_schema()

    # ---------------------------------------------------------------- schema
    def _create_schema(self):
        with self._tx() as cur:
            # 1. Read the version BEFORE touching anything.
            cur.execute("PRAGMA user_version")
            version = cur.fetchone()[0]

            # 2. Create whatever is missing (safe to run every startup).
            cur.execute("""
                CREATE TABLE IF NOT EXISTS tracks (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    path        TEXT NOT NULL UNIQUE,
                    title       TEXT,
                    artist      TEXT,
                    album       TEXT,
                    duration_ms INTEGER,
                    added_at    TEXT NOT NULL DEFAULT (datetime('now'))
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS playlists (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    name       TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS playlist_tracks (
                    playlist_id INTEGER NOT NULL REFERENCES playlists(id) ON DELETE CASCADE,
                    track_id    INTEGER NOT NULL REFERENCES tracks(id)    ON DELETE CASCADE,
                    position    INTEGER NOT NULL,
                    PRIMARY KEY (playlist_id, track_id),
                    UNIQUE (playlist_id, position)
                )
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_pt_track ON playlist_tracks(track_id)")

            # Match decisions from the playlist CSV import. One row per
            # (CSV row, candidate track) pair the user accepted or rejected.
            cur.execute("""
                CREATE TABLE IF NOT EXISTS match_feedback (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    csv_title  TEXT NOT NULL,
                    csv_artist TEXT NOT NULL,
                    track_id   INTEGER REFERENCES tracks(id) ON DELETE CASCADE,
                    accepted   INTEGER NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now')),
                    UNIQUE (csv_title, csv_artist, track_id)
                )
            """)

            # 3. Stamp the version last, only if it's behind.
            if version < DB_VERSION:
                cur.execute(f"PRAGMA user_version = {DB_VERSION}")

    @contextmanager
    def _tx(self):
        cur = self.conn.cursor()
        try:
            yield cur
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    # ---------------------------------------------------------------- tracks
    def add_track(self, path, title=None, artist=None, album=None, duration_ms=None):
        """Insert a track, or update its metadata if the path already exists.
        Returns the track id either way."""
        path = os.path.abspath(path)
        if duration_ms is None:
            try:
                import mutagen
                f = mutagen.File(path)
                if f is not None and getattr(f, "info", None):
                    duration_ms = int(f.info.length * 1000)
            except Exception:
                pass

        with self._tx() as cur:
            cur.execute("SELECT id FROM tracks WHERE path = ?", (path,))
            row = cur.fetchone()
            if row:
                cur.execute(
                    """UPDATE tracks SET title=?, artist=?, album=?, duration_ms=?
                       WHERE id=?""",
                    (title, artist, album, duration_ms, row["id"]),
                )
                return row["id"]
            cur.execute(
                """INSERT INTO tracks (path, title, artist, album, duration_ms)
                   VALUES (?, ?, ?, ?, ?)""",
                (path, title, artist, album, duration_ms),
            )
            return cur.lastrowid

    def get_track(self, track_id):
        with self._tx() as cur:
            cur.execute("SELECT * FROM tracks WHERE id = ?", (track_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def get_track_by_path(self, path):
        with self._tx() as cur:
            cur.execute("SELECT * FROM tracks WHERE path = ?", (os.path.abspath(path),))
            row = cur.fetchone()
            return dict(row) if row else None

    # ------------------------------------------------------------- playlists
    def create_playlist(self, name):
        with self._tx() as cur:
            cur.execute("INSERT INTO playlists (name) VALUES (?)", (name,))
            return cur.lastrowid

    def rename_playlist(self, playlist_id, new_name):
        with self._tx() as cur:
            cur.execute("UPDATE playlists SET name = ? WHERE id = ?", (new_name, playlist_id))

    def delete_playlist(self, playlist_id):
        with self._tx() as cur:
            cur.execute("DELETE FROM playlists WHERE id = ?", (playlist_id,))

    def list_playlists(self):
        """All playlists with a track count, newest first."""
        with self._tx() as cur:
            cur.execute("""
                SELECT p.id, p.name, p.created_at,
                       COUNT(pt.track_id) AS track_count
                FROM playlists p
                LEFT JOIN playlist_tracks pt ON pt.playlist_id = p.id
                GROUP BY p.id
                ORDER BY p.created_at DESC
            """)
            return [dict(r) for r in cur.fetchall()]

    def get_playlist_tracks(self, playlist_id):
        """Tracks in a playlist, in order."""
        with self._tx() as cur:
            cur.execute("""
                SELECT t.*, pt.position
                FROM playlist_tracks pt
                JOIN tracks t ON t.id = pt.track_id
                WHERE pt.playlist_id = ?
                ORDER BY pt.position
            """, (playlist_id,))
            return [dict(r) for r in cur.fetchall()]

    def add_to_playlist(self, playlist_id, track_id, position=None):
        """Append a track (or insert at `position`). Silently ignores duplicates."""
        with self._tx() as cur:
            cur.execute(
                "SELECT 1 FROM playlist_tracks WHERE playlist_id=? AND track_id=?",
                (playlist_id, track_id),
            )
            if cur.fetchone():
                return False

            cur.execute(
                "SELECT COALESCE(MAX(position), -1) + 1 AS next FROM playlist_tracks WHERE playlist_id=?",
                (playlist_id,),
            )
            next_pos = cur.fetchone()["next"]
            if position is None or position >= next_pos:
                position = next_pos
            else:
                # Park everything at/after the insertion point out of the way first,
                # so the UNIQUE(playlist_id, position) constraint never trips mid-shift.
                cur.execute(
                    """UPDATE playlist_tracks SET position = -(position + 2)
                       WHERE playlist_id = ? AND position >= ?""",
                    (playlist_id, position),
                )
                cur.execute(
                    """UPDATE playlist_tracks SET position = -position - 1
                       WHERE playlist_id = ? AND position < 0""",
                    (playlist_id,),
                )
            cur.execute(
                "INSERT INTO playlist_tracks (playlist_id, track_id, position) VALUES (?, ?, ?)",
                (playlist_id, track_id, position),
            )
            return True

    def remove_from_playlist(self, playlist_id, track_id):
        """Remove a track and close the gap in positions."""
        with self._tx() as cur:
            cur.execute(
                "SELECT position FROM playlist_tracks WHERE playlist_id=? AND track_id=?",
                (playlist_id, track_id),
            )
            row = cur.fetchone()
            if not row:
                return False
            pos = row["position"]
            cur.execute(
                "DELETE FROM playlist_tracks WHERE playlist_id=? AND track_id=?",
                (playlist_id, track_id),
            )
            cur.execute(
                "UPDATE playlist_tracks SET position = position - 1 WHERE playlist_id=? AND position > ?",
                (playlist_id, pos),
            )
            return True

    def move_in_playlist(self, playlist_id, track_id, new_position):
        """Drag-to-reorder support: move a track to a new index."""
        with self._tx() as cur:
            cur.execute(
                "SELECT position FROM playlist_tracks WHERE playlist_id=? AND track_id=?",
                (playlist_id, track_id),
            )
            row = cur.fetchone()
            if not row:
                return False
            old = row["position"]
            cur.execute(
                "SELECT COUNT(*) AS n FROM playlist_tracks WHERE playlist_id=?", (playlist_id,)
            )
            count = cur.fetchone()["n"]
            new_position = max(0, min(new_position, count - 1))
            if new_position == old:
                return True

            # Park the moved row, then park the whole range it crosses, so no
            # intermediate UPDATE can collide on UNIQUE(playlist_id, position).
            cur.execute(
                "UPDATE playlist_tracks SET position = -1 WHERE playlist_id=? AND track_id=?",
                (playlist_id, track_id),
            )
            if new_position < old:
                cur.execute(
                    """UPDATE playlist_tracks SET position = -(position + 2)
                       WHERE playlist_id=? AND position >= ? AND position < ?""",
                    (playlist_id, new_position, old),
                )
                cur.execute(
                    """UPDATE playlist_tracks SET position = -position - 1
                       WHERE playlist_id=? AND position < 0 AND position != -1""",
                    (playlist_id,),
                )
            else:
                cur.execute(
                    """UPDATE playlist_tracks SET position = -(position + 2)
                       WHERE playlist_id=? AND position > ? AND position <= ?""",
                    (playlist_id, old, new_position),
                )
                cur.execute(
                    """UPDATE playlist_tracks SET position = -position - 1
                       WHERE playlist_id=? AND position < 0 AND position != -1""",
                    (playlist_id,),
                )
            cur.execute(
                "UPDATE playlist_tracks SET position = ? WHERE playlist_id=? AND track_id=?",
                (new_position, playlist_id, track_id),
            )
            return True

    def close(self):
        self.conn.close()

    def list_all_tracks(self):
        """Every track in the library, for fuzzy matching during playlist import."""
        with self._tx() as cur:
            cur.execute("SELECT id, title, artist, album, path FROM tracks")
            return [dict(r) for r in cur.fetchall()]

    def get_feedback(self, csv_title, csv_artist):
        """Return {track_id: accepted_bool} for a previously seen CSV row."""
        rows = self.conn.execute(
            "SELECT track_id, accepted FROM match_feedback "
            "WHERE csv_title = ? AND csv_artist = ?",
            (csv_title, csv_artist),
        ).fetchall()
        return {r["track_id"]: bool(r["accepted"]) for r in rows}

    def add_feedback(self, csv_title, csv_artist, track_id, accepted):
        """Record a decision. Re-deciding the same pair overwrites it."""
        self.conn.execute(
            "INSERT INTO match_feedback (csv_title, csv_artist, track_id, accepted) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(csv_title, csv_artist, track_id) "
            "DO UPDATE SET accepted = excluded.accepted, "
            "created_at = CURRENT_TIMESTAMP",
            (csv_title, csv_artist, track_id, 1 if accepted else 0),
        )
        self.conn.commit()

    def all_feedback(self):
        """Every decision, for step 5 later."""
        return self.conn.execute(
            "SELECT * FROM match_feedback ORDER BY created_at"
        ).fetchall()
