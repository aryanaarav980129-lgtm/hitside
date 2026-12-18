"""Scam/Fake Tag & Bio Checker for Execute-Method processed accounts.

Features:
1. Discovers operator/manager sessions present in the bot holding ownership
   of tagged bots (`assets` table with `asset_type='bot' AND is_scam=1` plus
   explicit `tag_monitor_operators`).
2. Sends a lightweight DM ping ('.') from every executed account to the active
   operator/manager account so the DM dialog persists by numeric user_id even
   after Telegram strips the username on Scam/Fake tagging.
3. Persists executed accounts with customer (bot_user_id, bot_username),
   processed account (tg_user_id, tg_username, initial_bio, scam/fake flags),
   and checks every 12 hours for bio changes or Scam/Fake tag appearance,
   broadcasting updates to BOTH admins and the submitting user.
"""

import asyncio
import html as _html
import logging
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

import aiosqlite
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.types import PeerUser

logger = logging.getLogger("hitside.tag_checker")

CHECK_INTERVAL_SECONDS = 12 * 3600  # 12 hours


async def init_tag_checker_tables(db: aiosqlite.Connection) -> None:
    await db.execute(
        """
        CREATE TABLE IF NOT EXISTS tag_watch_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bot_user_id INTEGER NOT NULL,
            bot_username TEXT DEFAULT '',
            method_name TEXT DEFAULT '',
            tg_user_id INTEGER NOT NULL,
            tg_username TEXT DEFAULT '',
            tg_name TEXT DEFAULT '',
            initial_bio TEXT DEFAULT '',
            last_bio TEXT DEFAULT '',
            initial_scam INTEGER DEFAULT 0,
            initial_fake INTEGER DEFAULT 0,
            last_scam INTEGER DEFAULT 0,
            last_fake INTEGER DEFAULT 0,
            operator_tg_id INTEGER DEFAULT 0,
            status TEXT DEFAULT 'Monitoring',
            last_checked_at REAL DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )
    await db.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_tag_watch_tg_uid
        ON tag_watch_accounts (tg_user_id)
        """
    )
    await db.execute(
        """
        CREATE TABLE IF NOT EXISTS tag_monitor_operators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT DEFAULT '',
            tg_user_id INTEGER DEFAULT 0,
            tg_username TEXT DEFAULT '',
            session_string TEXT NOT NULL,
            is_active INTEGER DEFAULT 1,
            created_at TEXT NOT NULL
        )
        """
    )
    await db.commit()


async def get_operator_sessions(db_path: str) -> List[Dict[str, Any]]:
    """Return active operator/manager sessions from tag_monitor_operators and tagged bot owners in assets."""
    seen_sessions = set()
    operators: List[Dict[str, Any]] = []
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cur_op = await db.execute(
            "SELECT id, label, tg_user_id, tg_username, session_string FROM tag_monitor_operators "
            "WHERE is_active = 1 AND session_string != '' ORDER BY id ASC"
        )
        for r in await cur_op.fetchall():
            ss = (r["session_string"] or "").strip()
            if ss and ss not in seen_sessions:
                seen_sessions.add(ss)
                operators.append({
                    "source": "operator",
                    "source_id": int(r["id"]),
                    "label": r["label"] or "Operator",
                    "tg_user_id": int(r["tg_user_id"] or 0),
                    "tg_username": (r["tg_username"] or "").strip(),
                    "session_string": ss,
                })

        # Also auto-discover sessions holding ownership of tagged bots (or all bots if none flagged)
        cur_assets = await db.execute(
            "SELECT id, title, username, session_string, is_scam FROM assets "
            "WHERE asset_type = 'bot' AND session_string != '' ORDER BY is_scam DESC, id ASC"
        )
        for r in await cur_assets.fetchall():
            ss = (r["session_string"] or "").strip()
            if ss and ss not in seen_sessions:
                seen_sessions.add(ss)
                operators.append({
                    "source": "asset_bot_owner",
                    "source_id": int(r["id"]),
                    "label": f"{r['title'] or 'Bot Owner'} ({r['username'] or ''})",
                    "tg_user_id": 0,
                    "tg_username": "",
                    "session_string": ss,
                    "owns_tagged_bot": bool(r["is_scam"]),
                })
    return operators


