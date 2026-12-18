"""Tests for hitside updates:
1. 12h Scam/Fake Tag & Bio monitor + operator DM ping persistence.
2. Server 1 mass intake parser (Telethon/Pyrogram strings + hex keys), 2FA update logic,
   4-category S/F Storefront -> Country/Price/Year/Stock catalog -> Specs/Terms cards.
"""

import asyncio
import os
import sqlite3
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import aiosqlite

import tag_checker
import s1_store
import main as hitside_main


class HitsideUpdatesTests(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="test_hitside_")
        self.db_path = os.path.join(self.tmp_dir, "test_service.db")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_hex_and_string_credential_parser(self):
        ak = b"\xab" * 256
        dc_hex = f"4:{ak.hex()}"
        bare_hex = (b"\xcd" * 256).hex()
        t_str = hitside_main._auth_key_to_telethon_string(2, b"\xef" * 256)

        parsed = s1_store.parse_s1_credential_inputs(
            f"{dc_hex}\n{bare_hex}\n{t_str}",
            hitside_main._auth_key_to_telethon_string,
        )
        self.assertEqual(len(parsed), 3)
        kinds = {p[2]: p[3] for p in parsed}
        self.assertTrue(kinds["hex"])
        self.assertFalse(kinds["hex_unknown_dc"])
        self.assertTrue(kinds["telethon_string"])

    def test_sf_4_category_catalog_grouping_and_specs(self):
        async def _run():
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    """
                    CREATE TABLE sf_accounts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        category TEXT NOT NULL,
                        account_id TEXT NOT NULL,
                        creation_year TEXT DEFAULT 'Unknown',
                        phone TEXT NOT NULL,
                        spam_status TEXT DEFAULT 'Clean',
                        spambot_text TEXT DEFAULT '',
                        has_2fa TEXT DEFAULT 'Disabled',
                        price REAL NOT NULL,
                        session_string TEXT NOT NULL,
                        session_file TEXT DEFAULT '',
                        is_sold INTEGER DEFAULT 0,
                        buyer_id INTEGER DEFAULT 0,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                await s1_store.init_s1_store_tables(db, hitside_main.detect_country_from_phone)

            accounts = [
                {
                    "account_id": "1001", "phone": "+14155550101", "country": "USA / Canada",
                    "creation_year": "2020", "category": "Scam", "spam_status": "Clean",
                    "spambot_text": "Good news, no limits!", "has_2fa": "Enabled",
                    "twofa_password": "pw1", "dc_id": 1, "is_premium": 1,
                    "tg_username": "", "tg_name": "Acc1", "session_string": "1AAA",
                },
                {
                    "account_id": "1002", "phone": "+14155550102", "country": "USA / Canada",
                    "creation_year": "2020", "category": "Scam", "spam_status": "Clean",
                    "spambot_text": "Good news, no limits!", "has_2fa": "Enabled",
                    "twofa_password": "pw1", "dc_id": 1, "is_premium": 0,
                    "tg_username": "", "tg_name": "Acc2", "session_string": "1BBB",
                },
                {
                    "account_id": "1003", "phone": "+919876543210", "country": "India",
                    "creation_year": "2022", "category": "Scam", "spam_status": "Permanent Limit",
                    "spambot_text": "Very sorry", "has_2fa": "Disabled",
                    "twofa_password": "", "dc_id": 5, "is_premium": 0,
                    "tg_username": "", "tg_name": "Acc3", "session_string": "1CCC",
                },
                {
                    "account_id": "1004", "phone": "+447700900001", "country": "United Kingdom",
                    "creation_year": "2019", "category": "Fake", "spam_status": "Clean",
                    "spambot_text": "Good news", "has_2fa": "Enabled",
                    "twofa_password": "pw2", "dc_id": 2, "is_premium": 0,
                    "tg_username": "", "tg_name": "Acc4", "session_string": "1DDD",
                },
            ]
            await s1_store.commit_sf_batch_to_db(accounts[:2], 15.0, self.db_path, self.tmp_dir)
            await s1_store.commit_sf_batch_to_db(accounts[2:3], 7.0, self.db_path, self.tmp_dir)
            await s1_store.commit_sf_batch_to_db(accounts[3:4], 18.0, self.db_path, self.tmp_dir)

            counts = await s1_store.fetch_subcat_counts(self.db_path)
            self.assertEqual(counts, {"scam_clean": 2, "scam_spam": 1, "fake_clean": 1, "fake_spam": 0})

            slots = await s1_store.fetch_subcat_catalog(self.db_path, "scam_clean")
            self.assertEqual(len(slots), 1)
            self.assertEqual(slots[0]["country"], "USA / Canada")
            self.assertEqual(slots[0]["stock"], 2)
            self.assertEqual(slots[0]["creation_year"], "2020")

            sample, stk = await s1_store.fetch_slot_sample_account(self.db_path, "scam_clean", "USA / Canada", 15.0, "2020")
            self.assertEqual(stk, 2)
            card = s1_store.render_s1_specs_card(sample, stk)
            self.assertIn("USA / Canada", card)
            self.assertIn("Scam Tag", card)
            self.assertIn("Spam Free", card)
            self.assertIn("2020", card)

        asyncio.run(_run())

    def test_tag_watch_detects_bio_change_even_when_username_stripped(self):
        async def _run():
            op_ss = hitside_main._auth_key_to_telethon_string(2, b"\x55" * 256)
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("CREATE TABLE assets (id INTEGER PRIMARY KEY, asset_type TEXT, title TEXT, username TEXT, session_string TEXT, is_scam INTEGER)")
                await db.execute("INSERT INTO assets VALUES (1, 'bot', 'Tagged Bot', '@TagBot', ?, 1)", (op_ss,))
                await tag_checker.init_tag_checker_tables(db)
                await db.execute(
                    """
                    INSERT INTO tag_watch_accounts
                    (bot_user_id, bot_username, method_name, tg_user_id, tg_username, tg_name,
                     initial_bio, last_bio, initial_scam, initial_fake, last_scam, last_fake,
                     operator_tg_id, status, last_checked_at, created_at)
                    VALUES (777, '@submitter', 'Ashraf', 99887766, '@had_username', 'Acc',
                            'Old Bio', 'Old Bio', 0, 0, 0, 0, 555, 'Monitoring', 0, '2026-12-18 00:00:00')
                    """
                )
                await db.commit()

            fake_client = MagicMock()
            fake_client.connect = AsyncMock()
            fake_client.disconnect = AsyncMock()
            fake_client.is_user_authorized = AsyncMock(return_value=True)
            dlg = MagicMock()
            dlg.entity = MagicMock(id=99887766)
            async def _dlg_iter(limit=400):
                yield dlg
            fake_client.iter_dialogs = _dlg_iter

            bot_mock = MagicMock()
            bot_mock.send_message = AsyncMock()

            with patch.object(
                tag_checker,
                "inspect_user_from_operator_client",
                new=AsyncMock(return_value={
                    "bio": "Official Verification Notice",
                    "scam": True,
                    "fake": False,
                    "username": "",  # Username removed after tag!
                    "name": "Acc",
                }),
            ):
                stats = await tag_checker.run_tag_watch_check_cycle(
                    self.db_path, bot_mock, {5258077200}, lambda *a, **k: fake_client, AsyncMock(return_value=None)
                )

            self.assertEqual(stats["checked"], 1)
            self.assertEqual(stats["changed"], 1)
            # Alerted both admin (5258077200) and submitting user (777)
            notified_ids = {c.args[0] for c in bot_mock.send_message.await_args_list}
            self.assertEqual(notified_ids, {5258077200, 777})
            alert_html = bot_mock.send_message.await_args_list[0].args[1]
            self.assertIn("99887766", alert_html)
            self.assertIn("SCAM TAG", alert_html)
            self.assertIn("Official Verification Notice", alert_html)

        asyncio.run(_run())


if __name__ == "__main__":
    unittest.main()
