"""Server 1 S/F Account Store & Mass Intake Pipeline (ported from tgbitz-ok).

Implements:
1. Multi-format mass account intake (.zip, .session, Telethon/Pyrogram strings, hex auth keys, phone OTP).
2. Live Telethon inspection: phone -> Country, @Tgdnabot -> Scam/Fake & Creation Year,
   @Spambot -> Spam Free vs Spam Account, GetPasswordRequest -> 2FA status.
3. Interactive Admin 2FA verification & update (current 2FA if enabled -> new 2FA to set/remove/skip).
4. 4-Category Catalog UI:
   - Scam Tag • Spam Free
   - Scam Tag • Spam Account
   - Fake Tag • Spam Free
   - Fake Tag • Spam Account
   Grouped by (Country, Price, Creation Year, Stock) -> Server 1 Account Specs ->
   Terms & Confirmation -> Live Health Check + Delivery (.session + string + 2FA + OTP/Devices).
"""

import asyncio
import base64
import html as _html
import logging
import os
import re
import shutil
import sqlite3
import struct
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

import aiosqlite
from telethon import TelegramClient
from telethon.errors import FloodWaitError, PasswordHashInvalidError
from telethon.sessions import StringSession
from telethon.tl.functions.account import GetAuthorizationsRequest, GetPasswordRequest, ResetAuthorizationRequest

logger = logging.getLogger("hitside.s1_store")

SUBCAT_LABELS: Dict[str, str] = {
    "scam_clean": "🛡️ Scam Tag • Spam Free",
    "scam_spam": "⚠️ Scam Tag • Spam Account",
    "fake_clean": "🛡️ Fake Tag • Spam Free",
    "fake_spam": "⚠️ Fake Tag • Spam Account",
}

COUNTRY_FLAGS: Dict[str, str] = {
    "Russia": "🇷🇺",
    "Kazakhstan": "🇰🇿",
    "USA / Canada": "🇺🇸",
    "USA": "🇺🇸",
    "Canada": "🇨🇦",
    "United Kingdom": "🇬🇧",
    "India": "🇮🇳",
    "Indonesia": "🇮🇩",
    "Philippines": "🇵🇭",
    "Pakistan": "🇵🇰",
    "Bangladesh": "🇧🇩",
    "Vietnam": "🇻🇳",
    "Thailand": "🇹🇭",
    "Malaysia": "🇲🇾",
    "Myanmar": "🇲🇲",
    "Cambodia": "🇰🇭",
    "Nigeria": "🇳🇬",
    "Kenya": "🇰🇪",
    "South Africa": "🇿🇦",
    "Egypt": "🇪🇬",
    "Morocco": "🇲🇦",
    "Algeria": "🇩🇿",
    "Tunisia": "🇹🇳",
    "Libya": "🇱🇾",
    "Ethiopia": "🇪🇹",
    "Ghana": "🇬🇭",
    "Brazil": "🇧🇷",
    "Mexico": "🇲🇽",
    "Colombia": "🇨🇴",
    "Argentina": "🇦🇷",
    "Peru": "🇵🇪",
    "Chile": "🇨🇱",
    "Venezuela": "🇻🇪",
    "Turkey": "🇹🇷",
    "Iran": "🇮🇷",
    "Iraq": "🇮🇶",
    "Saudi Arabia": "🇸🇦",
    "United Arab Emirates": "🇦🇪",
    "UAE": "🇦🇪",
    "Israel": "🇮🇱",
    "Jordan": "🇯🇴",
    "Lebanon": "🇱🇧",
    "Kuwait": "🇰🇼",
    "Qatar": "🇶🇦",
    "Oman": "🇴🇲",
    "Bahrain": "🇧🇭",
    "Yemen": "🇾🇪",
    "Palestine": "🇵🇸",
    "Syria": "🇸🇾",
    "Germany": "🇩🇪",
    "France": "🇫🇷",
    "Italy": "🇮🇹",
    "Spain": "🇪🇸",
    "Portugal": "🇵🇹",
    "Netherlands": "🇳🇱",
    "Poland": "🇵🇱",
    "Ukraine": "🇺🇦",
    "Belarus": "🇧🇾",
    "Romania": "🇷🇴",
    "Belgium": "🇧🇪",
    "Switzerland": "🇨🇭",
    "Austria": "🇦🇹",
    "Sweden": "🇸🇪",
    "Norway": "🇳🇴",
    "Denmark": "🇩🇰",
    "Finland": "🇫🇮",
    "Greece": "🇬🇷",
    "Czech Republic": "🇨🇿",
    "Hungary": "🇭🇺",
    "Ireland": "🇮🇪",
    "China": "🇨🇳",
    "Japan": "🇯🇵",
    "South Korea": "🇰🇷",
    "Taiwan": "🇹🇼",
    "Hong Kong": "🇭🇰",
    "Singapore": "🇸🇬",
    "Australia": "🇦🇺",
    "New Zealand": "🇳🇿",
    "Sri Lanka": "🇱🇰",
    "Nepal": "🇳🇵",
    "Afghanistan": "🇦🇫",
    "Uzbekistan": "🇺🇿",
    "Tajikistan": "🇹🇯",
    "Turkmenistan": "🇹🇲",
    "Kyrgyzstan": "🇰🇬",
    "Azerbaijan": "🇦🇿",
    "Georgia": "🇬🇪",
    "Armenia": "🇦🇲",
    "Moldova": "🇲🇩",
    "Estonia": "🇪🇪",
    "Latvia": "🇱🇻",
    "Lithuania": "🇱🇹",
    "Serbia": "🇷🇸",
}