async def resolve_and_cache_operator_identity(
    db_path: str,
    op: Dict[str, Any],
    make_client_fn: Callable[[Any, Any], TelegramClient],
    proxy: Any = None,
) -> Optional[Tuple[int, str]]:
    """Ensure operator tg_user_id / tg_username are known by querying its session once."""
    if op.get("tg_user_id") and int(op["tg_user_id"]) > 0:
        return int(op["tg_user_id"]), (op.get("tg_username") or "")

    client = make_client_fn(StringSession(op["session_string"]), proxy)
    try:
        await asyncio.wait_for(client.connect(), timeout=15)
        if not await client.is_user_authorized():
            return None
        me = await asyncio.wait_for(client.get_me(), timeout=10)
        if not me:
            return None
        op_uid = int(me.id)
        op_uname = f"@{me.username}" if getattr(me, "username", None) else ""
        op["tg_user_id"] = op_uid
        op["tg_username"] = op_uname
        if op.get("source") == "operator":
            async with aiosqlite.connect(db_path) as db:
                await db.execute(
                    "UPDATE tag_monitor_operators SET tg_user_id = ?, tg_username = ? WHERE id = ?",
                    (op_uid, op_uname, op["source_id"]),
                )
                await db.commit()
        else:
            # Persist discovered owner operator into tag_monitor_operators so future lookups need zero extra connects
            async with aiosqlite.connect(db_path) as db:
                cur = await db.execute(
                    "SELECT id FROM tag_monitor_operators WHERE session_string = ? LIMIT 1",
                    (op["session_string"],),
                )
                if not await cur.fetchone():
                    await db.execute(
                        "INSERT INTO tag_monitor_operators (label, tg_user_id, tg_username, session_string, is_active, created_at) "
                        "VALUES (?, ?, ?, ?, 1, ?)",
                        (
                            op.get("label") or "Tagged-Bot Manager",
                            op_uid,
                            op_uname,
                            op["session_string"],
                            datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
                        ),
                    )
                    await db.commit()
        return op_uid, op_uname
    except Exception as e:
        logger.debug(f"Could not resolve operator identity ({op.get('label')}): {e}")
        return None
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass


async def ping_operators_and_record_execution(
    db_path: str,
    client: TelegramClient,
    bot_user_id: int,
    bot_username: str,
    method_name: str,
    executed_username: str,
    make_client_fn: Callable[[Any, Any], TelegramClient],
    proxy: Any = None,
) -> Optional[int]:
    """
    On an executed account's live client:
    1) Capture numeric tg_user_id, full name, initial bio, initial scam/fake flags.
    2) Send a DM '.' to active operator/manager sessions owning tagged bots so the
       dialog persists by numeric ID even after username removal.
    3) Record entry into tag_watch_accounts.
    """
    me = await client.get_me()
    if not me:
        return None

    tg_user_id = int(me.id)
    tg_name = f"{getattr(me, 'first_name', '') or ''} {getattr(me, 'last_name', '') or ''}".strip()
    tg_uname = executed_username or (f"@{me.username}" if getattr(me, "username", None) else "")
    initial_scam = int(bool(getattr(me, "scam", False)))
    initial_fake = int(bool(getattr(me, "fake", False)))

    initial_bio = ""
    try:
        full = await asyncio.wait_for(client(GetFullUserRequest(me)), timeout=10)
        initial_bio = (getattr(getattr(full, "full_user", None), "about", "") or "").strip()
    except Exception:
        pass

    operators = await get_operator_sessions(db_path)
    primary_op_uid = 0

    for op in operators:
        resolved = await resolve_and_cache_operator_identity(db_path, op, make_client_fn, proxy=proxy)
        if not resolved:
            continue
        op_uid, op_uname = resolved
        if op_uid == tg_user_id:
            continue
        try:
            target = op_uname if op_uname else PeerUser(op_uid)
            ent = await asyncio.wait_for(client.get_entity(target), timeout=10)
            await asyncio.wait_for(client.send_message(ent, "."), timeout=10)
            if not primary_op_uid:
                primary_op_uid = op_uid
            break  # One successful operator DM ping is enough to keep dialog indexed
        except Exception as e:
            if op_uname and op_uid:
                try:
                    ent = await asyncio.wait_for(client.get_entity(PeerUser(op_uid)), timeout=10)
                    await asyncio.wait_for(client.send_message(ent, "."), timeout=10)
                    if not primary_op_uid:
                        primary_op_uid = op_uid
                    break
                except Exception:
                    pass
            logger.debug(f"Operator DM ping skipped for {tg_user_id} -> {op_uid}: {e}")

    now_ts = time.time()
    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    bot_uname_clean = f"@{bot_username.lstrip('@')}" if bot_username else ""

    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            """
            INSERT INTO tag_watch_accounts
            (bot_user_id, bot_username, method_name, tg_user_id, tg_username, tg_name,
             initial_bio, last_bio, initial_scam, initial_fake, last_scam, last_fake,
             operator_tg_id, status, last_checked_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Monitoring', ?, ?)
            """,
            (
                int(bot_user_id),
                bot_uname_clean,
                method_name or "",
                tg_user_id,
                tg_uname,
                tg_name,
                initial_bio,
                initial_bio,
                initial_scam,
                initial_fake,
                initial_scam,
                initial_fake,
                int(primary_op_uid),
                now_ts,
                now_str,
            ),
        )
        await db.commit()
    return tg_user_id