def get_country_flag(country: str) -> str:
    return COUNTRY_FLAGS.get((country or "").strip(), "🌍")


def is_spam_free_status(spam_status: str) -> bool:
    return (spam_status or "").strip().lower() in ("clean", "spam free", "healthy", "free", "good")


def classify_sub_category(category: str, spam_status: str) -> str:
    cat_low = (category or "").strip().lower()
    prefix = "fake" if "fake" in cat_low else "scam"
    suffix = "clean" if is_spam_free_status(spam_status) else "spam"
    return f"{prefix}_{suffix}"


def _decode_pyrogram_string(token: str) -> Optional[Tuple[int, bytes]]:
    """Decode Pyrogram/Kurigram session string into (dc_id, 256-byte auth_key)."""
    s = (token or "").strip()
    if len(s) < 200 or s.startswith("1"):
        return None
    pad = s + ("=" * ((4 - len(s) % 4) % 4))
    for decoder in (base64.urlsafe_b64decode, base64.b64decode):
        try:
            raw = decoder(pad)
            if len(raw) == 271:
                dc_id, _api_id, _test_mode, auth_key, _uid, _is_bot = struct.unpack(">BI?256sQ?", raw)
                if 1 <= dc_id <= 5 and len(auth_key) == 256:
                    return int(dc_id), bytes(auth_key)
            if len(raw) == 267:
                dc_id, _test_mode, auth_key, _uid, _is_bot = struct.unpack(">B?256sI?", raw)
                if 1 <= dc_id <= 5 and len(auth_key) == 256:
                    return int(dc_id), bytes(auth_key)
            if len(raw) == 262:
                dc_id, _test_mode, auth_key = struct.unpack(">B?256s", raw[:258])
                if 1 <= dc_id <= 5 and len(auth_key) == 256:
                    return int(dc_id), bytes(auth_key)
        except Exception:
            continue
    return None


def parse_s1_credential_inputs(
    text: str, auth_key_to_tele_fn: Callable[[int, bytes], str]
) -> List[Tuple[str, bytes, str, bool]]:
    """
    Extract Telethon strings, Pyrogram strings, or hex auth keys (`dc:hex` / 512 hex) from text.
    Returns list of (telethon_string, auth_key_bytes, source_kind, dc_is_known).
    """
    raw = (text or "").strip()
    if not raw:
        return []

    found: List[Tuple[str, bytes, str, bool]] = []
    seen_keys = set()

    # 1) Explicit dc_id:hex_key (e.g. 2:<512 hex>)
    for m in re.finditer(r"(?<![0-9a-fA-F])([1-5])\s*[:|]\s*([0-9a-fA-F]{512})(?![0-9a-fA-F])", raw):
        dc_id = int(m.group(1))
        ak = bytes.fromhex(m.group(2))
        if ak not in seen_keys:
            seen_keys.add(ak)
            found.append((auth_key_to_tele_fn(dc_id, ak), ak, "hex", True))

    # 2) Bare 512-char hex auth keys
    for m in re.finditer(r"(?<![0-9a-fA-F])([0-9a-fA-F]{512})(?![0-9a-fA-F])", raw):
        ak = bytes.fromhex(m.group(1))
        if ak not in seen_keys:
            seen_keys.add(ak)
            found.append((auth_key_to_tele_fn(2, ak), ak, "hex_unknown_dc", False))

    # 3) Tokenized Telethon / Pyrogram StringSessions
    for tok in re.split(r"[\s,;\"'\[\]]+", raw):
        tok = tok.strip()
        if len(tok) < 80:
            continue
        if re.fullmatch(r"[0-9a-fA-F]{512}", tok):
            continue
        # Telethon StringSession
        if tok.startswith("1"):
            try:
                ss = StringSession(tok)
                if ss.auth_key and len(ss.auth_key.key) == 256:
                    ak = bytes(ss.auth_key.key)
                    if ak not in seen_keys:
                        seen_keys.add(ak)
                        found.append((tok, ak, "telethon_string", True))
                        continue
            except Exception:
                pass
        # Pyrogram StringSession
        pyro = _decode_pyrogram_string(tok)
        if pyro:
            dc_id, ak = pyro
            if ak not in seen_keys:
                seen_keys.add(ak)
                found.append((auth_key_to_tele_fn(dc_id, ak), ak, "pyrogram_string", True))

    return found


async def init_s1_store_tables(db: aiosqlite.Connection, detect_country_fn: Callable[[str], str]) -> None:
    """Safely migrate sf_accounts schema for Server 1 catalog, 2FA password, and country."""
    cur = await db.execute("PRAGMA table_info(sf_accounts)")
    cols = {r[1] for r in await cur.fetchall()}

    alter_cols = [
        ("country", "TEXT DEFAULT 'Unknown'"),
        ("sub_category", "TEXT DEFAULT ''"),
        ("twofa_password", "TEXT DEFAULT ''"),
        ("dc_id", "INTEGER DEFAULT 4"),
        ("is_premium", "INTEGER DEFAULT 0"),
        ("tg_username", "TEXT DEFAULT ''"),
        ("tg_name", "TEXT DEFAULT ''"),
        ("description", "TEXT DEFAULT ''"),
        ("status", "TEXT DEFAULT 'active'"),
    ]
    for col_name, col_def in alter_cols:
        if col_name not in cols:
            await db.execute(f"ALTER TABLE sf_accounts ADD COLUMN {col_name} {col_def}")

    db.row_factory = aiosqlite.Row
    cur_rows = await db.execute("SELECT id, category, phone, spam_status, country, sub_category FROM sf_accounts")
    for r in await cur_rows.fetchall():
        updates = {}
        if not (r["country"] or "").strip() or r["country"] == "Unknown":
            det_c = detect_country_fn(r["phone"] or "")
            if det_c and det_c != "Unknown":
                updates["country"] = det_c
        if not (r["sub_category"] or "").strip():
            updates["sub_category"] = classify_sub_category(r["category"], r["spam_status"])
        if updates:
            set_sql = ", ".join(f"{k} = ?" for k in updates)
            await db.execute(
                f"UPDATE sf_accounts SET {set_sql} WHERE id = ?",
                (*updates.values(), r["id"]),
            )
    await db.commit()


async def connect_candidate_live(
    ss: str,
    ak: Optional[bytes],
    dc_known: bool,
    proxy: Any,
    make_client_fn: Callable[[Any, Any], TelegramClient],
    auth_key_to_tele_fn: Callable[[int, bytes], str],
) -> Optional[Tuple[TelegramClient, str]]:
    """Connect and authorize a candidate session string or unknown-DC raw hex key."""
    dcs = [None] if (dc_known or not ak) else [1, 2, 4, 5, 3]
    for dc in dcs:
        use_ss = ss if dc is None else auth_key_to_tele_fn(dc, ak)
        client = make_client_fn(StringSession(use_ss), proxy)
        try:
            await asyncio.wait_for(client.connect(), timeout=15)
            if await client.is_user_authorized():
                return client, StringSession.save(client.session) or use_ss
        except Exception:
            pass
        try:
            await client.disconnect()
        except Exception:
            pass
    return None