async def inspect_user_from_operator_client(
    client: TelegramClient, dialog_entities: Dict[int, Any], row: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """Fetch live user entity + bio + scam/fake status by numeric tg_user_id."""
    tg_uid = int(row["tg_user_id"])
    ent = dialog_entities.get(tg_uid)
    if ent is None:
        try:
            ent = await asyncio.wait_for(client.get_entity(PeerUser(tg_uid)), timeout=10)
        except Exception:
            uname = (row.get("tg_username") or "").lstrip("@").strip()
            if uname:
                try:
                    ent = await asyncio.wait_for(client.get_entity(uname), timeout=10)
                except Exception:
                    return None
            else:
                return None

    try:
        full = await asyncio.wait_for(client(GetFullUserRequest(ent)), timeout=12)
        users_list = getattr(full, "users", []) or []
        u_obj = users_list[0] if users_list else ent
        live_bio = (getattr(getattr(full, "full_user", None), "about", "") or "").strip()
        live_scam = bool(getattr(u_obj, "scam", False))
        live_fake = bool(getattr(u_obj, "fake", False))
        live_uname = f"@{u_obj.username}" if getattr(u_obj, "username", None) else ""
        live_name = f"{getattr(u_obj, 'first_name', '') or ''} {getattr(u_obj, 'last_name', '') or ''}".strip()
        return {
            "bio": live_bio,
            "scam": live_scam,
            "fake": live_fake,
            "username": live_uname,
            "name": live_name,
        }
    except Exception:
        return None


def build_bio_tag_alert_text(row: Dict[str, Any], live: Dict[str, Any]) -> str:
    """Format clear alert when processed account's bio changes or Scam/Fake tag updates."""
    bio_changed = live["bio"] != (row.get("last_bio") or "")
    new_scam = live["scam"] and not bool(row.get("last_scam"))
    new_fake = live["fake"] and not bool(row.get("last_fake"))

    tag_badges = []
    if live["scam"]:
        tag_badges.append("🚨 SCAM TAG")
    if live["fake"]:
        tag_badges.append("🚨 FAKE TAG")
    tag_line = ", ".join(tag_badges) if tag_badges else "No Scam/Fake Flag"

    reasons = []
    if bio_changed:
        reasons.append("Bio Updated")
    if new_scam:
        reasons.append("Scam Tag Applied")
    if new_fake:
        reasons.append("Fake Tag Applied")
    reason_title = " + ".join(reasons) or "Account Status Changed"

    orig_u = _html.escape(str(row.get("tg_username") or "None"))
    live_u = _html.escape(str(live.get("username") or "Removed / None"))
    cust_uname = _html.escape(str(row.get("bot_username") or "N/A"))
    method_nm = _html.escape(str(row.get("method_name") or "Execute Method"))
    old_bio = _html.escape((row.get("last_bio") or "").strip() or "(empty)")
    cur_bio = _html.escape((live.get("bio") or "").strip() or "(empty)")

    return (
        f"🔔 <b>Tag &amp; Bio Monitor Alert — {reason_title}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🆔 <b>Processed Account ID:</b> <code>{row['tg_user_id']}</code>\n"
        f"👤 <b>Original Handle:</b> <code>{orig_u}</code>\n"
        f"🔄 <b>Current Handle:</b> <code>{live_u}</code>\n"
        f"🏷️ <b>Live Flag:</b> <b>{tag_line}</b>\n"
        f"⚙️ <b>Method:</b> <code>{method_nm}</code>\n"
        f"👨‍💻 <b>Submitted By:</b> {cust_uname} (<code>{row['bot_user_id']}</code>)\n\n"
        f"📝 <b>Previous Bio:</b>\n<blockquote>{old_bio[:300]}</blockquote>\n"
        f"🆕 <b>Updated Bio:</b>\n<blockquote>{cur_bio[:300]}</blockquote>"
    )


async def run_tag_watch_check_cycle(
    db_path: str,
    bot: Any,
    admin_ids: set,
    make_client_fn: Callable[[Any, Any], TelegramClient],
    get_proxy_fn: Callable[[], Any],
    force_all: bool = False,
) -> Dict[str, int]:
    """
    Check processed accounts every 12h (or all active rows when force_all=True) using
    bot operator/manager sessions, updating last_bio/tags and alerting admins + submitter.
    """
    now_ts = time.time()
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        if force_all:
            cur = await db.execute("SELECT * FROM tag_watch_accounts ORDER BY id DESC LIMIT 300")
        else:
            cutoff = now_ts - CHECK_INTERVAL_SECONDS
            cur = await db.execute(
                "SELECT * FROM tag_watch_accounts WHERE last_checked_at <= ? ORDER BY last_checked_at ASC LIMIT 200",
                (cutoff,),
            )
        rows = [dict(r) for r in await cur.fetchall()]

    if not rows:
        return {"checked": 0, "changed": 0, "operators": 0}

    operators = await get_operator_sessions(db_path)
    if not operators:
        return {"checked": 0, "changed": 0, "operators": 0}

    proxy = await get_proxy_fn()
    rows_by_id = {int(r["id"]): r for r in rows}
    unchecked_ids = set(rows_by_id.keys())
    checked_count = 0
    changed_count = 0
    ops_used = 0

    for op in operators:
        if not unchecked_ids:
            break
        client = None
        try:
            client = make_client_fn(StringSession(op["session_string"]), proxy)
            await asyncio.wait_for(client.connect(), timeout=15)
            if not await client.is_user_authorized():
                continue
            ops_used += 1
            dialog_entities: Dict[int, Any] = {}
            try:
                async for dlg in client.iter_dialogs(limit=400):
                    ent = getattr(dlg, "entity", None)
                    if ent is not None and getattr(ent, "id", None) is not None:
                        dialog_entities[int(ent.id)] = ent
            except Exception as de:
                logger.debug(f"Operator iter_dialogs warning: {de}")

            for rid in list(unchecked_ids):
                row = rows_by_id[rid]
                live = await inspect_user_from_operator_client(client, dialog_entities, row)
                if live is None:
                    continue
                unchecked_ids.discard(rid)
                checked_count += 1

                bio_changed = live["bio"] != (row.get("last_bio") or "")
                scam_changed = int(live["scam"]) != int(row.get("last_scam") or 0)
                fake_changed = int(live["fake"]) != int(row.get("last_fake") or 0)

                new_status = row.get("status") or "Monitoring"
                if live["scam"] or live["fake"]:
                    new_status = "BioChanged+Tagged" if bio_changed else "Tagged"
                elif bio_changed:
                    new_status = "BioChanged"

                async with aiosqlite.connect(db_path) as db:
                    await db.execute(
                        """
                        UPDATE tag_watch_accounts
                        SET last_bio = ?, last_scam = ?, last_fake = ?,
                            tg_name = CASE WHEN ? != '' THEN ? ELSE tg_name END,
                            status = ?, last_checked_at = ?
                        WHERE id = ?
                        """,
                        (
                            live["bio"],
                            int(live["scam"]),
                            int(live["fake"]),
                            live["name"],
                            live["name"],
                            new_status,
                            time.time(),
                            rid,
                        ),
                    )
                    await db.commit()

                if bio_changed or (live["scam"] and scam_changed) or (live["fake"] and fake_changed):
                    changed_count += 1
                    alert_text = build_bio_tag_alert_text(row, live)
                    recipients = set(admin_ids or set())
                    recipients.add(int(row["bot_user_id"]))
                    for rcpt in recipients:
                        try:
                            await bot.send_message(rcpt, alert_text)
                        except Exception:
                            pass

                await asyncio.sleep(0.35)
        except Exception as e:
            logger.warning(f"Operator check failed ({op.get('label')}): {e}")
        finally:
            if client is not None:
                try:
                    await client.disconnect()
                except Exception:
                    pass

    return {"checked": checked_count, "changed": changed_count, "operators": ops_used}