def write_telethon_session_file(dest_path: str, sess_str: str) -> str:
    """Persist a clean Telethon SQLite .session file from a StringSession string."""
    ss = StringSession(sess_str)
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    conn = sqlite3.connect(dest_path)
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS version (version INTEGER PRIMARY KEY)")
        conn.execute("DELETE FROM version")
        conn.execute("INSERT INTO version VALUES (7)")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS sessions (dc_id INTEGER PRIMARY KEY, server_address TEXT, port INTEGER, auth_key BLOB, takeout_id INTEGER)"
        )
        conn.execute("DELETE FROM sessions")
        conn.execute(
            "INSERT INTO sessions VALUES (?, ?, ?, ?, 0)",
            (int(ss.dc_id), str(ss.server_address), int(ss.port), bytes(ss.auth_key.key)),
        )
        conn.commit()
    finally:
        conn.close()
    return dest_path


async def analyze_candidates_batch(
    candidates: List[Tuple[str, Optional[bytes], str, bool]],
    db_path: str,
    proxy: Any,
    make_client_fn: Callable[[Any, Any], TelegramClient],
    auth_key_to_tele_fn: Callable[[int, bytes], str],
    inspect_fn: Callable[[TelegramClient], Any],
    detect_country_fn: Callable[[str], str],
) -> Dict[str, Any]:
    """Connect, deduplicate, detect country + Tag/Spam + 2FA + Year across all active accounts."""
    analyzed: List[Dict[str, Any]] = []
    seen_tg_ids = set()
    duplicates = 0
    invalid = 0

    existing_phones = set()
    existing_ids = set()
    async with aiosqlite.connect(db_path) as db:
        cur = await db.execute("SELECT account_id, phone FROM sf_accounts WHERE is_sold = 0")
        for aid, ph in await cur.fetchall():
            if aid:
                existing_ids.add(str(aid))
            if ph:
                existing_phones.add(re.sub(r"\D", "", str(ph)))

    for cand_ss, cand_ak, cand_kind, dc_known in candidates:
        res = await connect_candidate_live(cand_ss, cand_ak, dc_known, proxy, make_client_fn, auth_key_to_tele_fn)
        if not res:
            invalid += 1
            continue
        client, live_ss = res
        try:
            me = await asyncio.wait_for(client.get_me(), timeout=12)
            if not me or getattr(me, "bot", False):
                invalid += 1
                continue
            tg_uid = int(me.id)
            clean_digits = re.sub(r"\D", "", str(getattr(me, "phone", "") or ""))
            if tg_uid in seen_tg_ids or str(tg_uid) in existing_ids or (clean_digits and clean_digits in existing_phones):
                duplicates += 1
                continue
            seen_tg_ids.add(tg_uid)

            info = await inspect_fn(client)
            phone = info.get("phone") or (f"+{clean_digits}" if clean_digits else "Unknown")
            country = detect_country_fn(phone)
            dc_id = int(getattr(client.session, "dc_id", 4) or 4)
            tg_name = f"{getattr(me, 'first_name', '') or ''} {getattr(me, 'last_name', '') or ''}".strip() or "Telegram User"
            tg_uname = f"@{me.username}" if getattr(me, "username", None) else ""
            is_prem = 1 if getattr(me, "premium", False) else 0
            has_2fa_bool = (info.get("has_2fa") == "Enabled")

            analyzed.append({
                "account_id": str(tg_uid),
                "phone": phone,
                "country": country,
                "creation_year": info.get("creation_year") or "Unknown",
                "category": info.get("category") or "Normal",
                "spam_status": info.get("spam_status") or "Clean",
                "sub_category": classify_sub_category(info.get("category") or "Scam", info.get("spam_status") or "Clean"),
                "spambot_text": info.get("spambot_text") or "",
                "has_2fa": "Enabled" if has_2fa_bool else "Disabled",
                "has_2fa_bool": has_2fa_bool,
                "twofa_password": "",
                "dc_id": dc_id,
                "is_premium": is_prem,
                "tg_username": tg_uname,
                "tg_name": tg_name,
                "session_string": live_ss,
                "source_kind": cand_kind,
            })
        except Exception as e:
            logger.debug(f"Candidate inspect error: {e}")
            invalid += 1
        finally:
            try:
                await client.disconnect()
            except Exception:
                pass

    return {
        "total": len(candidates),
        "analyzed": analyzed,
        "duplicates": duplicates,
        "invalid": invalid,
    }


async def apply_2fa_on_analyzed_batch(
    accounts: List[Dict[str, Any]],
    current_2fa: Optional[str],
    new_2fa: Optional[str],
    action_mode: str,  # "set_new" | "disable" | "keep"
    proxy: Any,
    make_client_fn: Callable[[Any, Any], TelegramClient],
) -> Tuple[int, int]:
    """Apply current -> new 2FA (or disable 2FA) across analyzed batch before inventory insert."""
    updated = 0
    failed = 0
    for acc in accounts:
        if action_mode == "keep":
            if acc.get("has_2fa_bool") and current_2fa:
                acc["twofa_password"] = current_2fa
            continue

        client = make_client_fn(StringSession(acc["session_string"]), proxy)
        try:
            await asyncio.wait_for(client.connect(), timeout=15)
            if not await client.is_user_authorized():
                failed += 1
                continue
            had_2fa = bool(acc.get("has_2fa_bool"))
            cur_arg = current_2fa if (had_2fa and current_2fa) else None
            if action_mode == "disable":
                if had_2fa:
                    if not cur_arg:
                        failed += 1
                        continue
                    await client.edit_2fa(current_password=cur_arg, new_password=None)
                acc["has_2fa"] = "Disabled"
                acc["has_2fa_bool"] = False
                acc["twofa_password"] = ""
                updated += 1
            elif action_mode == "set_new" and new_2fa:
                if had_2fa:
                    await client.edit_2fa(current_password=cur_arg, new_password=new_2fa)
                else:
                    await client.edit_2fa(new_password=new_2fa)
                acc["has_2fa"] = "Enabled"
                acc["has_2fa_bool"] = True
                acc["twofa_password"] = new_2fa
                updated += 1
        except Exception as e:
            logger.warning(f"Batch 2FA update failed for {acc.get('account_id')}: {e}")
            if acc.get("has_2fa_bool") and current_2fa and not acc.get("twofa_password"):
                acc["twofa_password"] = current_2fa
            failed += 1
        finally:
            try:
                await client.disconnect()
            except Exception:
                pass
    return updated, failed


async def commit_sf_batch_to_db(
    accounts: List[Dict[str, Any]],
    price: float,
    db_path: str,
    sessions_dir: str,
    force_category: Optional[str] = None,
) -> int:
    """Save verified accounts & physical Telethon .session files into sf_accounts."""
    sf_dir = os.path.join(sessions_dir, "sf_accounts")
    os.makedirs(sf_dir, exist_ok=True)
    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    inserted = 0

    async with aiosqlite.connect(db_path) as db:
        for acc in accounts:
            cat = force_category if force_category in ("Scam", "Fake") else acc.get("category")
            if cat not in ("Scam", "Fake"):
                continue
            sub_cat = classify_sub_category(cat, acc.get("spam_status") or "Clean")
            sess_file = os.path.join(sf_dir, f"sf_{acc['account_id']}_{int(time.time())}.session")
            try:
                write_telethon_session_file(sess_file, acc["session_string"])
            except Exception:
                sess_file = ""

            desc = (
                f"Country: {acc.get('country', 'Unknown')}\n"
                f"Tag: {cat} Tag\n"
                f"Spam: {acc.get('spam_status', 'Clean')}\n"
                f"Year: {acc.get('creation_year', 'Unknown')}\n"
                f"DC: DC {acc.get('dc_id', 4)}\n"
                f"2FA: {acc.get('has_2fa', 'Disabled')}"
            )
            await db.execute(
                """
                INSERT INTO sf_accounts
                (category, account_id, creation_year, phone, spam_status, spambot_text, has_2fa, price,
                 session_string, session_file, is_sold, buyer_id, created_at,
                 country, sub_category, twofa_password, dc_id, is_premium, tg_username, tg_name, description, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active')
                """,
                (
                    cat,
                    acc["account_id"],
                    acc.get("creation_year") or "Unknown",
                    acc.get("phone") or "Unknown",
                    acc.get("spam_status") or "Clean",
                    acc.get("spambot_text") or "",
                    acc.get("has_2fa") or "Disabled",
                    float(price),
                    acc["session_string"],
                    sess_file,
                    now_str,
                    acc.get("country") or "Unknown",
                    sub_cat,
                    acc.get("twofa_password") or "",
                    int(acc.get("dc_id") or 4),
                    int(acc.get("is_premium") or 0),
                    acc.get("tg_username") or "",
                    acc.get("tg_name") or "",
                    desc,
                ),
            )
            inserted += 1
        await db.commit()
    return inserted


async def fetch_subcat_counts(db_path: str) -> Dict[str, int]:
    counts = {k: 0 for k in SUBCAT_LABELS}
    async with aiosqlite.connect(db_path) as db:
        cur = await db.execute(
            "SELECT sub_category, COUNT(*) FROM sf_accounts "
            "WHERE is_sold = 0 AND COALESCE(status, 'active') = 'active' GROUP BY sub_category"
        )
        for sub_cat, cnt in await cur.fetchall():
            if sub_cat in counts:
                counts[sub_cat] = int(cnt or 0)
    return counts


async def fetch_subcat_catalog(db_path: str, sub_category: str, sort_mode: str = "country") -> List[Dict[str, Any]]:
    """Group unsold accounts by (country, price, creation_year) with live stock count."""
    order_sql = "price ASC, country ASC" if sort_mode == "price" else "country ASC, price ASC, creation_year ASC"
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            f"""
            SELECT MIN(id) AS sample_id,
                   COALESCE(NULLIF(country, ''), 'Unknown') AS country,
                   price,
                   COALESCE(NULLIF(creation_year, ''), 'Unknown') AS creation_year,
                   COUNT(*) AS stock
            FROM sf_accounts
            WHERE sub_category = ? AND is_sold = 0 AND COALESCE(status, 'active') = 'active'
            GROUP BY COALESCE(NULLIF(country, ''), 'Unknown'), price, COALESCE(NULLIF(creation_year, ''), 'Unknown')
            ORDER BY {order_sql}
            """,
            (sub_category,),
        )
        return [dict(r) for r in await cur.fetchall()]


async def fetch_slot_sample_account(
    db_path: str, sub_category: str, country: str, price: float, creation_year: str
) -> Tuple[Optional[Dict[str, Any]], int]:
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            SELECT * FROM sf_accounts
            WHERE sub_category = ?
              AND COALESCE(NULLIF(country, ''), 'Unknown') = ?
              AND ABS(price - ?) < 0.0001
              AND COALESCE(NULLIF(creation_year, ''), 'Unknown') = ?
              AND is_sold = 0 AND COALESCE(status, 'active') = 'active'
            ORDER BY id ASC
            """,
            (sub_category, country, float(price), creation_year),
        )
        rows = [dict(r) for r in await cur.fetchall()]
    return (rows[0] if rows else None), len(rows)


def render_s1_specs_card(acc: Dict[str, Any], stock_val: int) -> str:
    """Server 1 style Specs Card matching tgbitz-ok/Bot/bot.py."""
    country = acc.get("country") or "Unknown"
    flag = get_country_flag(country)
    sub_cat = acc.get("sub_category") or classify_sub_category(acc.get("category", "Scam"), acc.get("spam_status", "Clean"))
    tag_label = "Fake Tag (F-Tag)" if sub_cat.startswith("fake") else "Scam Tag (S-Tag)"
    spam_free = sub_cat.endswith("clean")
    spam_badge = "🟢 Spam Free" if spam_free else f"⚠️ {_html.escape(str(acc.get('spam_status') or 'Spam Account'))}"
    year = _html.escape(str(acc.get("creation_year") or "Unknown"))
    dc_id = int(acc.get("dc_id") or 4)
    is_prem = bool(acc.get("is_premium"))
    prem_str = "⭐ Yes (Premium)" if is_prem else "No (Standard)"
    has_2fa = (acc.get("has_2fa") == "Enabled") or bool(acc.get("twofa_password"))
    twofa_str = "🔐 Configured (Provided upon delivery)" if has_2fa else "🔓 None / Direct OTP"
    sb_raw = _html.escape(str(acc.get("spambot_text") or "Verified via @Spambot").replace("\n", " ")[:90])
    price_val = float(acc.get("price") or 0.0)

    return (
        f"<b>📱 Account Specs (Server 1 • S/F Store)</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"<blockquote>"
        f"🌍 <b>Country:</b> {flag} {_html.escape(country)}\n"
        f"🏷️ <b>Tag Type:</b> {tag_label}\n"
        f"🛡️ <b>Spam Status:</b> {spam_badge}\n"
        f"💵 <b>Price:</b> <b>${price_val:.2f}</b>\n"
        f"📦 <b>Available Stock:</b> <b>{stock_val}</b>\n"
        f"📅 <b>Registration Year:</b> {year}\n"
        f"🌐 <b>Data Center:</b> DC {dc_id}\n"
        f"⭐ <b>Premium:</b> {prem_str}\n"
        f"🔐 <b>2FA Security:</b> {twofa_str}\n"
        f"💬 <b>SpamBot Audit:</b> <i>{sb_raw}</i>\n"
        f"</blockquote>\n"
        f"💡 <i>Tap <b>Buy Now</b> below to review terms and get instant .session + credentials delivery.</i>"
    )


def render_s1_terms_card(acc: Dict[str, Any]) -> str:
    country = acc.get("country") or "Unknown"
    flag = get_country_flag(country)
    sub_cat = acc.get("sub_category") or classify_sub_category(acc.get("category", "Scam"), acc.get("spam_status", "Clean"))
    tag_label = "Fake Tag" if sub_cat.startswith("fake") else "Scam Tag"
    spam_badge = "🟢 Spam Free" if sub_cat.endswith("clean") else f"⚠️ {_html.escape(str(acc.get('spam_status') or 'Spam Account'))}"
    year = _html.escape(str(acc.get("creation_year") or "Unknown"))
    dc_id = int(acc.get("dc_id") or 4)
    has_2fa = (acc.get("has_2fa") == "Enabled") or bool(acc.get("twofa_password"))
    twofa_str = "🔐 Configured (Provided upon delivery)" if has_2fa else "🔓 None / Direct Login"
    price_val = float(acc.get("price") or 0.0)

    return (
        f"<b>📝 Terms &amp; Purchase Confirmation (Server 1)</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"<blockquote>"
        f"🌍 <b>Country:</b> {flag} {_html.escape(country)}\n"
        f"🏷️ <b>Tag &amp; Spam:</b> {tag_label} | {spam_badge}\n"
        f"💵 <b>Price:</b> <b>${price_val:.2f}</b>\n"
        f"📅 <b>Creation Year:</b> {year}\n"
        f"🌐 <b>Data Center:</b> DC {dc_id}\n"
        f"🔐 <b>2FA Protection:</b> {twofa_str}\n"
        f"📦 <b>Delivery:</b> Instant .session file + StringSession + 2FA\n"
        f"</blockquote>\n"
        f"<blockquote>By proceeding with this purchase, live session health is checked before wallet deduction. "
        f"Only use official Telegram / Telegraph / Nicegram clients.</blockquote>"
    )


async def pick_live_candidate_and_purge_dead(
    db_path: str,
    sub_category: str,
    country: str,
    price: float,
    creation_year: str,
    proxy: Any,
    make_client_fn: Callable[[Any, Any], TelegramClient],
) -> Optional[Dict[str, Any]]:
    """Verify live session health before billing; purge dead entries cleanly."""
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            SELECT * FROM sf_accounts
            WHERE sub_category = ?
              AND COALESCE(NULLIF(country, ''), 'Unknown') = ?
              AND ABS(price - ?) < 0.0001
              AND COALESCE(NULLIF(creation_year, ''), 'Unknown') = ?
              AND is_sold = 0 AND COALESCE(status, 'active') = 'active'
            ORDER BY id ASC LIMIT 5
            """,
            (sub_category, country, float(price), creation_year),
        )
        candidates = [dict(r) for r in await cur.fetchall()]

    for cand in candidates:
        ss = (cand.get("session_string") or "").strip()
        if not ss:
            async with aiosqlite.connect(db_path) as db:
                await db.execute("UPDATE sf_accounts SET status = 'dead', is_sold = -1 WHERE id = ?", (cand["id"],))
                await db.commit()
            continue

        client = make_client_fn(StringSession(ss), proxy)
        alive = False
        try:
            await asyncio.wait_for(client.connect(), timeout=15)
            if await client.is_user_authorized():
                me = await asyncio.wait_for(client.get_me(), timeout=12)
                if me:
                    alive = True
                    cand["tg_name"] = f"{getattr(me, 'first_name', '') or ''} {getattr(me, 'last_name', '') or ''}".strip() or cand.get("tg_name") or "Telegram User"
                    cand["tg_username"] = f"@{me.username}" if getattr(me, "username", None) else (cand.get("tg_username") or "")
        except Exception:
            alive = False
        finally:
            try:
                await client.disconnect()
            except Exception:
                pass

        if alive:
            return cand

        async with aiosqlite.connect(db_path) as db:
            await db.execute("UPDATE sf_accounts SET status = 'dead', is_sold = -1 WHERE id = ?", (cand["id"],))
            await db.commit()
    return None
