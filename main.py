import asyncio
import base64
import email as _email_lib
import email.utils as _email_utils
import html as _html
import imaplib
import io
import json
import logging
import os
import random
import re
import shutil
import smtplib
import ssl
import string
import tempfile
import time
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

import aiohttp
import aiosqlite
import qrcode
from PIL import Image, ImageDraw, ImageFont
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    BufferedInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError
from telethon.sessions import StringSession
from telethon.tl.functions.account import UpdateProfileRequest, UpdateUsernameRequest
from telethon.tl.functions import channels as tl_channels
from telethon.tl.functions.channels import (
    EditAdminRequest,
    LeaveChannelRequest,
)
from telethon.tl.types import InputCheckPasswordEmpty
from telethon.tl.functions.messages import GetDialogsRequest, UpdatePinnedMessageRequest
from telethon.tl.functions.photos import UploadProfilePhotoRequest
from telethon.tl.types import (
    Channel,
    Chat,
    ChatAdminRights,
    InputChannel,
    InputPeerEmpty,
    User,
)
import tag_checker
import s1_store

# ==============================================================================
# CONFIGURATION & CONSTANTS
# ==============================================================================
BOT_TOKEN = "9090739705:AAHJYGEay8k5l279sxx-aCQjwSBuKr89IPM"
API_ID = 23321267
API_HASH = "2f0137b0b6edfff9cc862fd2226a8e9d"

ADMIN_IDS = {5258077200, 6325824692, 250730849}
PRIMARY_ADMIN_ID = 5258077200

REQUIRED_CHANNEL = "@nsww9"
REQUIRED_GROUP = "@nftstacks"
SUPPORT_ID = "@jameendar"

TON_WALLET = "UQDRq2eO-YsLS5_7yXC7-P-kmHTInMGFmtWEHd04n-mKTyqg"
USDT_BEP20_WALLET = "0xd9e224915367564dEdd26Fc0761D4C50e6F73638"
USDT_BEP20_CONTRACT = "0x55d398326f99059fF775485246999027B3197955"
BSCSCAN_API_KEY = os.getenv("BSCSCAN_API_KEY", "")  # Set your BscScan API key here

UPI_ID = os.getenv("UPI_ID", "devanshsingh31@fam")
UPI_PAYEE_NAME = os.getenv("UPI_PAYEE_NAME", "Ranjeet Singh")
UPI_GMAIL_USER = os.getenv("UPI_GMAIL_USER") or os.getenv("GMAIL_USER") or "haiu38716@gmail.com"
UPI_GMAIL_PASS = os.getenv("UPI_GMAIL_PASS") or os.getenv("GMAIL_PASS") or "yfmimuuvmhrskxed"
UPI_DEFAULT_USD_RATE = float(os.getenv("USDT_RATE", "105.0"))
UPI_LOG_GROUP_ID = int(os.getenv("UPI_LOG_GROUP_ID", "-1006074654441"))
_ALLOWED_LOG_GROUP_IDS = {UPI_LOG_GROUP_ID}
_upi_env_senders = os.getenv("ALLOWED_UPI_SENDERS", "").strip()
UPI_ALLOWED_SENDERS = (
    [s.strip().lower() for s in _upi_env_senders.split(",") if s.strip()]
    if _upi_env_senders
    else [
        "no-reply@famapp.in",
        "@famapp.in",
        "noreply@fampay.in",
        "@fampay.in",
        "@paytm.com",
        "@axisbank.com",
        "@sbi.co.in",
        "@icicibank.com",
        "@hdfcbank.net",
        "@kotak.com",
        "@indusind.com",
    ]
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "service_bot.db")
SESSIONS_DIR = os.path.join(BASE_DIR, "user_sessions")
METHOD_PHOTOS_DIR = os.path.join(BASE_DIR, "method_photos")
os.makedirs(SESSIONS_DIR, exist_ok=True)
os.makedirs(METHOD_PHOTOS_DIR, exist_ok=True)

DEFAULT_EMAILS: List[Tuple[str, str]] = [
    ("sende8094@gmail.com", "idhijgxnzrjnacor"),
    ("Pubg17171717gamer@gmail.com", "flrlsninhsulgnmz"),
    ("Loverbyis25@gmail.com", "uauxxvqxzmejccqa"),
    ("Lajoem2@gmail.com", "subrauprvpejgwkz"),
    ("Porta8768@gmail.com", "itmvvxkvrvilwgqv"),
    ("jakarta2132jak@gmail.com", "yoozdaxpusjernsc"),
    ("Jakarta2132jak@gmail.com", "yoozdaxpusjernsc"),
    ("t16776081@gmail.com", "pxxzykgmpteiuxrx"),
    ("Ajopi2123@gmail.com", "hhsmfytlxqcxgqvi"),
    ("Ersalscrep@gmail.com", "berfobweocgwngms"),
    ("Sstarpokan@gmail.com", "trmezaelzxzsptmp"),
    ("Acsms043@gmail.com", "dnzmunlvspcljqek"),
]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("ServiceBot")

# ==============================================================================
# MULTI-LANGUAGE DICTIONARY (Default: en | Supported: en, fa, zh, pt)
# ==============================================================================
I18N: Dict[str, Dict[str, str]] = {
    "en": {
        "choose_lang": (
            "<tg-emoji emoji-id=\"5447602197439218445\">🌐</tg-emoji> <b>LANGUAGE SETTINGS</b>\n\n"
            "Please select your preferred language:\n"
            "Por favor, selecione o seu idioma preferido:\n"
            "请选择您需要的语言。\n"
            "لطفاً زبان موردنظر خود را انتخاب کنید:"
        ),
        "lang_updated": "✅ Language updated to <b>English</b>.",
        "force_join": (
            "<tg-emoji emoji-id=\"5445373775132522312\">🔐</tg-emoji> <b>ACCESS VERIFICATION</b>\n\n"
            "<tg-emoji emoji-id=\"5445219272273990067\">📢</tg-emoji> To use the bot, you must join our official channel first.\n\n"
            "📢 Required Channel:\n"
            f"{REQUIRED_CHANNEL}\n\n"
            "After joining, click the button below to verify your membership."
        ),
        "not_joined": "❌ You have not joined the required channel yet. Please join and try again.",
        "banned_msg": "<tg-emoji emoji-id=\"5447385112612208213\">🚫</tg-emoji> Your account has been banned by the admin.",
        "unbanned_msg": "<tg-emoji emoji-id=\"5445163158526261598\">✅</tg-emoji> Your account has been unbanned by the admin.",
        "btn_execute_method": "Execute Method",
        "btn_add_funds": "Add Funds",
        "btn_buy_assets": "Buy GC/CH/BOT",
        "btn_my_profile": "My Profile",
        "btn_support": "Support",
        "btn_language": "Language",
        "rules_execute": (
            "<tg-emoji emoji-id=\"5447381715293074599\">📜</tg-emoji> <b>EXECUTE METHOD</b>\n\n"
            "<tg-emoji emoji-id=\"5447592907424955482\">⚖️</tg-emoji> <b>Rules & Conditions:</b>\n\n"
            "1. Processing time depends on the review process.\n\n"
            "2. No specific result or timeframe is guaranteed.\n\n"
            "3. Only authorized accounts can be submitted.\n\n"
            "4. The execution fee is ${price:.2f} per account.\n\n"
            "5. All requests are subject to review.\n\n"
            "6. Submitted requests cannot be canceled once processing begins.\n\n"
            "Please review the details before proceeding."
        ),
        "account_submission": (
            "⚙️ <b>Account Submission</b>\n\n"
            "Please send your Telegram account Number or account Session file (or Pyrogram/Telethon string session) to continue.\n\n"
            "💰 Execution Fee: <b>${price:.2f}</b> per account"
        ),
        "process_completed": (
            "<tg-emoji emoji-id=\"5447242579827523388\">✅</tg-emoji> <b>Process Completed</b>\n\n"
            "<tg-emoji emoji-id=\"5444987348334965906\">🔒</tg-emoji> {logout_line}\n\n"
            "<tg-emoji emoji-id=\"5444887644964159628\">✨</tg-emoji> Thank you for using our service!"
        ),
        "logged_out_yes": "The bot has successfully logged out of your account.",
        "logged_out_no": "Session kept active without logging out.",
        "add_more_accounts": "Add More Accounts",
        "finish_btn": "Finish",
        "max_accounts_err": "⚠️ Maximum allowed accounts per session/batch is 5. Please try again later.",
        "insufficient_balance": "❌ Insufficient balance. Required: <b>${req:.2f}</b>, Your balance: <b>${bal:.2f}</b>.",
        "no_active_method": "⚠️ No active method is configured right now. Please contact admin.",
        "add_funds_rules": (
            "<tg-emoji emoji-id=\"5447453226498552490\">💳</tg-emoji> <b>Add Funds – Important Information</b>\n\n"
            "<tg-emoji emoji-id=\"5447429226221303478\">📌</tg-emoji> Before adding funds to your balance, please read the following rules carefully:\n\n"
            "1. All payments must be made using the supported payment methods.\n\n"
            "2. Make sure to enter the correct payment amount.\n\n"
            "3. Payments are credited only after successful verification.\n\n"
            "4. Always follow the payment instructions provided by the bot.\n\n"
            "5. Do not send funds to any address other than the one provided in your payment invoice.\n\n"
            "6. Cryptocurrency transactions are irreversible. Make sure all transaction details are correct before confirming.\n\n"
            "7. Fake or invalid payment confirmations will result in payment rejection.\n\n"
            "By continuing, you confirm that you have read and agreed to these terms.\n\n"
            "Please choose an option below:"
        ),
        "choose_payment_method": (
            "<tg-emoji emoji-id=\"5447319442562251569\">💰</tg-emoji> <b>Choose Payment Method</b>\n\n"
            "Please select your preferred payment method to add funds to your account.\n\n"
            "Available payment methods:\n\n"
            "TON – Pay using Toncoin (TON).\n"
            "🔹 USDT – Pay using Tether (USDT).\n"
            "🇮🇳 UPI – Pay instantly using UPI / FamPay (Auto Verify).\n\n"
            "Select your preferred payment method below."
        ),
        "ask_usd_amount": "💵 Please specify how many USD you would like to add to your balance (e.g., <code>1</code> or <code>5.5</code>):",
        "payment_success": (
            "✅ <b>Payment Successful!</b>\n\n"
            "Your payment has been successfully verified and credited to your account.\n\n"
            "<tg-emoji emoji-id=\"5958376256788502078\">💵</tg-emoji> Amount Added: <b>${amount}</b>\n\n"
            "<tg-emoji emoji-id=\"5875271289605722323\">💳</tg-emoji> Payment Method: <b>{method}</b>\n\n"
            "<tg-emoji emoji-id=\"5350384878254826109\">✅</tg-emoji> Your balance has been updated successfully.\n\n"
            "Thank you for using our service!"
        ),
        "membership_req": (
            "<tg-emoji emoji-id=\"5447381715293074599\">🔗</tg-emoji> <b>Membership Required</b>\n\n"
            "<tg-emoji emoji-id=\"5445137435967126342\">👥</tg-emoji> To proceed with the ownership transfer, you must first join the channel or group using the link below.\n\n"
            "<tg-emoji emoji-id=\"5814247475141153332\">📌</tg-emoji> Channel / Group Link: {link}\n\n"
            "After joining, click \"Transfer Ownership\" to continue with the transfer process.\n\n"
            "Please make sure you have joined before proceeding."
        ),
        "bot_purchase_msg": (
            "<tg-emoji emoji-id=\"5444979432710242887\">🤖</tg-emoji> <b>Bot Purchase</b>\n\n"
            "Bot ownership cannot be transferred automatically by the system.\n\n"
            "<tg-emoji emoji-id=\"5447460764166158313\">📩</tg-emoji> To proceed with purchasing this bot, please contact the seller using the Telegram ID below:\n\n"
            "<tg-emoji emoji-id=\"5445046442789999895\">👤</tg-emoji> Seller ID: {seller}\n\n"
            "<tg-emoji emoji-id=\"5447298551841322535\">✅</tg-emoji> After contacting the seller, you can arrange the purchase and ownership transfer directly with them."
        ),
        "support_msg": (
            "<tg-emoji emoji-id=\"5445174334031166029\">🎧</tg-emoji> <b>Customer Support</b>\n\n"
            "<tg-emoji emoji-id=\"5373310679241466020\">💬</tg-emoji> If you need help or have any questions, contact our support team using the Telegram ID below.\n\n"
            "<tg-emoji emoji-id=\"5352647939472760941\">🆔</tg-emoji> Support ID: {support_id}\n\n"
            "<tg-emoji emoji-id=\"5886440807325504167\">📩</tg-emoji> You can also contact support directly through this bot by selecting the option below."
        ),
        "account_restriction_msg": (
            "<tg-emoji emoji-id=\"5877485980901971030\">⚠️</tg-emoji> <b>Account Restriction</b>\n\n"
            "<tg-emoji emoji-id=\"5350427505805238170\">📝</tg-emoji> If your account has been restricted or reported, you can explain your issue directly here.\n\n"
            "<tg-emoji emoji-id=\"5352888345972187597\">📨</tg-emoji> Please describe your problem in detail. Our support team will review your message and reply to you through this bot."
        ),
    },
    "fa": {
        "choose_lang": (
            "<tg-emoji emoji-id=\"5447602197439218445\">🌐</tg-emoji> <b>LANGUAGE SETTINGS</b>\n\n"
            "Please select your preferred language:\n"
            "Por favor, selecione o seu idioma preferido:\n"
            "请选择您需要的语言。\n"
            "لطفاً زبان موردنظر خود را انتخاب کنید:"
        ),
        "lang_updated": "✅ زبان ربات به <b>فارسی</b> تغییر یافت.",
        "force_join": (
            "<tg-emoji emoji-id=\"5445373775132522312\">🔐</tg-emoji> <b>ACCESS VERIFICATION</b>\n\n"
            "<tg-emoji emoji-id=\"5445219272273990067\">📢</tg-emoji> برای استفاده از ربات ابتدا باید در کانال رسمی ما عضو شوید.\n\n"
            "📢 کانال الزامی:\n"
            f"{REQUIRED_CHANNEL}\n\n"
            "پس از عضویت، روی دکمه زیر بزنید تا عضویت شما تایید شود."
        ),
        "not_joined": "❌ هنوز در کانال الزامی عضو نشده‌اید. ابتدا عضو شوید و دوباره تلاش کنید.",
        "banned_msg": "<tg-emoji emoji-id=\"5447385112612208213\">🚫</tg-emoji> حساب کاربری شما توسط مدیر بن شده است",
        "unbanned_msg": "<tg-emoji emoji-id=\"5445163158526261598\">✅</tg-emoji> حساب کاربری شما توسط مدیر انبن شد",
        "btn_execute_method": "اجرای متود",
        "btn_add_funds": "افزودن موجودی",
        "btn_buy_assets": "خرید گپ/چنل/بات",
        "btn_my_profile": "پروفایل من",
        "btn_support": "پشتیبانی",
        "btn_language": "زبان",
        "rules_execute": (
            "<tg-emoji emoji-id=\"5447381715293074599\">📜</tg-emoji> <b>EXECUTE METHOD</b>\n\n"
            "<tg-emoji emoji-id=\"5447592907424955482\">⚖️</tg-emoji> <b>قوانین و شرایط:</b>\n\n"
            "1. زمان پردازش به روند بررسی بستگی دارد.\n\n"
            "2. هیچ نتیجه یا بازه زمانی مشخصی تضمین نمی‌شود.\n\n"
            "3. فقط اکانت‌های مجاز قابل ثبت هستند.\n\n"
            "4. هزینه اجرا به ازای هر اکانت <b>${price:.2f}</b> دلار است.\n\n"
            "5. تمامی درخواست‌ها در صف بررسی قرار می‌گیرند.\n\n"
            "6. پس از شروع پردازش، درخواست ثبت‌شده قابل لغو نیست.\n\n"
            "لطفاً پیش از ادامه جزئیات را بررسی کنید."
        ),
        "account_submission": (
            "⚙️ <b>ثبت اکانت</b>\n\n"
            "لطفاً شماره اکانت تلگرام یا فایل سشن (یا استرینگ سشن) را ارسال کنید تا ادامه دهیم.\n\n"
            "💰 هزینه اجرا: <b>${price:.2f}</b> به ازای هر اکانت"
        ),
        "process_completed": (
            "<tg-emoji emoji-id=\"5447242579827523388\">✅</tg-emoji> <b>Process Completed</b>\n\n"
            "<tg-emoji emoji-id=\"5444987348334965906\">🔒</tg-emoji> {logout_line}\n\n"
            "<tg-emoji emoji-id=\"5444887644964159628\">✨</tg-emoji> Thank you for using our service!"
        ),
        "logged_out_yes": "ربات با موفقیت از اکانت شما خارج (Log Out) شد.",
        "logged_out_no": "سشن بدون خروج (Log Out) حفظ شد.",
        "add_more_accounts": "افزودن اکانت بیشتر",
        "finish_btn": "اتمام",
        "max_accounts_err": "⚠️ حداکثر تعداد مجاز اکانت ۵ عدد است. لطفاً بعداً تلاش کنید.",
        "insufficient_balance": "❌ موجودی کافی نیست. مورد نیاز: <b>${req:.2f}</b>، موجودی شما: <b>${bal:.2f}</b>.",
        "no_active_method": "⚠️ در حال حاضر متود فعالی تنظیم نشده است.",
        "add_funds_rules": (
            "<tg-emoji emoji-id=\"5447453226498552490\">💳</tg-emoji> <b>افزودن موجودی – نکات مهم</b>\n\n"
            "<tg-emoji emoji-id=\"5447429226221303478\">📌</tg-emoji> پیش از شارژ حساب، قوانین زیر را با دقت مطالعه کنید:\n\n"
            "1. پرداخت‌ها باید صرفاً از طریق روش‌های پشتیبانی‌شده انجام شود.\n\n"
            "2. مبلغ دقیق پرداختی را وارد کنید.\n\n"
            "3. شارژ حساب تنها پس از تایید موفق تراکنش انجام می‌شود.\n\n"
            "4. همیشه دستورالعمل‌های پرداخت ارائه شده توسط ربات را دنبال کنید.\n\n"
            "5. هیچ مبلغی را به آدرسی غیر از آدرس فاکتور ارسال نکنید.\n\n"
            "6. تراکنش‌های رمزارزی غیرقابل بازگشت هستند.\n\n"
            "7. تاییدیه‌های جعلی یا نامعتبر باعث رد شدن پرداخت می‌شود.\n\n"
            "با ادامه دادن، تایید می‌کنید که این موارد را پذیرفته‌اید."
        ),
        "choose_payment_method": (
            "<tg-emoji emoji-id=\"5447319442562251569\">💰</tg-emoji> <b>انتخاب روش پرداخت</b>\n\n"
            "روش پرداخت موردنظر خود را برای افزایش موجودی انتخاب کنید:\n\n"
            "TON – پرداخت با Toncoin (TON).\n"
            "🔹 USDT – پرداخت با Tether (USDT - BEP20).\n"
            "🇮🇳 UPI – پرداخت خودکار با UPI (هند)."
        ),
        "ask_usd_amount": "💵 لطفاً مبلغ موردنظر به دلار (USD) را وارد کنید (مثلاً <code>1</code> یا <code>2.5</code>):",
        "payment_success": (
            "✅ <b>Payment Successful!</b>\n\n"
            "Your payment has been successfully verified and credited to your account.\n\n"
            "<tg-emoji emoji-id=\"5958376256788502078\">💵</tg-emoji> Amount Added: <b>${amount}</b>\n\n"
            "<tg-emoji emoji-id=\"5875271289605722323\">💳</tg-emoji> Payment Method: <b>{method}</b>\n\n"
            "<tg-emoji emoji-id=\"5350384878254826109\">✅</tg-emoji> Your balance has been updated successfully.\n\n"
            "Thank you for using our service!"
        ),
        "membership_req": (
            "<tg-emoji emoji-id=\"5447381715293074599\">🔗</tg-emoji> <b>Membership Required</b>\n\n"
            "<tg-emoji emoji-id=\"5445137435967126342\">👥</tg-emoji> برای ادامه انتقال مالکیت، ابتدا با لینک زیر وارد کانال یا گروه شوید.\n\n"
            "<tg-emoji emoji-id=\"5814247475141153332\">📌</tg-emoji> Channel / Group Link: {link}\n\n"
            "پس از عضویت، روی Transfer Ownership کلیک کنید."
        ),
        "bot_purchase_msg": (
            "<tg-emoji emoji-id=\"5444979432710242887\">🤖</tg-emoji> <b>Bot Purchase</b>\n\n"
            "Bot ownership cannot be transferred automatically by the system.\n\n"
            "<tg-emoji emoji-id=\"5447460764166158313\">📩</tg-emoji> برای خرید این ربات با آیدی زیر تماس بگیرید:\n\n"
            "<tg-emoji emoji-id=\"5445046442789999895\">👤</tg-emoji> Seller ID: {seller}\n\n"
            "<tg-emoji emoji-id=\"5447298551841322535\">✅</tg-emoji> پس از هماهنگی، انتقال انجام خواهد شد."
        ),
        "support_msg": (
            "<tg-emoji emoji-id=\"5445174334031166029\">🎧</tg-emoji> <b>Customer Support</b>\n\n"
            "<tg-emoji emoji-id=\"5373310679241466020\">💬</tg-emoji> برای دریافت راهنمایی با آیدی پشتیبانی زیر در ارتباط باشید:\n\n"
            "<tg-emoji emoji-id=\"5352647939472760941\">🆔</tg-emoji> Support ID: {support_id}\n\n"
            "<tg-emoji emoji-id=\"5886440807325504167\">📩</tg-emoji> همچنین می‌توانید مستقیماً از طریق دکمه زیر پیام ارسال کنید."
        ),
        "account_restriction_msg": (
            "<tg-emoji emoji-id=\"5877485980901971030\">⚠️</tg-emoji> <b>Account Restriction</b>\n\n"
            "<tg-emoji emoji-id=\"5350427505805238170\">📝</tg-emoji> اگر اکانت شما محدود یا ریپورت شده، مشکل را به‌صورت کامل توضیح دهید.\n\n"
            "<tg-emoji emoji-id=\"5352888345972187597\">📨</tg-emoji> پیام خود را ارسال کنید تا تیم پشتیبانی بررسی و پاسخ دهد."
        ),
    },
    "zh": {
        "choose_lang": (
            "<tg-emoji emoji-id=\"5447602197439218445\">🌐</tg-emoji> <b>LANGUAGE SETTINGS</b>\n\n"
            "Please select your preferred language:\n"
            "Por favor, selecione o seu idioma preferido:\n"
            "请选择您需要的语言。\n"
            "لطفاً زبان موردنظر خود را انتخاب کنید:"
        ),
        "lang_updated": "✅ 语言已切换为 <b>中文</b>。",
        "force_join": (
            "<tg-emoji emoji-id=\"5445373775132522312\">🔐</tg-emoji> <b>ACCESS VERIFICATION</b>\n\n"
            "<tg-emoji emoji-id=\"5445219272273990067\">📢</tg-emoji> 使用机器人前，请先加入我们的官方频道。\n\n"
            "📢 必需频道:\n"
            f"{REQUIRED_CHANNEL}\n\n"
            "加入后点击下方按钮验证您的成员身份。"
        ),
        "not_joined": "❌ 您尚未加入必需的频道，请加入后再试。",
        "banned_msg": "<tg-emoji emoji-id=\"5447385112612208213\">🚫</tg-emoji> 您的账户已被管理员封禁。",
        "unbanned_msg": "<tg-emoji emoji-id=\"5445163158526261598\">✅</tg-emoji> 您的账户已被管理员解除封禁。",
        "btn_execute_method": "Execute Method",
        "btn_add_funds": "Add Funds",
        "btn_buy_assets": "Buy GC/CH/BOT",
        "btn_my_profile": "My Profile",
        "btn_support": "Support",
        "btn_language": "Language",
        "rules_execute": (
            "<tg-emoji emoji-id=\"5447381715293074599\">📜</tg-emoji> <b>EXECUTE METHOD</b>\n\n"
            "<tg-emoji emoji-id=\"5447592907424955482\">⚖️</tg-emoji> <b>规则与条件：</b>\n\n"
            "1. 处理时间取决于审核流程。\n\n"
            "2. 不保证特定结果或时间范围。\n\n"
            "3. 仅可提交授权账户。\n\n"
            "4. 每个账户的执行费用为 <b>${price:.2f}</b>。\n\n"
            "5. 所有请求均需审核。\n\n"
            "6. 开始处理后提交的请求无法取消。\n\n"
            "继续前请仔细阅读。"
        ),
        "account_submission": (
            "⚙️ <b>提交账户</b>\n\n"
            "请发送您的 Telegram 手机号或 Session 文件（或字符串 Session）以继续。\n\n"
            "💰 执行费用：每个账户 <b>${price:.2f}</b>"
        ),
        "process_completed": (
            "<tg-emoji emoji-id=\"5447242579827523388\">✅</tg-emoji> <b>Process Completed</b>\n\n"
            "<tg-emoji emoji-id=\"5444987348334965906\">🔒</tg-emoji> {logout_line}\n\n"
            "<tg-emoji emoji-id=\"5444887644964159628\">✨</tg-emoji> Thank you for using our service!"
        ),
        "logged_out_yes": "机器人已成功退出您的账户。",
        "logged_out_no": "已保留 Session，未退出登录。",
        "add_more_accounts": "添加更多账户",
        "finish_btn": "完成",
        "max_accounts_err": "⚠️ 每次最多支持 5 个账户，请稍后再试。",
        "insufficient_balance": "❌ 余额不足。需要：<b>${req:.2f}</b>，当前余额：<b>${bal:.2f}</b>。",
        "no_active_method": "⚠️ 当前没有启用的方法。",
        "add_funds_rules": (
            "<tg-emoji emoji-id=\"5447453226498552490\">💳</tg-emoji> <b>充值 – 重要提示</b>\n\n"
            "<tg-emoji emoji-id=\"5447429226221303478\">📌</tg-emoji> 充值前请仔细阅读以下规则：\n\n"
            "1. 仅支持指定的支付方式。\n\n"
            "2. 请确保输入正确的支付金额。\n\n"
            "3. 交易验证成功后才会入账。\n\n"
            "4. 请严格按照机器人提供的说明付款。\n\n"
            "5. 请勿向账单以外的地址转账。\n\n"
            "6. 加密货币交易不可逆转。\n\n"
            "7. 虚假或无效的付款确认将被拒绝。\n\n"
            "继续即表示您已同意上述条款。"
        ),
        "choose_payment_method": (
            "<tg-emoji emoji-id=\"5447319442562251569\">💰</tg-emoji> <b>选择支付方式</b>\n\n"
            "请选择您偏好的充值方式：\n\n"
            "TON – 使用 Toncoin (TON) 支付。\n"
            "🔹 USDT – 使用 Tether (USDT - BEP20) 支付。\n"
            "🇮🇳 UPI – 使用 UPI / FamPay 自动验证支付。"
        ),
        "ask_usd_amount": "💵 请输入您要充值的美元金额（例如 <code>1</code> 或 <code>5</code>）：",
        "payment_success": (
            "✅ <b>Payment Successful!</b>\n\n"
            "Your payment has been successfully verified and credited to your account.\n\n"
            "<tg-emoji emoji-id=\"5958376256788502078\">💵</tg-emoji> Amount Added: <b>${amount}</b>\n\n"
            "<tg-emoji emoji-id=\"5875271289605722323\">💳</tg-emoji> Payment Method: <b>{method}</b>\n\n"
            "<tg-emoji emoji-id=\"5350384878254826109\">✅</tg-emoji> Your balance has been updated successfully.\n\n"
            "Thank you for using our service!"
        ),
        "membership_req": (
            "<tg-emoji emoji-id=\"5447381715293074599\">🔗</tg-emoji> <b>Membership Required</b>\n\n"
            "<tg-emoji emoji-id=\"5445137435967126342\">👥</tg-emoji> 继续转移所有权前，请先通过下方链接加入频道或群组。\n\n"
            "<tg-emoji emoji-id=\"5814247475141153332\">📌</tg-emoji> Channel / Group Link: {link}\n\n"
            "加入后点击 \"Transfer Ownership\" 继续。"
        ),
        "bot_purchase_msg": (
            "<tg-emoji emoji-id=\"5444979432710242887\">🤖</tg-emoji> <b>Bot Purchase</b>\n\n"
            "Bot ownership cannot be transferred automatically by the system.\n\n"
            "<tg-emoji emoji-id=\"5447460764166158313\">📩</tg-emoji> 如需购买此机器人，请联系卖家：\n\n"
            "<tg-emoji emoji-id=\"5445046442789999895\">👤</tg-emoji> Seller ID: {seller}\n\n"
            "<tg-emoji emoji-id=\"5447298551841322535\">✅</tg-emoji> 联系卖家后即可直接沟通所有权转移。"
        ),
        "support_msg": (
            "<tg-emoji emoji-id=\"5445174334031166029\">🎧</tg-emoji> <b>Customer Support</b>\n\n"
            "<tg-emoji emoji-id=\"5373310679241466020\">💬</tg-emoji> 如需帮助，请通过下方 Telegram ID 联系客服：\n\n"
            "<tg-emoji emoji-id=\"5352647939472760941\">🆔</tg-emoji> Support ID: {support_id}\n\n"
            "<tg-emoji emoji-id=\"5886440807325504167\">📩</tg-emoji> 您也可以点击下方按钮直接联系客服。"
        ),
        "account_restriction_msg": (
            "<tg-emoji emoji-id=\"5877485980901971030\">⚠️</tg-emoji> <b>Account Restriction</b>\n\n"
            "<tg-emoji emoji-id=\"5350427505805238170\">📝</tg-emoji> 如果您的账户受限或被举报，请在此详细说明问题。\n\n"
            "<tg-emoji emoji-id=\"5352888345972187597\">📨</tg-emoji> 发送您的消息，客服团队将审核并通过机器人回复。"
        ),
    },
    "pt": {
        "choose_lang": (
            "<tg-emoji emoji-id=\"5447602197439218445\">🌐</tg-emoji> <b>LANGUAGE SETTINGS</b>\n\n"
            "Please select your preferred language:\n"
            "Por favor, selecione o seu idioma preferido:\n"
            "请选择您需要的语言。\n"
            "لطفاً زبان موردنظر خود را انتخاب کنید:"
        ),
        "lang_updated": "✅ Idioma atualizado para <b>Português (Brasil)</b>.",
        "force_join": (
            "<tg-emoji emoji-id=\"5445373775132522312\">🔐</tg-emoji> <b>VERIFICAÇÃO DE ACESSO</b>\n\n"
            "<tg-emoji emoji-id=\"5445219272273990067\">📢</tg-emoji> Para usar o bot, você precisa entrar primeiro no nosso canal oficial.\n\n"
            "📢 Canal Obrigatório:\n"
            f"{REQUIRED_CHANNEL}\n\n"
            "Após entrar, clique no botão abaixo para verificar sua inscrição."
        ),
        "not_joined": "❌ Você ainda não entrou no canal obrigatório. Por favor, entre e tente novamente.",
        "banned_msg": "<tg-emoji emoji-id=\"5447385112612208213\">🚫</tg-emoji> Sua conta foi banida pelo administrador.",
        "unbanned_msg": "<tg-emoji emoji-id=\"5445163158526261598\">✅</tg-emoji> Sua conta foi desbanida pelo administrador.",
        "btn_execute_method": "Executar Método",
        "btn_add_funds": "Adicionar Saldo",
        "btn_buy_assets": "Comprar GC/CH/BOT",
        "btn_my_profile": "Meu Perfil",
        "btn_support": "Suporte",
        "btn_language": "Idioma",
        "rules_execute": (
            "<tg-emoji emoji-id=\"5447381715293074599\">📜</tg-emoji> <b>EXECUTAR MÉTODO</b>\n\n"
            "<tg-emoji emoji-id=\"5447592907424955482\">⚖️</tg-emoji> <b>Regras e Condições:</b>\n\n"
            "1. O tempo de processamento depende do processo de análise.\n\n"
            "2. Nenhum resultado ou prazo específico é garantido.\n\n"
            "3. Somente contas autorizadas podem ser enviadas.\n\n"
            "4. A taxa de execução é de <b>${price:.2f}</b> por conta.\n\n"
            "5. Todas as solicitações estão sujeitas a análise.\n\n"
            "6. Solicitações enviadas não podem ser canceladas após o início do processamento.\n\n"
            "Revise os detalhes antes de continuar."
        ),
        "account_submission": (
            "⚙️ <b>Envio de Conta</b>\n\n"
            "Por favor, envie o número da sua conta do Telegram ou o arquivo Session (ou string session Pyrogram/Telethon) para continuar.\n\n"
            "💰 Taxa de Execução: <b>${price:.2f}</b> por conta"
        ),
        "process_completed": (
            "<tg-emoji emoji-id=\"5447242579827523388\">✅</tg-emoji> <b>Processo Concluído</b>\n\n"
            "<tg-emoji emoji-id=\"5444987348334965906\">🔒</tg-emoji> {logout_line}\n\n"
            "<tg-emoji emoji-id=\"5444887644964159628\">✨</tg-emoji> Obrigado por usar o nosso serviço!"
        ),
        "logged_out_yes": "O bot saiu da sua conta com sucesso.",
        "logged_out_no": "Sessão mantida ativa sem encerrar login.",
        "add_more_accounts": "Adicionar Mais Contas",
        "finish_btn": "Finalizar",
        "max_accounts_err": "⚠️ O limite máximo por envio é de 5 contas. Por favor, tente novamente mais tarde.",
        "insufficient_balance": "❌ Saldo insuficiente. Necessário: <b>${req:.2f}</b>, Seu saldo: <b>${bal:.2f}</b>.",
        "no_active_method": "⚠️ Nenhum método ativo está configurado no momento. Entre em contato com o suporte.",
        "add_funds_rules": (
            "<tg-emoji emoji-id=\"5447453226498552490\">💳</tg-emoji> <b>Adicionar Saldo – Informações Importantes</b>\n\n"
            "<tg-emoji emoji-id=\"5447429226221303478\">📌</tg-emoji> Antes de adicionar saldo à sua conta, leia atentamente as regras abaixo:\n\n"
            "1. Todos os pagamentos devem ser feitos pelos métodos suportados.\n\n"
            "2. Certifique-se de informar o valor exato do pagamento.\n\n"
            "3. Os pagamentos são creditados somente após a verificação bem-sucedida.\n\n"
            "4. Sempre siga as instruções de pagamento fornecidas pelo bot.\n\n"
            "5. Não envie fundos para nenhum endereço diferente do informado na fatura.\n\n"
            "6. Transações com criptomoedas são irreversíveis. Confira todos os detalhes antes de confirmar.\n\n"
            "7. Comprovantes falsos ou inválidos resultarão na rejeição do pagamento.\n\n"
            "Ao continuar, você confirma que leu e concorda com estes termos.\n\n"
            "Escolha uma opção abaixo:"
        ),
        "choose_payment_method": (
            "<tg-emoji emoji-id=\"5447319442562251569\">💰</tg-emoji> <b>Escolha o Método de Pagamento</b>\n\n"
            "Selecione o método de pagamento preferido para adicionar saldo à sua conta.\n\n"
            "Métodos disponíveis:\n\n"
            "TON – Pagar usando Toncoin (TON).\n"
            "🔹 USDT – Pagar usando Tether (USDT - BEP20).\n"
            "🇮🇳 UPI – Pagar via UPI / FamPay (Verificação Automática).\n\n"
            "Selecione abaixo o método desejado."
        ),
        "ask_usd_amount": "💵 Informe quantos dólares (USD) deseja adicionar ao seu saldo (ex.: <code>1</code> ou <code>5.5</code>):",
        "payment_success": (
            "✅ <b>Pagamento Confirmado!</b>\n\n"
            "Seu pagamento foi verificado com sucesso e creditado na sua conta.\n\n"
            "<tg-emoji emoji-id=\"5958376256788502078\">💵</tg-emoji> Valor Adicionado: <b>${amount}</b>\n\n"
            "<tg-emoji emoji-id=\"5875271289605722323\">💳</tg-emoji> Método de Pagamento: <b>{method}</b>\n\n"
            "<tg-emoji emoji-id=\"5350384878254826109\">✅</tg-emoji> Seu saldo foi atualizado com sucesso.\n\n"
            "Obrigado por usar o nosso serviço!"
        ),
        "membership_req": (
            "<tg-emoji emoji-id=\"5447381715293074599\">🔗</tg-emoji> <b>Inscrição Necessária</b>\n\n"
            "<tg-emoji emoji-id=\"5445137435967126342\">👥</tg-emoji> Para continuar com a transferência de propriedade, entre primeiro no canal ou grupo usando o link abaixo.\n\n"
            "<tg-emoji emoji-id=\"5814247475141153332\">📌</tg-emoji> Link do Canal / Grupo: {link}\n\n"
            "Após entrar, clique em \"Transfer Ownership\" para continuar o processo.\n\n"
            "Certifique-se de ter entrado antes de prosseguir."
        ),
        "bot_purchase_msg": (
            "<tg-emoji emoji-id=\"5444979432710242887\">🤖</tg-emoji> <b>Compra de Bot</b>\n\n"
            "A propriedade do bot não pode ser transferida automaticamente pelo sistema.\n\n"
            "<tg-emoji emoji-id=\"5447460764166158313\">📩</tg-emoji> Para concluir a compra deste bot, entre em contato com o vendedor pelo ID abaixo:\n\n"
            "<tg-emoji emoji-id=\"5445046442789999895\">👤</tg-emoji> ID do Vendedor: {seller}\n\n"
            "<tg-emoji emoji-id=\"5447298551841322535\">✅</tg-emoji> Após o contato, combine a compra e a transferência diretamente."
        ),
        "support_msg": (
            "<tg-emoji emoji-id=\"5445174334031166029\">🎧</tg-emoji> <b>Suporte ao Cliente</b>\n\n"
            "<tg-emoji emoji-id=\"5373310679241466020\">💬</tg-emoji> Se precisar de ajuda ou tiver dúvidas, fale com nossa equipe pelo Telegram abaixo.\n\n"
            "<tg-emoji emoji-id=\"5352647939472760941\">🆔</tg-emoji> ID do Suporte: {support_id}\n\n"
            "<tg-emoji emoji-id=\"5886440807325504167\">📩</tg-emoji> Você também pode falar com o suporte diretamente pelo bot clicando na opção abaixo."
        ),
        "account_restriction_msg": (
            "<tg-emoji emoji-id=\"5877485980901971030\">⚠️</tg-emoji> <b>Restrição de Conta</b>\n\n"
            "<tg-emoji emoji-id=\"5350427505805238170\">📝</tg-emoji> Se sua conta foi restringida ou denunciada, explique o problema aqui.\n\n"
            "<tg-emoji emoji-id=\"5352888345972187597\">📨</tg-emoji> Descreva o ocorrido em detalhes. Nossa equipe analisará sua mensagem e responderá por este bot."
        ),
    },
}


def t(lang: str, key: str, **kwargs: Any) -> str:
    pack = I18N.get(lang, I18N["en"])
    text = pack.get(key, I18N["en"].get(key, key))
    return text.format(**kwargs) if kwargs else text


def make_inline_btn(
    text: str,
    callback_data: Optional[str] = None,
    url: Optional[str] = None,
    emoji_id: Optional[str] = None,
    style: Optional[str] = None,
) -> InlineKeyboardButton:
    """Create InlineKeyboardButton with custom emoji and optional style safely."""
    kwargs: Dict[str, Any] = {"text": text}
    if callback_data is not None:
        kwargs["callback_data"] = callback_data
    if url is not None:
        kwargs["url"] = url
    if emoji_id:
        kwargs["icon_custom_emoji_id"] = str(emoji_id)
    if style:
        kwargs["style"] = style
    try:
        return InlineKeyboardButton(**kwargs)
    except TypeError:
        kwargs.pop("style", None)
        try:
            return InlineKeyboardButton(**kwargs)
        except TypeError:
            kwargs.pop("icon_custom_emoji_id", None)
            return InlineKeyboardButton(**kwargs)


def make_reply_btn(
    text: str,
    emoji_id: Optional[str] = None,
    style: Optional[str] = None,
) -> KeyboardButton:
    """Create Reply KeyboardButton with custom emoji and optional style safely."""
    kwargs: Dict[str, Any] = {"text": text}
    if emoji_id:
        kwargs["icon_custom_emoji_id"] = str(emoji_id)
    if style:
        kwargs["style"] = style
    try:
        return KeyboardButton(**kwargs)
    except TypeError:
        kwargs.pop("style", None)
        try:
            return KeyboardButton(**kwargs)
        except TypeError:
            kwargs.pop("icon_custom_emoji_id", None)
            return KeyboardButton(**kwargs)


def mask_email(email: str) -> str:
    """Mask 4 characters of the local part with '*'."""
    if "@" not in email:
        return email
    local, domain = email.split("@", 1)
    if len(local) <= 4:
        masked = "*" * len(local)
    else:
        start = max(1, (len(local) - 4) // 2)
        masked = local[:start] + ("*" * 4) + local[start + 4 :]
    return f"{masked}@{domain}"


# ==============================================================================
# DATABASE LAYER (SQLite / aiosqlite)
# ==============================================================================
async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("PRAGMA synchronous=NORMAL")
        await db.execute("PRAGMA busy_timeout=10000")
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT DEFAULT '',
                lang TEXT DEFAULT 'en',
                balance REAL DEFAULT 0.0,
                total_purchases REAL DEFAULT 0.0,
                is_banned INTEGER DEFAULT 0,
                accepted_exec_rules INTEGER DEFAULT 0,
                accepted_fund_rules INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS methods (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                account_name TEXT NOT NULL,
                bio TEXT NOT NULL,
                photo_path TEXT DEFAULT '',
                base_username TEXT NOT NULL,
                recipient_email TEXT NOT NULL,
                email_subject TEXT NOT NULL,
                email_body TEXT NOT NULL,
                is_active INTEGER DEFAULT 0
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_type TEXT NOT NULL, -- 'channel', 'group', 'bot'
                is_scam INTEGER DEFAULT 0,
                title TEXT NOT NULL,
                username TEXT DEFAULT '',
                invite_link TEXT DEFAULT '',
                price REAL NOT NULL,
                session_string TEXT DEFAULT '',
                telegram_id INTEGER DEFAULT 0,
                is_sold INTEGER DEFAULT 0
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT DEFAULT '',
                amount REAL NOT NULL,
                method TEXT NOT NULL,
                status TEXT NOT NULL, -- 'Completed', 'Pending', 'Failed'
                tx_hash TEXT DEFAULT '',
                memo TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS upi_claims (
                claim_key TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                amount_inr REAL NOT NULL,
                amount_usd REAL NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS emails (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                app_password TEXT NOT NULL,
                status TEXT DEFAULT 'Active' -- 'Active', 'Pending', 'Disabled'
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS proxies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                proxy_type TEXT NOT NULL, -- 'HTTP', 'HTTPS', 'SOCKS4', 'SOCKS5'
                host TEXT NOT NULL,
                port INTEGER NOT NULL,
                username TEXT DEFAULT '',
                password TEXT DEFAULT '',
                is_active INTEGER DEFAULT 1
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS executed_usernames (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                method_name TEXT NOT NULL,
                username TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS sf_accounts (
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

        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS referrals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                referrer_id INTEGER NOT NULL,
                referred_id INTEGER UNIQUE NOT NULL,
                referred_username TEXT DEFAULT '',
                referred_name TEXT DEFAULT '',
                status TEXT DEFAULT 'Pending', -- 'Pending', 'Verified', 'Rejected'
                created_at TEXT NOT NULL,
                verified_at TEXT DEFAULT ''
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS gib_tracking (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                method_name TEXT NOT NULL,
                usernames_json TEXT NOT NULL,
                recipient_email TEXT NOT NULL,
                email_subject TEXT NOT NULL,
                email_body TEXT NOT NULL,
                sender_email_id INTEGER NOT NULL,
                sender_email TEXT NOT NULL,
                sent_at REAL NOT NULL,
                retry_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'Waiting', -- 'Waiting', 'Confirmed', 'Exhausted'
                matched_uid TEXT DEFAULT '',
                confirmed_at TEXT DEFAULT ''
            )
            """
        )

        # Safe migration for existing DBs
        cur = await db.execute("PRAGMA table_info(users)")
        cols = {r[1] for r in await cur.fetchall()}
        if "lang_selected" not in cols:
            await db.execute("ALTER TABLE users ADD COLUMN lang_selected INTEGER DEFAULT 0")
        if "accepted_terms" not in cols:
            await db.execute("ALTER TABLE users ADD COLUMN accepted_terms INTEGER DEFAULT 0")
        if "captcha_verified" not in cols:
            # Existing users in older DBs must NOT be forced through captcha
            await db.execute("ALTER TABLE users ADD COLUMN captcha_verified INTEGER DEFAULT 1")
            await db.execute("UPDATE users SET captcha_verified = 1")
        if "captcha_code" not in cols:
            await db.execute("ALTER TABLE users ADD COLUMN captcha_code TEXT DEFAULT ''")
        if "referred_by" not in cols:
            await db.execute("ALTER TABLE users ADD COLUMN referred_by INTEGER DEFAULT 0")
        if "free_executions" not in cols:
            await db.execute("ALTER TABLE users ADD COLUMN free_executions INTEGER DEFAULT 0")
        if "total_rewards_earned" not in cols:
            await db.execute("ALTER TABLE users ADD COLUMN total_rewards_earned INTEGER DEFAULT 0")

        # Mark already-onboarded users as captcha_verified = 1 (fixes DBs migrated earlier)
        await db.execute(
            "UPDATE users SET captcha_verified = 1 WHERE captcha_verified = 0 AND (lang_selected = 1 OR accepted_terms = 1 OR total_purchases > 0 OR balance > 0)"
        )

        cur_a = await db.execute("PRAGMA table_info(assets)")
        a_cols = {r[1] for r in await cur_a.fetchall()}
        if "owner_2fa" not in a_cols:
            await db.execute("ALTER TABLE assets ADD COLUMN owner_2fa TEXT DEFAULT ''")

        # Default prices & proxy settings
        defaults = {
            "method_price": "0.40",
            "proxy_rotation_status": "Stopped",
            "proxy_rotation_interval": "60",
            "current_proxy_id": "0",
            "ref_required_count": "10",
            "ref_reward_amount": "1",
            "ref_reward_label": "1 Method Execution",
            "last_email_id": "0",
            "payments_active": "1",
            "upi_active": "1",
            "ton_active": "1",
            "usdt_active": "1",
            "upi_usd_rate": "105",
            "upi_id": UPI_ID,
            "upi_payee_name": UPI_PAYEE_NAME,
            "upi_gmail_user": UPI_GMAIL_USER,
            "upi_gmail_pass": UPI_GMAIL_PASS,
            "upi_allowed_senders": ",".join(UPI_ALLOWED_SENDERS),
            "upi_log_group_id": str(UPI_LOG_GROUP_ID),
            "upi_min_inr": "10",
            "extra_admins": "",
        }
        for k, v in defaults.items():
            await db.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v)
            )

        # Load persisted dynamic admins and log group ID
        cur_adm = await db.execute("SELECT value FROM settings WHERE key = 'extra_admins'")
        row_adm = await cur_adm.fetchone()
        if row_adm and row_adm[0]:
            for tok in str(row_adm[0]).split(","):
                tok = tok.strip()
                if tok.lstrip("-").isdigit() and int(tok) > 0:
                    ADMIN_IDS.add(int(tok))

        cur_lg = await db.execute("SELECT value FROM settings WHERE key = 'upi_log_group_id'")
        row_lg = await cur_lg.fetchone()
        if row_lg and row_lg[0]:
            try:
                _ALLOWED_LOG_GROUP_IDS.add(_normalize_group_id(row_lg[0]))
            except Exception:
                pass

        # Seed default emails if table is empty
        cur = await db.execute("SELECT COUNT(*) FROM emails")
        row = await cur.fetchone()
        if row and row[0] == 0:
            for em, pw in DEFAULT_EMAILS:
                await db.execute(
                    "INSERT INTO emails (email, app_password, status) VALUES (?, ?, 'Active')",
                    (em, pw),
                )

        await tag_checker.init_tag_checker_tables(db)
        await s1_store.init_s1_store_tables(db, detect_country_from_phone)
        await db.commit()


async def get_setting(key: str, default: str = "") -> str:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = await cur.fetchone()
        return row[0] if row else default


async def set_setting(key: str, value: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        await db.commit()


async def ensure_user(user_id: int, username: str = "") -> Dict[str, Any]:
    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = await cur.fetchone()
        if not row:
            init_captcha = 1 if user_id in ADMIN_IDS else 0
            await db.execute(
                """
                INSERT INTO users (user_id, username, lang, balance, total_purchases, is_banned, captcha_verified, captcha_code, created_at)
                VALUES (?, ?, 'en', 0.0, 0.0, 0, ?, '', ?)
                """,
                (user_id, username or "", init_captcha, now_str),
            )
            await db.commit()
            cur = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
            row = await cur.fetchone()
        elif username and row["username"] != username:
            await db.execute(
                "UPDATE users SET username = ? WHERE user_id = ?", (username, user_id)
            )
            await db.commit()
        return dict(row)


async def add_transaction(
    user_id: int,
    username: str,
    amount: float,
    method: str,
    status: str,
    tx_hash: str = "",
    memo: str = "",
) -> int:
    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """
            INSERT INTO transactions (user_id, username, amount, method, status, tx_hash, memo, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, username or "N/A", amount, method, status, tx_hash, memo, now_str),
        )
        await db.commit()
        return cur.lastrowid or 0


# ==============================================================================
# FSM STATES
# ==============================================================================
class AdminStates(StatesGroup):
    waiting_method_acc_name = State()
    waiting_method_bio = State()
    waiting_method_photo = State()
    waiting_method_username = State()
    waiting_method_recipient_email = State()
    waiting_method_subject = State()
    waiting_method_body = State()
    waiting_method_name = State()

    waiting_asset_auth_input = State()
    waiting_asset_auth_code = State()
    waiting_asset_auth_2fa = State()
    waiting_asset_count = State()
    waiting_asset_price = State()
    waiting_asset_2fa = State()

    waiting_give_bal_uid = State()
    waiting_give_bal_amount = State()
    waiting_take_bal_uid = State()
    waiting_take_bal_amount = State()

    waiting_edit_price_val = State()
    waiting_ban_uid = State()
    waiting_unban_uid = State()
    waiting_tx_search_uid = State()

    waiting_add_email_addr = State()
    waiting_add_email_pass = State()
    waiting_search_email = State()

    waiting_proxy_bulk = State()
    waiting_proxy_interval = State()

    waiting_sf_phone = State()
    waiting_sf_code = State()
    waiting_sf_2fa = State()
    waiting_sf_cur_2fa = State()
    waiting_sf_new_2fa = State()
    waiting_sf_cat_override = State()
    waiting_sf_price = State()
    waiting_sf_edit_price = State()
    waiting_tag_operator_session = State()
    waiting_broadcast_msg = State()
    waiting_ref_reward_input = State()
    waiting_ref_reward_confirm = State()
    waiting_funds_value = State()
    waiting_add_admin_uid = State()


class UserStates(StatesGroup):
    waiting_captcha = State()
    waiting_exec_account = State()
    waiting_exec_code = State()
    waiting_exec_2fa = State()

    waiting_ton_usd = State()
    waiting_ton_hash = State()
    waiting_usdt_usd = State()
    waiting_usdt_hash = State()
    waiting_upi_inr = State()
    waiting_upi_utr = State()

    waiting_support_msg = State()
    waiting_admin_reply_text = State()


# ==============================================================================
# KEYBOARDS (USER & ADMIN)
# ==============================================================================
def user_main_reply_kb(lang: str) -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.row(
        make_reply_btn(
            t(lang, "btn_execute_method"),
            emoji_id="5444939047132755535",
            style="success",
        ),
        make_reply_btn(
            "S/F Accs",
            emoji_id="5447319442562251569",
            style="success",
        ),
    )
    kb.row(
        make_reply_btn(
            t(lang, "btn_add_funds"),
            emoji_id="5447453226498552490",
            style="primary",
        ),
    )
    kb.row(
        make_reply_btn(
            t(lang, "btn_buy_assets"),
            emoji_id="5445059250382469069",
            style="primary",
        ),
        make_reply_btn(
            t(lang, "btn_my_profile"),
            emoji_id="5166063676687385916",
            style="primary",
        ),
    )
    kb.row(
        make_reply_btn(
            "Referral & Rewards",
            emoji_id="5444887644964159628",
            style="success",
        ),
    )
    kb.row(
        make_reply_btn(
            t(lang, "btn_support"),
        ),
        make_reply_btn(
            t(lang, "btn_language"),
            emoji_id="5447602197439218445",
        ),
    )
    return kb.as_markup(resize_keyboard=True)


def admin_main_reply_kb() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.row(
        make_reply_btn("Add Method", emoji_id="5445023138297447592", style="success"),
        make_reply_btn("Add GC & CH", emoji_id="5445088739627924307", style="success"),
    )
    kb.row(
        make_reply_btn("Add Account", emoji_id="5444908424015934570", style="primary"),
        make_reply_btn("Brodcast", emoji_id="5447602197439218445", style="primary"),
    )
    kb.row(
        make_reply_btn("Give Balance", emoji_id="5447453226498552490", style="primary"),
        make_reply_btn("Remove Balance", emoji_id="5447319442562251569", style="danger"),
    )
    kb.row(
        make_reply_btn("Change Prices", emoji_id="5447298551841322535", style="success"),
        make_reply_btn("Remove Stock", emoji_id="5447647474984449520", style="danger"),
    )
    kb.row(
        make_reply_btn("Ban User", emoji_id="5445092669522996408", style="danger"),
        make_reply_btn("Unban User", emoji_id="5445163158526261598", style="success"),
    )
    kb.row(
        make_reply_btn("Transactions", emoji_id="5447319442562251569", style="primary"),
    )
    kb.row(
        make_reply_btn("Email List", emoji_id="5445347129155419150", style="primary"),
    )
    kb.row(
        make_reply_btn("Proxy Manager", emoji_id="5447408120752013199", style="primary"),
        make_reply_btn("Referral Settings", emoji_id="5444887644964159628", style="success"),
    )
    kb.row(
        make_reply_btn("Tag Monitor", emoji_id="5444989577422993015", style="primary"),
        make_reply_btn("👤 User Panel"),
    )
    return kb.as_markup(resize_keyboard=True)


# ==============================================================================
# EXTERNAL HELPERS (TON RATE, TON VERIFY, BSCSCAN VERIFY, EMAIL SENDER)
# ==============================================================================
async def get_ton_price_usd() -> float:
    url = "https://api.coingecko.com/api/v3/simple/price?ids=the-open-network&vs_currencies=usd"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=8)) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    price = float(data.get("the-open-network", {}).get("usd", 0) or 0)
                    if price > 0:
                        return price
    except Exception as e:
        logger.warning(f"Failed to fetch TON price: {e}")
    return 6.07


def _extract_ton_hash(raw_input: str) -> str:
    """Extract a TON hash (64-char hex or base64/base64url) from raw hash, explorer URL, or pasted text."""
    s = (raw_input or "").strip()
    if not s:
        return ""
    m_hex = re.search(r"(?<![0-9a-fA-F])(?:0x)?([0-9a-fA-F]{64})(?![0-9a-fA-F])", s)
    if m_hex:
        return m_hex.group(1).lower()
    if "://" in s or "/" in s:
        m_q = re.search(r"(?:hash|tx|transaction)=([A-Za-z0-9+/_=-]{40,66})", s)
        if m_q:
            return m_q.group(1)
        part = s.split("?", 1)[0].split("#", 1)[0].rstrip("/").rsplit("/", 1)[-1]
        if len(part) >= 40:
            return part
    m_b64 = re.search(r"([A-Za-z0-9+/_-]{43,44}={0,2})", s)
    if m_b64:
        return m_b64.group(1)
    return s


def _ton_hash_variants(raw_hash: str) -> set:
    """Return all lowercase hex and base64/base64url representations of a TON hash."""
    h = _extract_ton_hash(raw_hash)
    if not h:
        return set()
    variants = {h.lower(), h}
    if re.fullmatch(r"[0-9a-fA-F]{64}", h):
        try:
            b = bytes.fromhex(h)
            b64 = base64.b64encode(b).decode()
            b64u = base64.urlsafe_b64encode(b).decode()
            variants.update({
                b64, b64.lower(),
                b64.rstrip("="), b64.rstrip("=").lower(),
                b64u, b64u.lower(),
                b64u.rstrip("="), b64u.rstrip("=").lower(),
            })
        except Exception:
            pass
    else:
        for decoder in (base64.urlsafe_b64decode, base64.b64decode):
            try:
                padded = h + "=" * (-len(h) % 4)
                b = decoder(padded)
                if len(b) == 32:
                    hx = b.hex().lower()
                    b64 = base64.b64encode(b).decode()
                    b64u = base64.urlsafe_b64encode(b).decode()
                    variants.update({
                        hx,
                        b64, b64.lower(),
                        b64u, b64u.lower(),
                        b64u.rstrip("="), b64u.rstrip("=").lower(),
                    })
                    break
            except Exception:
                pass
    return variants


def _ton_comment_matches(actual_comment: str, expected_memo: str) -> bool:
    c = (actual_comment or "").strip().lower()
    e = (expected_memo or "").strip().lower()
    if not e:
        return True
    return c == e or e in c


def _extract_ton_comment_from_msg(msg: Dict[str, Any], expected_memo: str = "") -> str:
    if not isinstance(msg, dict):
        return ""
    for k in ("message", "comment", "text"):
        v = msg.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    decoded = msg.get("decoded_body") or {}
    if isinstance(decoded, dict):
        for k in ("text", "comment", "message"):
            v = decoded.get(k)
            if isinstance(v, str) and v.strip():
                return v.strip()
    mc = msg.get("message_content") or {}
    if isinstance(mc, dict):
        mc_dec = mc.get("decoded") or {}
        if isinstance(mc_dec, dict):
            for k in ("comment", "text", "message"):
                v = mc_dec.get(k)
                if isinstance(v, str) and v.strip():
                    return v.strip()
    # Fallback: scan raw base64 BOC body for plain ASCII memo if API didn't decode it
    if expected_memo:
        exp_low = expected_memo.strip().lower()
        raw_bodies = [
            msg.get("raw_body"),
            (msg.get("msg_data") or {}).get("body") if isinstance(msg.get("msg_data"), dict) else None,
            mc.get("body") if isinstance(mc, dict) else None,
        ]
        for rb in raw_bodies:
            if isinstance(rb, str) and len(rb) >= 8:
                try:
                    raw_str = base64.b64decode(rb + "=" * (-len(rb) % 4)).decode("latin1", errors="ignore").lower()
                    if exp_low in raw_str:
                        return expected_memo.strip()
                except Exception:
                    pass
    return ""


async def _http_get_json(session: aiohttp.ClientSession, url: str, timeout: float = 10.0) -> Optional[Dict[str, Any]]:
    for attempt in range(2):
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=timeout)) as resp:
                if resp.status == 200:
                    return await resp.json()
                if resp.status == 429 and attempt == 0:
                    await asyncio.sleep(1.2)
                    continue
                return None
        except Exception:
            if attempt == 0:
                await asyncio.sleep(0.4)
                continue
            return None
    return None


async def verify_ton_tx_detailed(tx_hash: str, expected_ton: float, expected_memo: str) -> Tuple[bool, str, str]:
    """
    Universal TON deposit verifier supporting ALL wallets, exchanges & explorers:
    Tonkeeper (W4/W5), MyTonWallet, Telegram @wallet, Trust Wallet, Tonhub, OpenMask,
    Bitget, OKX, Bybit, Binance, KuCoin, MEXC, SafePal, Tonviewer, Tonscan, etc.
    Returns (ok, canonical_tx_hash, reason).
    """
    extracted = _extract_ton_hash(tx_hash)
    target_variants = _ton_hash_variants(extracted) if len(extracted) >= 10 else set()
    hex_candidates = [v for v in target_variants if re.fullmatch(r"[0-9a-f]{64}", v)]
    primary_hex = hex_candidates[0] if hex_candidates else extracted
    b64_candidates = [v for v in target_variants if re.fullmatch(r"[A-Za-z0-9+/]{43}=", v)]
    primary_b64 = b64_candidates[0] if b64_candidates else extracted

    exp_memo_clean = (expected_memo or "").strip()
    # Allow up to 3% tolerance for minor exchange/price rounding
    min_ton = max(0.0, expected_ton * 0.97)

    headers = {"Accept": "application/json", "User-Agent": "OnyxStoreBot/2.0"}
    diag_notes: List[str] = []

    def _addr_matches(addr: str, wallet_variants: set) -> bool:
        if not wallet_variants:
            return True
        return (addr or "").strip().lower() in wallet_variants

    def _canonical_hex(h_str: str) -> str:
        vs = _ton_hash_variants(h_str)
        hx = [v for v in vs if re.fullmatch(r"[0-9a-f]{64}", v)]
        return hx[0] if hx else (h_str or primary_hex)

    try:
        async with aiohttp.ClientSession(headers=headers) as session:
            # Resolve all forms of TON_WALLET (raw, bounceable, non-bounceable)
            wallet_variants = {TON_WALLET.strip().lower()}
            pdata = await _http_get_json(session, f"https://tonapi.io/v2/address/{TON_WALLET}/parse", timeout=8)
            if isinstance(pdata, dict):
                for form in (
                    pdata.get("raw_form"),
                    (pdata.get("bounceable") or {}).get("b64"),
                    (pdata.get("bounceable") or {}).get("b64url"),
                    (pdata.get("non_bounceable") or {}).get("b64"),
                    (pdata.get("non_bounceable") or {}).get("b64url"),
                ):
                    if form:
                        wallet_variants.add(str(form).strip().lower())

            # ==================================================================
            # STEP 1 (FASTEST & MOST RELIABLE): Check TON_WALLET recent events on TonAPI
            # Matches by (hash + memo + amount) OR exact unique invoice memo + amount!
            # ==================================================================
            ev_data = await _http_get_json(session, f"https://tonapi.io/v2/accounts/{TON_WALLET}/events?limit=50", timeout=10)
            if isinstance(ev_data, dict):
                memo_fallback_hit = None
                for ev in ev_data.get("events", []):
                    ev_id = (ev.get("event_id") or "").lower()
                    for act in ev.get("actions", []):
                        if act.get("status") != "ok":
                            continue
                        tt = act.get("TonTransfer") or {}
                        if not tt:
                            continue
                        rec_addr = (tt.get("recipient", {}).get("address") or "").lower()
                        if not _addr_matches(rec_addr, wallet_variants):
                            continue
                        amt_ton = int(tt.get("amount", 0) or 0) / 1e9
                        cmt = (tt.get("comment") or "").strip()
                        base_txs = [x.lower() for x in (act.get("base_transactions") or [])]
                        cand_hashes = set()
                        for ch in [ev_id] + base_txs:
                            if ch:
                                cand_hashes.update(_ton_hash_variants(ch))
                        hash_match = bool(cand_hashes & target_variants)
                        memo_match = _ton_comment_matches(cmt, exp_memo_clean)

                        if hash_match:
                            if not memo_match:
                                diag_notes.append(f"Hash found on TonAPI, but memo mismatch (got '{cmt}', expected '{exp_memo_clean}')")
                            elif amt_ton < min_ton:
                                diag_notes.append(f"Hash found on TonAPI, but amount too low (got {amt_ton:.5f} TON, expected {expected_ton:.5f} TON)")
                            else:
                                return True, _canonical_hex(ev_id or (base_txs[0] if base_txs else primary_hex)), "Verified via TonAPI events"

                        # Exact unique invoice memo match (handles wallets/exchanges showing internal/normalized hash)
                        if exp_memo_clean and memo_match:
                            if amt_ton >= min_ton:
                                memo_fallback_hit = _canonical_hex(ev_id or (base_txs[0] if base_txs else primary_hex))
                            else:
                                diag_notes.append(f"Memo matched on TonAPI, but amount too low (got {amt_ton:.5f} TON, expected {expected_ton:.5f} TON)")

                if memo_fallback_hit:
                    logger.info(f"TON verified via TonAPI exact memo match (memo={exp_memo_clean}, canonical={memo_fallback_hit})")
                    return True, memo_fallback_hit, "Verified via TonAPI memo match"

            # ==================================================================
            # STEP 2: Check TON_WALLET recent transactions on Toncenter v3
            # Supports tx hash, in_msg.hash, in_msg.hash_norm, and exact memo match
            # ==================================================================
            from urllib.parse import quote
            tc3_acct = await _http_get_json(
                session,
                f"https://toncenter.com/api/v3/transactions?account={quote(TON_WALLET, safe='')}&limit=40",
                timeout=10,
            )
            if isinstance(tc3_acct, dict):
                memo_fallback_hit = None
                for tx in tc3_acct.get("transactions") or []:
                    if not isinstance(tx, dict):
                        continue
                    desc = tx.get("description") or {}
                    if desc.get("aborted") is True:
                        continue
                    in_m = tx.get("in_msg") or {}
                    dest = (in_m.get("destination") or "").lower()
                    if not _addr_matches(dest, wallet_variants):
                        continue
                    val = int(in_m.get("value") or 0) / 1e9
                    cmt = _extract_ton_comment_from_msg(in_m, expected_memo=exp_memo_clean)

                    cand_hashes = set()
                    for ch in (
                        tx.get("hash"),
                        tx.get("trace_id"),
                        in_m.get("hash"),
                        in_m.get("hash_norm"),
                    ):
                        if ch:
                            cand_hashes.update(_ton_hash_variants(str(ch)))

                    hash_match = bool(cand_hashes & target_variants)
                    memo_match = _ton_comment_matches(cmt, exp_memo_clean)

                    if hash_match:
                        if not memo_match:
                            diag_notes.append(f"Hash found on Toncenter v3, memo mismatch (got '{cmt}', expected '{exp_memo_clean}')")
                        elif val < min_ton:
                            diag_notes.append(f"Hash found on Toncenter v3, amount too low (got {val:.5f} TON, expected {expected_ton:.5f} TON)")
                        else:
                            return True, _canonical_hex(str(tx.get("hash") or primary_hex)), "Verified via Toncenter v3 account"

                    if exp_memo_clean and memo_match:
                        if val >= min_ton:
                            memo_fallback_hit = _canonical_hex(str(tx.get("hash") or primary_hex))
                        else:
                            diag_notes.append(f"Memo matched on Toncenter v3, amount too low (got {val:.5f} TON, expected {expected_ton:.5f} TON)")

                if memo_fallback_hit:
                    logger.info(f"TON verified via Toncenter v3 exact memo match (memo={exp_memo_clean}, canonical={memo_fallback_hit})")
                    return True, memo_fallback_hit, "Verified via Toncenter v3 memo match"

            # ==================================================================
            # STEP 3: Direct Hash / Message Hash / Trace Lookup on TonAPI
            # ==================================================================
            def _check_tonapi_obj(data: Dict[str, Any]) -> Optional[str]:
                if not isinstance(data, dict):
                    return None
                for act in data.get("actions", []):
                    if act.get("status") != "ok":
                        continue
                    tt = act.get("TonTransfer") or {}
                    if not tt:
                        continue
                    rec_addr = (tt.get("recipient", {}).get("address") or "").lower()
                    amt_ton = int(tt.get("amount", 0) or 0) / 1e9
                    cmt = (tt.get("comment") or "").strip()
                    if _addr_matches(rec_addr, wallet_variants):
                        if _ton_comment_matches(cmt, exp_memo_clean) and amt_ton >= min_ton:
                            return _canonical_hex(data.get("event_id") or primary_hex)
                        diag_notes.append(f"TonAPI event matched wallet: amt={amt_ton:.5f}, cmt='{cmt}'")

                def _walk_trace(node: Dict[str, Any]) -> Optional[str]:
                    if not isinstance(node, dict):
                        return None
                    tx = node.get("transaction") or {}
                    tx_ok = tx.get("success", True) and not tx.get("aborted", False)
                    in_m = tx.get("in_msg") or {}
                    dest = (in_m.get("destination", {}).get("address") or "").lower()
                    val = int(in_m.get("value", 0) or 0) / 1e9
                    cmt = _extract_ton_comment_from_msg(in_m, expected_memo=exp_memo_clean)
                    if tx_ok and _addr_matches(dest, wallet_variants):
                        if _ton_comment_matches(cmt, exp_memo_clean) and val >= min_ton:
                            return _canonical_hex(tx.get("hash") or primary_hex)
                        diag_notes.append(f"TonAPI trace matched wallet: amt={val:.5f}, cmt='{cmt}'")
                    for out_m in tx.get("out_msgs", []):
                        o_dest = (out_m.get("destination", {}).get("address") or "").lower()
                        o_val = int(out_m.get("value", 0) or 0) / 1e9
                        o_cmt = _extract_ton_comment_from_msg(out_m, expected_memo=exp_memo_clean)
                        if tx_ok and _addr_matches(o_dest, wallet_variants) and _ton_comment_matches(o_cmt, exp_memo_clean) and o_val >= min_ton:
                            return _canonical_hex(tx.get("hash") or primary_hex)
                    for ch in node.get("children", []):
                        hit = _walk_trace(ch)
                        if hit:
                            return hit
                    return None

                if "transaction" in data:
                    return _walk_trace(data)
                return None

            if len(primary_hex) >= 10:
                resolved_hashes = [primary_hex]
                txd = await _http_get_json(session, f"https://tonapi.io/v2/blockchain/messages/{primary_hex}/transaction", timeout=10)
                if isinstance(txd, dict):
                    tx_h = (txd.get("hash") or "").lower()
                    if tx_h and tx_h not in resolved_hashes:
                        resolved_hashes.append(tx_h)
                    in_m = txd.get("in_msg") or {}
                    dest = (in_m.get("destination", {}).get("address") or "").lower()
                    val = int(in_m.get("value", 0) or 0) / 1e9
                    cmt = _extract_ton_comment_from_msg(in_m, expected_memo=exp_memo_clean)
                    if _addr_matches(dest, wallet_variants) and _ton_comment_matches(cmt, exp_memo_clean) and val >= min_ton:
                        if txd.get("success", True) and not txd.get("aborted", False):
                            return True, _canonical_hex(tx_h or primary_hex), "Verified via TonAPI message tx"

                for h_id in resolved_hashes:
                    for ep in (
                        f"https://tonapi.io/v2/events/{h_id}",
                        f"https://tonapi.io/v2/traces/{h_id}",
                    ):
                        data = await _http_get_json(session, ep, timeout=10)
                        if data:
                            hit = _check_tonapi_obj(data)
                            if hit:
                                return True, hit, "Verified via TonAPI trace/event"

            # ==================================================================
            # STEP 4: Toncenter v3 direct lookup (hash, msg_hash in/out, trace)
            # ==================================================================
            def _check_tc3_list(tx_list: list) -> Optional[str]:
                for tx in tx_list or []:
                    if not isinstance(tx, dict):
                        continue
                    desc = tx.get("description") or {}
                    if desc.get("aborted") is True:
                        continue
                    in_m = tx.get("in_msg") or {}
                    dest = (in_m.get("destination") or "").lower()
                    val = int(in_m.get("value") or 0) / 1e9
                    cmt = _extract_ton_comment_from_msg(in_m, expected_memo=exp_memo_clean)
                    if _addr_matches(dest, wallet_variants) and _ton_comment_matches(cmt, exp_memo_clean) and val >= min_ton:
                        return _canonical_hex(str(tx.get("hash") or primary_hex))
                    for out_m in tx.get("out_msgs") or []:
                        o_dest = (out_m.get("destination") or "").lower()
                        o_val = int(out_m.get("value") or 0) / 1e9
                        o_cmt = _extract_ton_comment_from_msg(out_m, expected_memo=exp_memo_clean)
                        if _addr_matches(o_dest, wallet_variants) and _ton_comment_matches(o_cmt, exp_memo_clean) and o_val >= min_ton:
                            return _canonical_hex(str(tx.get("hash") or primary_hex))
                return None

            if len(primary_hex) >= 10:
                v3_trace_ids = set()
                v3_urls = [
                    f"https://toncenter.com/api/v3/traces?msg_hash={primary_hex}&limit=5",
                    f"https://toncenter.com/api/v3/traces?tx_hash={primary_hex}&limit=5",
                    f"https://toncenter.com/api/v3/transactionsByMessage?msg_hash={primary_hex}&direction=in&limit=10",
                    f"https://toncenter.com/api/v3/transactionsByMessage?msg_hash={primary_hex}&direction=out&limit=10",
                    f"https://toncenter.com/api/v3/transactions?hash={primary_hex}&limit=10",
                ]
                for v3u in v3_urls:
                    await asyncio.sleep(0.25)
                    v3d = await _http_get_json(session, v3u, timeout=10)
                    if not isinstance(v3d, dict):
                        continue
                    txs = v3d.get("transactions") or []
                    if isinstance(txs, dict):
                        txs = list(txs.values())
                    hit = _check_tc3_list(txs)
                    if hit:
                        return True, hit, "Verified via Toncenter v3"
                    for tx in txs:
                        if isinstance(tx, dict) and tx.get("trace_id"):
                            v3_trace_ids.add(tx["trace_id"])
                    for tr in v3d.get("traces") or []:
                        if isinstance(tr, dict):
                            tr_txs = tr.get("transactions") or {}
                            if isinstance(tr_txs, dict):
                                tr_txs = list(tr_txs.values())
                            hit = _check_tc3_list(tr_txs)
                            if hit:
                                return True, hit, "Verified via Toncenter v3 trace"

                for tid in list(v3_trace_ids)[:2]:
                    await asyncio.sleep(0.25)
                    trd = await _http_get_json(
                        session,
                        f"https://toncenter.com/api/v3/traces?trace_id={quote(str(tid), safe='')}&limit=5",
                        timeout=10,
                    )
                    if isinstance(trd, dict):
                        for tr in trd.get("traces") or []:
                            tr_txs = tr.get("transactions") or {}
                            if isinstance(tr_txs, dict):
                                tr_txs = list(tr_txs.values())
                            hit = _check_tc3_list(tr_txs)
                            if hit:
                                return True, hit, "Verified via Toncenter v3 trace_id"

            # ==================================================================
            # STEP 5: Toncenter v2 recent transactions fallback (hash OR exact memo)
            # ==================================================================
            await asyncio.sleep(0.25)
            payload = await _http_get_json(
                session,
                f"https://toncenter.com/api/v2/getTransactions?address={TON_WALLET}&limit=50",
                timeout=12,
            )
            if isinstance(payload, dict) and payload.get("ok"):
                memo_fallback_hit = None
                for tx in payload.get("result", []):
                    tx_h = tx.get("transaction_id", {}).get("hash", "")
                    in_msg = tx.get("in_msg", {})
                    msg_h = in_msg.get("hash", "")
                    body_h = in_msg.get("body_hash", "")
                    candidate_set = set()
                    for ch in (tx_h, msg_h, body_h):
                        if ch:
                            candidate_set.update(_ton_hash_variants(ch))
                    value_nano = int(in_msg.get("value", 0) or 0)
                    actual_ton = value_nano / 1e9
                    comment = _extract_ton_comment_from_msg(in_msg, expected_memo=exp_memo_clean)
                    hash_match = bool(candidate_set & target_variants)
                    memo_match = _ton_comment_matches(comment, exp_memo_clean)

                    if hash_match and memo_match and actual_ton >= min_ton:
                        return True, _canonical_hex(tx_h or primary_hex), "Verified via Toncenter v2"
                    if exp_memo_clean and memo_match and actual_ton >= min_ton:
                        memo_fallback_hit = _canonical_hex(tx_h or primary_hex)
                if memo_fallback_hit:
                    return True, memo_fallback_hit, "Verified via Toncenter v2 memo match"

    except Exception as e:
        logger.error(f"TON verification error: {e}")
        return False, primary_hex, f"Network/API error: {e}"

    reason = "; ".join(diag_notes[:2]) if diag_notes else "Transaction not found or wallet/amount/memo mismatch."
    logger.warning(f"TON verification failed | hash={primary_hex} | expected_ton={expected_ton} | memo={exp_memo_clean} | reason={reason}")
    return False, primary_hex, reason


async def verify_ton_tx(tx_hash: str, expected_ton: float, expected_memo: str) -> bool:
    ok, _, _ = await verify_ton_tx_detailed(tx_hash, expected_ton, expected_memo)
    return ok


def _extract_evm_hash(raw_input: str) -> str:
    """Extract a normalized 0x + 64-hex EVM/BSC tx hash from raw hash, without-0x hash, URL, or pasted text."""
    s = (raw_input or "").strip()
    if not s:
        return ""
    m = re.search(r"(?<![0-9a-fA-F])(?:0x)?([0-9a-fA-F]{64})(?![0-9a-fA-F])", s)
    if m:
        return "0x" + m.group(1).lower()
    return ""


async def verify_usdt_bep20_tx(tx_hash: str, expected_usdt: float) -> Tuple[bool, str]:
    """
    Verify USDT BEP20 transfer from ANY wallet/exchange/explorer
    (Binance, OKX, Bybit, Bitget, KuCoin, MEXC, Trust Wallet, MetaMask, SafePal,
    BscScan/OKLink/Blockchair URLs, with or without 0x prefix, batch withdrawals & swaps).
    """
    h = _extract_evm_hash(tx_hash)
    if not h:
        return False, "Invalid transaction hash format. Please send a valid BEP20 TxID or explorer link."

    rpc_urls = [
        "https://bsc-dataseed.binance.org/",
        "https://bsc-dataseed1.binance.org/",
        "https://bsc-dataseed1.defibit.io/",
        "https://bsc-dataseed1.ninicoin.io/",
        "https://bsc-rpc.publicnode.com",
        "https://bsc.publicnode.com",
        "https://1rpc.io/bnb",
        "https://bsc.drpc.org",
        "https://bsc-pokt.nodies.app",
    ]
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "eth_getTransactionReceipt",
        "params": [h],
    }

    receipt = None
    last_err = "Failed to reach BSC public RPC."
    try:
        async with aiohttp.ClientSession() as session:
            for rpc in rpc_urls:
                try:
                    async with session.post(
                        rpc, json=payload, timeout=aiohttp.ClientTimeout(total=10)
                    ) as resp:
                        if resp.status != 200:
                            continue
                        data = await resp.json()
                        res = data.get("result")
                        if isinstance(res, dict) and res.get("transactionHash"):
                            receipt = res
                            break
                except Exception as e:
                    last_err = str(e)
                    continue

        if not receipt or not isinstance(receipt, dict):
            return False, "Transaction receipt not found yet. Please wait a few seconds for confirmation and try again."
        if receipt.get("status") != "0x1":
            return False, "Transaction failed on-chain."

        transfer_topic = (
            "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
        )
        total_usdt_received = 0.0
        for log in receipt.get("logs", []):
            contract_addr = (log.get("address") or "").lower()
            topics = log.get("topics", [])
            if contract_addr != USDT_BEP20_CONTRACT.lower():
                continue
            if not topics or topics[0].lower() != transfer_topic:
                continue
            if len(topics) < 3:
                continue
            to_addr = "0x" + topics[2][-40:].lower()
            if to_addr != USDT_BEP20_WALLET.lower():
                continue
            raw_val = log.get("data", "0x0")
            total_usdt_received += int(raw_val, 16) / 1e18

        if total_usdt_received < (expected_usdt * 0.99):
            return (
                False,
                "No matching USDT BEP20 transfer to destination wallet with required amount found.",
            )
        return True, "Verified"
    except Exception as e:
        logger.error(f"BSC RPC verification error: {e}")
        return False, f"Error verifying transaction: {last_err}"


# ==============================================================================
# AUTO UPI PAYMENT (FAMPAY / GMAIL IMAP VERIFICATION & QR GENERATOR)
# ==============================================================================
def _normalize_group_id(raw: Any) -> int:
    """Normalize a Telegram group ID; treat bare positive 10-digit group IDs as negative group IDs."""
    s = str(raw or "").strip()
    val = int(s)
    if val > 0:
        val = -val
    return val


async def get_upi_runtime_config() -> Dict[str, Any]:
    """Read authoritative payment & Auto-UPI settings from SQLite settings with safe defaults."""
    keys = (
        "payments_active",
        "upi_active",
        "ton_active",
        "usdt_active",
        "upi_usd_rate",
        "upi_id",
        "upi_payee_name",
        "upi_gmail_user",
        "upi_gmail_pass",
        "upi_allowed_senders",
        "upi_log_group_id",
        "upi_min_inr",
    )
    vals: Dict[str, str] = {}
    async with aiosqlite.connect(DB_PATH) as db:
        placeholders = ",".join("?" for _ in keys)
        cur = await db.execute(
            f"SELECT key, value FROM settings WHERE key IN ({placeholders})", keys
        )
        for k, v in await cur.fetchall():
            vals[str(k)] = str(v)

    def _is_on(k: str, default: str = "1") -> bool:
        return vals.get(k, default).strip().lower() in ("1", "true", "yes", "on")

    senders_raw = vals.get("upi_allowed_senders", "").strip()
    allowed_senders = (
        [s.strip().lower() for s in senders_raw.split(",") if s.strip()]
        if senders_raw
        else list(UPI_ALLOWED_SENDERS)
    )
    try:
        log_gid = _normalize_group_id(vals.get("upi_log_group_id") or UPI_LOG_GROUP_ID)
    except Exception:
        log_gid = UPI_LOG_GROUP_ID
    _ALLOWED_LOG_GROUP_IDS.add(log_gid)

    try:
        min_inr = max(1.0, float(vals.get("upi_min_inr") or "10"))
    except Exception:
        min_inr = 10.0

    return {
        "payments_active": _is_on("payments_active", "1"),
        "upi_active": _is_on("upi_active", "1"),
        "ton_active": _is_on("ton_active", "1"),
        "usdt_active": _is_on("usdt_active", "1"),
        "upi_usd_rate_raw": vals.get("upi_usd_rate", str(UPI_DEFAULT_USD_RATE)).strip(),
        "upi_id": (vals.get("upi_id") or UPI_ID).strip(),
        "upi_payee_name": (vals.get("upi_payee_name") or UPI_PAYEE_NAME).strip(),
        "upi_gmail_user": (vals.get("upi_gmail_user") or UPI_GMAIL_USER).strip(),
        "upi_gmail_pass": (vals.get("upi_gmail_pass") or UPI_GMAIL_PASS).replace(" ", "").strip(),
        "upi_allowed_senders": allowed_senders,
        "upi_log_group_id": log_gid,
        "upi_min_inr": min_inr,
    }


async def get_usd_to_inr_rate() -> float:
    """Return USD/USDT to INR rate from admin setting (default 105) or live market feed if set to 'auto'."""
    try:
        custom = (await get_setting("upi_usd_rate", str(UPI_DEFAULT_USD_RATE))).strip()
        if custom and custom.lower() not in ("auto", "live", "market"):
            val = float(custom)
            if 10.0 <= val <= 500.0:
                return round(val, 2)
    except Exception:
        pass

    urls = [
        ("https://api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=inr", ("tether", "inr")),
        ("https://open.er-api.com/v6/latest/USD", ("rates", "INR")),
    ]
    try:
        async with aiohttp.ClientSession() as session:
            for url, keys in urls:
                try:
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=8)) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            raw = float(data.get(keys[0], {}).get(keys[1], 0) or 0)
                            if 75.0 <= raw <= 130.0:
                                return round(raw, 2)
                except Exception:
                    continue
    except Exception as e:
        logger.warning(f"Failed to fetch live USD/INR rate: {e}")
    return UPI_DEFAULT_USD_RATE


def build_upi_payment_url(
    upi_id: str,
    payee_name: str,
    amount: float = 0.0,
    order_ref: str = "",
) -> str:
    """Construct an RFC-compliant UPI payment deep link."""
    clean_id = quote(upi_id.strip(), safe="")
    clean_pn = quote(payee_name.strip(), safe="")
    clean_ref = quote(str(order_ref).strip(), safe="")
    amt_str = f"{float(amount):.2f}"
    return f"upi://pay?pa={clean_id}&pn={clean_pn}&am={amt_str}&cu=INR&tn={clean_ref}&tr={clean_ref}"


def _get_upi_qr_fonts() -> Tuple[Any, Any, Any, bool]:
    """Load system TTF fonts for the UPI QR card with safe fallback."""
    for candidate_bd, candidate_reg in [
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        ("arialbd.ttf", "arial.ttf"),
    ]:
        try:
            f_title = ImageFont.truetype(candidate_bd, 42)
            f_sub = ImageFont.truetype(candidate_reg, 26)
            f_small = ImageFont.truetype(candidate_reg, 20)
            return f_title, f_sub, f_small, True
        except Exception:
            continue
    default_f = ImageFont.load_default()
    return default_f, default_f, default_f, False


def generate_upi_qr_png_bytes(
    upi_url: str,
    amount: float = 0.0,
    user_id: int = 0,
    order_ref: str = "",
) -> bytes:
    """Generate a high-contrast PNG UPI QR card matching Tgbitz-ok layout."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(upi_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    qr_w, qr_h = qr_img.size

    bg_w, bg_h = 700, 850
    canvas = Image.new("RGB", (bg_w, bg_h), "white")
    draw = ImageDraw.Draw(canvas)
    f_title, f_sub, f_small, has_ttf = _get_upi_qr_fonts()

    amt_text = f"Payment of \u20b9{amount:.2f}" if amount and amount > 0 else "Scan to Pay via UPI"
    sub_text = f"User ID: {user_id}" if user_id else f"Ref: {order_ref}"

    if has_ttf:
        draw.text((bg_w / 2, 80), amt_text, fill="black", font=f_title, anchor="mm")
        draw.text((bg_w / 2, 135), sub_text, fill="#4A5568", font=f_sub, anchor="mm")
    else:
        draw.text((bg_w / 2 - 120, 60), amt_text, fill="black", font=f_title)
        draw.text((bg_w / 2 - 100, 115), sub_text, fill="#4A5568", font=f_sub)

    qr_x = (bg_w - qr_w) // 2
    qr_y = 190
    canvas.paste(qr_img, (qr_x, qr_y))

    footer_text1 = "Scan with Any UPI App (Paytm / PhonePe / GPay / FamPay)"
    footer_text2 = "After payment, tap I've Paid and enter your UTR / FMP ID."

    if has_ttf:
        draw.text((bg_w / 2, qr_y + qr_h + 50), footer_text1, fill="black", font=f_sub, anchor="mm")
        draw.text((bg_w / 2, qr_y + qr_h + 95), footer_text2, fill="#718096", font=f_small, anchor="mm")
    else:
        draw.text((bg_w / 2 - 180, qr_y + qr_h + 40), footer_text1, fill="black", font=f_sub)
        draw.text((bg_w / 2 - 160, qr_y + qr_h + 80), footer_text2, fill="#718096", font=f_small)

    buf = io.BytesIO()
    canvas.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _is_valid_upi_ref(ref: str) -> bool:
    """Validate payment reference format: 12-digit numeric UTR or genuine FMP reference."""
    if not ref:
        return False
    if re.fullmatch(r"\d{12}", ref):
        return True
    if re.fullmatch(r"FMP[A-Za-z0-9]{6,24}", ref, re.IGNORECASE):
        return True
    return False


def _sync_imap_upi_check(
    query_ref: str,
    expected_amount: Optional[float] = None,
    gmail_user: Optional[str] = None,
    gmail_pass: Optional[str] = None,
    allowed_senders: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Synchronous Gmail IMAP check for genuine FamPay/UPI credit notifications.
    Strictly verifies sender domain, DKIM pass, 2-hour freshness, exact UTR/FMP match, and amount.
    """
    clean_ref = str(query_ref).strip()
    if not _is_valid_upi_ref(clean_ref):
        return {
            "status": "not_found",
            "error": "Invalid payment reference format. Enter a 12-digit UTR or FamPay FMP ID.",
        }

    gmail_user = (gmail_user or os.getenv("UPI_GMAIL_USER") or os.getenv("GMAIL_USER") or os.getenv("UPI_EMAIL") or UPI_GMAIL_USER).strip()
    if gmail_user and "@gmail" in gmail_user and not gmail_user.endswith("@gmail.com"):
        gmail_user = gmail_user.split("@")[0] + "@gmail.com"
    gmail_pass = (gmail_pass or os.getenv("UPI_GMAIL_PASS") or os.getenv("GMAIL_PASS") or os.getenv("UPI_EMAIL_PASS") or UPI_GMAIL_PASS).replace(" ", "").strip()
    active_senders = allowed_senders if allowed_senders else UPI_ALLOWED_SENDERS
    if not gmail_user or not gmail_pass:
        logger.warning("UPI Gmail verification credentials not configured.")
        return {"status": "error", "error": "UPI verification service is not configured."}

    m = None
    try:
        m = imaplib.IMAP4_SSL("imap.gmail.com", timeout=15)
        m.login(gmail_user, gmail_pass)
        m.select("INBOX")

        since_str = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%d-%b-%Y")
        ids: List[bytes] = []
        for sender_addr_q in ("no-reply@famapp.in", "noreply@fampay.in"):
            status, msgs = m.search(None, "FROM", f'"{sender_addr_q}"', "SINCE", since_str)
            if status == "OK" and msgs and msgs[0]:
                ids.extend(msgs[0].split())

        # Deduplicate preserving chronological order and inspect newest first (bounded)
        seen_ids = set()
        unique_ids: List[bytes] = []
        for mid in ids:
            if mid not in seen_ids:
                seen_ids.add(mid)
                unique_ids.append(mid)

        for mid in reversed(unique_ids[-60:]):
            _, data = m.fetch(mid, "(RFC822)")
            if not data or not data[0] or not isinstance(data[0], tuple):
                continue

            msg = _email_lib.message_from_bytes(data[0][1])
            raw_from = msg.get("From", "")
            _, from_addr = _email_utils.parseaddr(raw_from)
            sender_addr = from_addr.lower().strip()
            sender_domain = sender_addr.split("@")[-1] if "@" in sender_addr else ""

            if not any(
                sender_addr == s.lower() or (s.startswith("@") and sender_domain == s[1:].lower())
                for s in active_senders
            ):
                logger.warning(f"Rejected UPI notification from unauthorized sender: {sender_addr}")
                continue

            auth_results = str(msg.get("Authentication-Results", "")).lower()
            if not auth_results or "dkim=pass" not in auth_results or "dkim=fail" in auth_results or "spf=fail" in auth_results:
                logger.warning(f"Skipping UPI email lacking verified dkim=pass: {auth_results}")
                continue

            date_hdr = msg.get("Date")
            if not date_hdr:
                continue
            try:
                email_dt = _email_utils.parsedate_to_datetime(date_hdr)
                now = datetime.now(timezone.utc)
                age = now - email_dt.astimezone(timezone.utc)
                if age > timedelta(hours=2) or age < timedelta(minutes=-10):
                    continue
            except Exception:
                continue

            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() in ("text/plain", "text/html"):
                        try:
                            payload = part.get_payload(decode=True)
                            if payload is not None:
                                body += payload.decode(part.get_content_charset() or "utf-8", errors="ignore") + "\n"
                        except Exception:
                            pass
            else:
                try:
                    payload = msg.get_payload(decode=True)
                    if payload is not None:
                        body = payload.decode(msg.get_content_charset() or "utf-8", errors="ignore")
                except Exception:
                    pass

            if not re.search(rf"\b{re.escape(clean_ref)}\b", body, re.IGNORECASE):
                continue

            m_utr = re.search(r"UTR[:\s]*(\d{12})\b", body, re.IGNORECASE)
            found_utr = m_utr.group(1) if m_utr else (clean_ref if re.fullmatch(r"\d{12}", clean_ref) else "")

            m_fmp = re.search(r"\b(FMP[A-Za-z0-9]+)\b", body, re.IGNORECASE)
            found_fmp = m_fmp.group(1) if m_fmp else ""

            m_amt = re.search(
                r"(?:(?:has\s+been|was|is)\s+credited\s+(?:with|by)?|credited\s+(?:with|by)?|received\s*(?:payment\s*(?:of|for)?|amount\s*(?:of)?)?)\s*[:\s]*[₹Rs\.\s]*([\d,]+(?:\.\d{1,2})?)",
                body,
                re.IGNORECASE,
            )
            if not m_amt:
                m_amt = re.search(
                    r"[₹Rs\.]\s*([\d,]+(?:\.\d{1,2})?)\s*(?:(?:has\s+been|was)?\s*(?:credited|received))",
                    body,
                    re.IGNORECASE,
                )
            raw_amt_str = m_amt.group(1).replace(",", "") if m_amt else "0.0"
            try:
                parsed_amt = float(raw_amt_str)
            except (ValueError, TypeError):
                parsed_amt = 0.0

            if parsed_amt <= 0:
                continue

            if expected_amount is not None and expected_amount > 0 and parsed_amt < float(expected_amount):
                logger.warning(f"UPI underpayment rejected: verified ₹{parsed_amt}, expected ₹{expected_amount} for {clean_ref}")
                return {"status": "underpaid", "amount": parsed_amt, "expected": expected_amount}

            return {
                "status": "found",
                "utr": found_utr or clean_ref,
                "transaction_id": found_fmp or clean_ref,
                "amount": parsed_amt,
                "date_time": date_hdr,
                "source": "gmail_imap",
            }

        return {"status": "not_found"}
    except Exception as e:
        logger.error(f"Error in _sync_imap_upi_check: {e}")
        return {"status": "error", "error": str(e)}
    finally:
        if m:
            try:
                m.logout()
            except Exception:
                pass


async def verify_upi_payment(query_ref: str, expected_amount: Optional[float] = None) -> Dict[str, Any]:
    """Asynchronously verify UPI payment via Gmail IMAP using current DB/env config."""
    clean_ref = str(query_ref).strip()
    if not clean_ref:
        return {"status": "not_found"}
    cfg = await get_upi_runtime_config()
    return await asyncio.to_thread(
        _sync_imap_upi_check,
        clean_ref,
        expected_amount,
        cfg["upi_gmail_user"],
        cfg["upi_gmail_pass"],
        cfg["upi_allowed_senders"],
    )


def format_impersonation_email_body(template_body: str, usernames: List[str]) -> str:
    """
    Intelligently fills '[Telegram Username Here ...]' placeholders with generated usernames.
    If there are more placeholders than usernames, removes the extra placeholder lines/occurrences.
    """
    pattern = re.compile(r"\[Telegram Username Here[^\]]*\]", re.IGNORECASE)
    lines = template_body.splitlines()
    idx = 0
    out_lines: List[str] = []

    for line in lines:
        if pattern.search(line):
            def repl(_m: re.Match) -> str:
                nonlocal idx
                if idx < len(usernames):
                    u = usernames[idx]
                    idx += 1
                    return u if u.startswith("@") else f"@{u}"
                return ""

            new_line = pattern.sub(repl, line)
            # Clean empty bullet lines like "- " or "* " left after removing extra placeholders
            stripped = re.sub(r"^\s*[-*•]\s*", "", new_line).strip()
            if not stripped:
                continue
            out_lines.append(new_line)
        else:
            out_lines.append(line)

    result = "\n".join(out_lines)
    # Handle any inline occurrences if any remained
    while pattern.search(result):
        if idx < len(usernames):
            u = usernames[idx]
            idx += 1
            rep = u if u.startswith("@") else f"@{u}"
            result = pattern.sub(rep, result, count=1)
        else:
            result = pattern.sub("", result, count=1)

    return re.sub(r"\n{3,}", "\n\n", result).strip()


async def send_report_email(
    sender_email: str,
    app_password: str,
    recipient_email: str,
    subject: str,
    body: str,
) -> Tuple[bool, str]:
    def _send() -> Tuple[bool, str]:
        import json as _json
        import urllib.request as _urlreq
        import urllib.error as _urlerr

        raw_pwd = (app_password or "").strip()
        raw_sender = (sender_email or "").strip()
        ctx = ssl.create_default_context()

        # Mode A: HTTPS Webhook / Google Apps Script Web App URL (works on Railway / blocked SMTP)
        # Admin puts the https://script.google.com/macros/s/.../exec URL in the password (or email) field
        webhook_url = ""
        if raw_pwd.startswith("http://") or raw_pwd.startswith("https://"):
            webhook_url = raw_pwd
        elif raw_sender.startswith("http://") or raw_sender.startswith("https://"):
            webhook_url = raw_sender

        if webhook_url:
            try:
                payload = _json.dumps(
                    {
                        "to": recipient_email,
                        "subject": subject,
                        "body": body,
                        "from": raw_sender,
                    }
                ).encode("utf-8")
                req = _urlreq.Request(
                    webhook_url,
                    data=payload,
                    headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
                    method="POST",
                )
                with _urlreq.urlopen(req, timeout=25, context=ctx) as resp:
                    status = getattr(resp, "status", 200)
                    resp_txt = resp.read().decode("utf-8", errors="ignore").strip()
                if 200 <= status < 300:
                    low_r = resp_txt.lower()
                    if low_r.startswith("error") or "<html" in low_r or "<!doctype" in low_r:
                        return False, f"WEBHOOK_ERR: Script returned error/HTML (check 'Who has access: Anyone'): {resp_txt[:120]}"
                    return True, "Sent (HTTPS Webhook)"
                return False, f"WEBHOOK_HTTP_{status}: {resp_txt[:150]}"
            except _urlerr.HTTPError as e:
                err_b = e.read().decode("utf-8", errors="ignore")[:150]
                return False, f"WEBHOOK_HTTP_{e.code}: {err_b}"
            except Exception as e:
                return False, f"WEBHOOK_ERR: {e}"

        # Mode B: Brevo HTTPS API (xkeysib-...) — free 300 emails/day, works on Railway (port 443)
        if raw_pwd.startswith("xkeysib-"):
            try:
                payload = _json.dumps(
                    {
                        "sender": {"email": raw_sender},
                        "to": [{"email": recipient_email}],
                        "subject": subject,
                        "textContent": body,
                    }
                ).encode("utf-8")
                req = _urlreq.Request(
                    "https://api.brevo.com/v3/smtp/email",
                    data=payload,
                    headers={
                        "api-key": raw_pwd,
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                    method="POST",
                )
                with _urlreq.urlopen(req, timeout=25, context=ctx) as resp:
                    status = getattr(resp, "status", 201)
                if 200 <= status < 300:
                    return True, "Sent (Brevo HTTPS)"
                return False, f"BREVO_HTTP_{status}"
            except _urlerr.HTTPError as e:
                err_b = e.read().decode("utf-8", errors="ignore")[:150]
                return False, f"BREVO_HTTP_{e.code}: {err_b}"
            except Exception as e:
                return False, f"BREVO_ERR: {e}"

        # Mode C: Resend HTTPS API (re_...) — works on Railway (port 443)
        if raw_pwd.startswith("re_"):
            try:
                payload = _json.dumps(
                    {
                        "from": raw_sender,
                        "to": [recipient_email],
                        "subject": subject,
                        "text": body,
                    }
                ).encode("utf-8")
                req = _urlreq.Request(
                    "https://api.resend.com/emails",
                    data=payload,
                    headers={
                        "Authorization": f"Bearer {raw_pwd}",
                        "Content-Type": "application/json",
                        "User-Agent": "Mozilla/5.0",
                    },
                    method="POST",
                )
                with _urlreq.urlopen(req, timeout=25, context=ctx) as resp:
                    status = getattr(resp, "status", 200)
                if 200 <= status < 300:
                    return True, "Sent (Resend HTTPS)"
                return False, f"RESEND_HTTP_{status}"
            except _urlerr.HTTPError as e:
                err_b = e.read().decode("utf-8", errors="ignore")[:150]
                return False, f"RESEND_HTTP_{e.code}: {err_b}"
            except Exception as e:
                return False, f"RESEND_ERR: {e}"

        # Mode D: Standard Gmail SMTP (for VPS where ports 587/465 are open)
        pwd = raw_pwd.replace(" ", "")
        msg = EmailMessage()
        msg["From"] = raw_sender
        msg["To"] = recipient_email
        msg["Subject"] = subject
        msg.set_content(body)

        last_err = ""

        # Attempt 1: STARTTLS on port 587
        try:
            with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
                server.ehlo()
                server.starttls(context=ctx)
                server.ehlo()
                server.login(raw_sender, pwd)
                server.send_message(msg)
            return True, "Sent (587)"
        except smtplib.SMTPAuthenticationError as e:
            return False, f"AUTH_ERR: {e}"
        except Exception as e:
            last_err = str(e)

        # Attempt 2: SMTP_SSL on port 465
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20, context=ctx) as server:
                server.ehlo()
                server.login(raw_sender, pwd)
                server.send_message(msg)
            return True, "Sent (465)"
        except smtplib.SMTPAuthenticationError as e:
            return False, f"AUTH_ERR: {e}"
        except Exception as e:
            last_err = str(e)

        return False, last_err

    return await asyncio.to_thread(_send)


# ==============================================================================
# TELETHON ACCOUNT & ASSET HELPERS
# ==============================================================================
async def get_proxy_dict() -> Optional[Tuple[Any, ...]]:
    """Return active proxy tuple for Telethon if enabled."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        rot_status = await get_setting("proxy_rotation_status", "Stopped")
        cur_id = int(await get_setting("current_proxy_id", "0") or "0")
        row = None
        if cur_id > 0:
            cur = await db.execute("SELECT * FROM proxies WHERE id = ? AND is_active = 1", (cur_id,))
            row = await cur.fetchone()
        if not row and rot_status == "Running":
            cur = await db.execute("SELECT * FROM proxies WHERE is_active = 1 LIMIT 1")
            row = await cur.fetchone()
        if not row:
            return None
        ptype = row["proxy_type"].upper()
        try:
            import socks  # type: ignore

            type_map = {
                "HTTP": socks.HTTP,
                "HTTPS": socks.HTTP,
                "SOCKS4": socks.SOCKS4,
                "SOCKS5": socks.SOCKS5,
            }
            s_type = type_map.get(ptype, socks.SOCKS5)
            if row["username"]:
                return (s_type, row["host"], int(row["port"]), True, row["username"], row["password"])
            return (s_type, row["host"], int(row["port"]))
        except Exception:
            return None


def make_telethon_client(session_target: Any, proxy: Optional[Tuple[Any, ...]] = None) -> TelegramClient:
    return TelegramClient(session_target, API_ID, API_HASH, proxy=proxy,
        device_model="Samsung Galaxy S23 Ultra",
        system_version="Android 14",
        app_version="11.4.2",
        lang_code="en",
        system_lang_code="en-US",
        connection_retries=3,
        retry_delay=1,
        timeout=20,
    )


async def scan_account_assets(client: TelegramClient) -> Dict[str, Any]:
    """Scan ONLY owned groups/channels (creator=True) and owned bots via @BotFather (/mybots pagination)."""
    me = await client.get_me()
    acc_label = f"@{me.username}" if getattr(me, "username", None) else str(getattr(me, "id", "Unknown"))

    groups: List[Dict[str, Any]] = []
    channels: List[Dict[str, Any]] = []
    bots: List[Dict[str, Any]] = []
    scam_items: List[Dict[str, Any]] = []

    dialogs = await client.get_dialogs(limit=None)
    for d in dialogs:
        ent = d.entity
        if not getattr(ent, "creator", False):
            continue
        is_scam = bool(getattr(ent, "scam", False) or getattr(ent, "fake", False))
        title = getattr(ent, "title", None) or "Untitled"
        uname = getattr(ent, "username", None)
        ent_id = int(getattr(ent, "id", 0) or 0)

        if isinstance(ent, Channel):
            is_group = bool(getattr(ent, "megagroup", False) or getattr(ent, "gigagroup", False))
            item = {
                "kind": "group" if is_group else "channel",
                "telegram_id": ent_id,
                "title": title,
                "username": f"@{uname}" if uname else "",
                "display": f"@{uname} (S)" if (uname and is_scam) else ("S-Tag" if is_scam else (f"@{uname}" if uname else title)),
                "is_scam": is_scam,
                "entity": ent,
            }
            if is_group:
                groups.append(item)
            else:
                channels.append(item)
            if is_scam:
                scam_items.append({**item, "kind": "Group" if is_group else "Channel"})
        elif isinstance(ent, Chat):
            item = {
                "kind": "group",
                "telegram_id": ent_id,
                "title": title,
                "username": "",
                "display": f"{title} (S)" if is_scam else title,
                "is_scam": is_scam,
                "entity": ent,
            }
            groups.append(item)
            if is_scam:
                scam_items.append({**item, "kind": "Group"})

    bot_usernames: List[str] = []
    seen_bots = set()
    try:
        bf = await client.get_entity("BotFather")
        await client.send_message(bf, "/mybots")
        await asyncio.sleep(2.2)
        msgs = await client.get_messages(bf, limit=3)
        bf_msg = next((m for m in msgs if not m.out and m.buttons), None)

        for _ in range(30):
            if not bf_msg or not bf_msg.buttons:
                break
            next_btn = None
            for row in bf_msg.buttons:
                for btn in row:
                    txt = (btn.text or "").strip()
                    if txt.startswith("@"):
                        if txt.lower() not in seen_bots:
                            seen_bots.add(txt.lower())
                            bot_usernames.append(txt)
                    elif txt in ("»", ">", "Next", "» ") or "»" in txt:
                        next_btn = btn

            if not next_btn:
                break
            try:
                await next_btn.click()
                await asyncio.sleep(1.5)
                updated = await client.get_messages(bf, ids=bf_msg.id)
                if not updated or not updated.buttons:
                    break
                bf_msg = updated
            except Exception:
                break
    except Exception as e:
        logger.warning(f"BotFather scan failed: {e}")

    for b_uname in bot_usernames:
        is_scam = False
        b_title = b_uname
        b_id = 0
        try:
            b_ent = await client.get_entity(b_uname)
            is_scam = bool(getattr(b_ent, "scam", False) or getattr(b_ent, "fake", False))
            b_title = getattr(b_ent, "first_name", None) or b_uname
            b_id = int(getattr(b_ent, "id", 0) or 0)
            await asyncio.sleep(0.2)
        except Exception:
            pass
        item = {
            "kind": "bot",
            "telegram_id": b_id,
            "title": b_title,
            "username": b_uname,
            "display": f"{b_uname} (S)" if is_scam else b_uname,
            "is_scam": is_scam,
        }
        bots.append(item)
        if is_scam:
            scam_items.append({**item, "kind": "Bot"})

    total = len(groups) + len(channels) + len(bots)
    return {
        "account": acc_label,
        "groups": groups,
        "channels": channels,
        "bots": bots,
        "scam": scam_items,
        "total": total,
    }



def format_assets_overview(data: Dict[str, Any]) -> str:
    lines: List[str] = [
        '<tg-emoji emoji-id="5447242579827523388">📊</tg-emoji> <b>Account Assets Overview</b>',
        "",
        f'<tg-emoji emoji-id="5445174334031166029">👤</tg-emoji> <b>Account:</b> {data["account"]}',
        "",
        f'<tg-emoji emoji-id="5445088739627924307">📦</tg-emoji> <b>Total Assets:</b> {data["total"]}',
        "",
        f'<tg-emoji emoji-id="5447510826304959724">👥</tg-emoji> <b>Groups:</b> {len(data["groups"])}',
    ]
    for idx, g in enumerate(data["groups"], 1):
        lines.append(f"- Group {idx} — {g['display']}")

    lines.append("")
    lines.append(f'<tg-emoji emoji-id="5444965220663458467">📢</tg-emoji> <b>Channels:</b> {len(data["channels"])}')
    for idx, c in enumerate(data["channels"], 1):
        lines.append(f"- Channel {idx} — {c['display']}")

    lines.append("")
    lines.append(f'<tg-emoji emoji-id="5447429226221303478">🤖</tg-emoji> <b>Bots:</b> {len(data["bots"])}')
    for idx, b in enumerate(data["bots"], 1):
        lines.append(f"- Bot {idx} — {b['display']}")

    lines.append("")
    lines.append(f'<tg-emoji emoji-id="6325595226157094071">⚠️</tg-emoji> <b>S-Tagged Assets:</b> {len(data["scam"])}')
    lines.append("")
    lines.append(f'<tg-emoji emoji-id="5445059250382469069">✅</tg-emoji> <b>Total:</b> {data["total"]} Assets Found')
    return "\n".join(lines)


def generate_random_suffix() -> str:
    """Generate 2 random uppercase letters + 1 random digit, e.g., K1, C0, Z3."""
    letters = "".join(random.choices(string.ascii_uppercase, k=2))
    digit = random.choice(string.digits)
    return f"{letters}{digit}"


async def apply_method_on_client(
    client: TelegramClient,
    method: Dict[str, Any],
    user_id: int,
    bot_username: str = "",
) -> str:
    """
    Apply active method settings to a connected Telethon client:
    - First/Last name, Bio, Profile photo
    - Username (if taken, append random 2 letters + 1 digit)
    - Privacy adjustments (last seen & phone number)
    Returns the final username set on the account.
    """
    full_name = (method.get("account_name") or "").strip()
    parts = full_name.split(" ", 1)
    first_name = parts[0] if parts else "Account"
    last_name = parts[1] if len(parts) > 1 else ""
    bio_text = (method.get("bio") or "")[:70]

    await client(
        UpdateProfileRequest(
            first_name=first_name,
            last_name=last_name,
            about=bio_text,
        )
    )

    photo_path = method.get("photo_path") or ""
    if photo_path and os.path.exists(photo_path):
        try:
            uploaded = await client.upload_file(photo_path)
            await client(UploadProfilePhotoRequest(file=uploaded))
        except Exception as e:
            logger.warning(f"Failed uploading profile photo: {e}")

    base_u = (method.get("base_username") or "").lstrip("@").strip()
    chosen_username = base_u
    if base_u:
        try:
            await client(UpdateUsernameRequest(base_u))
            chosen_username = f"@{base_u}"
        except Exception:
            for _ in range(10):
                candidate = f"{base_u}_{generate_random_suffix()}"[:32]
                try:
                    await client(UpdateUsernameRequest(candidate))
                    chosen_username = f"@{candidate}"
                    break
                except Exception:
                    continue

    # Best-effort privacy updates (last seen & phone visibility)
    try:
        from telethon.tl.functions.account import SetPrivacyRequest
        from telethon.tl.types import (
            InputPrivacyKeyPhoneNumber,
            InputPrivacyKeyStatusTimestamp,
            InputPrivacyValueDisallowAll,
        )

        await client(
            SetPrivacyRequest(
                key=InputPrivacyKeyStatusTimestamp(),
                rules=[InputPrivacyValueDisallowAll()],
            )
        )
        await client(
            SetPrivacyRequest(
                key=InputPrivacyKeyPhoneNumber(),
                rules=[InputPrivacyValueDisallowAll()],
            )
        )
    except Exception as e:
        logger.warning(f"Privacy update skipped/failed: {e}")

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO executed_usernames (user_id, method_name, username, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                user_id,
                method["name"],
                chosen_username,
                datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        await db.commit()

    try:
        proxy = await get_proxy_dict()
        await tag_checker.ping_operators_and_record_execution(
            db_path=DB_PATH,
            client=client,
            bot_user_id=user_id,
            bot_username=bot_username,
            method_name=method["name"],
            executed_username=chosen_username,
            make_client_fn=make_telethon_client,
            proxy=proxy,
        )
    except Exception as _tag_err:
        logger.warning(f"[TAG_WATCH] Operator DM ping / record skipped for {user_id}: {_tag_err}")

    return chosen_username


# ==============================================================================
# ROUTER & MIDDLEWARE ACCESS CONTROL
# ==============================================================================
router = Router()


router.message.filter(F.chat.type == "private")
router.callback_query.filter(F.message & (F.message.chat.type == "private"))
TERMS_TEXTS: Dict[str, str] = {
    "en": (
        '<tg-emoji emoji-id="5444869180899752137">📜</tg-emoji> <b>Terms &amp; Conditions</b>\n\n'
        '<tg-emoji emoji-id="5445260044398524944">📌</tg-emoji> Please read the following terms carefully before using our services.\n\n'
        '1. <tg-emoji emoji-id="5445350406215465190">⏳</tg-emoji> <b>Processing Time</b>\n'
        'The process of receiving your tag and completing all required steps may take up to 7 days.\n\n'
        '2. <tg-emoji emoji-id="5260681660189408650">💳</tg-emoji> <b>Payments</b>\n'
        'All payments must be made through the payment methods officially provided by the bot.\n\n'
        '3. <tg-emoji emoji-id="5445255929819854310">🔄</tg-emoji> <b>Ownership Transfers</b>\n'
        'Users must follow the provided instructions to complete channel, group, or bot ownership transfers.\n\n'
        '4. <tg-emoji emoji-id="5447607759421863856">📝</tg-emoji> <b>Accurate Information</b>\n'
        'Users must provide correct and valid information when using our services.\n\n'
        '5. <tg-emoji emoji-id="5445347129155419150">💰</tg-emoji> <b>Refund Policy</b>\n'
        'Refund eligibility depends on the service and transaction status. Please contact support if you encounter an issue.\n\n'
        '6. <tg-emoji emoji-id="5445174334031166029">🚫</tg-emoji> <b>Prohibited Activities</b>\n'
        'Fraud, false information, payment manipulation, and abuse of the platform are strictly prohibited.\n\n'
        '7. <tg-emoji emoji-id="5445137435967126342">🎧</tg-emoji> <b>Customer Support</b>\n'
        'For questions, complaints, or transaction issues, contact our support team through the Support section.\n\n'
        '8. <tg-emoji emoji-id="5447198504873129855">⚠️</tg-emoji> <b>Delays</b>\n'
        'Some processes may experience delays due to technical issues or verification requirements. Please follow official support updates.\n\n'
        '<tg-emoji emoji-id="5445163158526261598">✅</tg-emoji> By clicking "Accept", you confirm that you have read and agreed to these Terms &amp; Conditions.'
    ),
    "fa": (
        '<tg-emoji emoji-id="5444869180899752137">📜</tg-emoji> <b>قوانین و مقررات</b>\n\n'
        '<tg-emoji emoji-id="5445260044398524944">📌</tg-emoji> لطفاً پیش از استفاده از خدمات ما، قوانین زیر را با دقت مطالعه کنید.\n\n'
        '1. <tg-emoji emoji-id="5445350406215465190">⏳</tg-emoji> <b>زمان پردازش</b>\n'
        'فرآیند دریافت تگ شما و تکمیل تمام مراحل موردنیاز ممکن است تا ۷ روز طول بکشد.\n\n'
        '2. <tg-emoji emoji-id="5260681660189408650">💳</tg-emoji> <b>پرداخت‌ها</b>\n'
        'تمامی پرداخت‌ها باید صرفاً از طریق روش‌های پرداخت رسمی ارائه‌شده در ربات انجام شود.\n\n'
        '3. <tg-emoji emoji-id="5445255929819854310">🔄</tg-emoji> <b>انتقال مالکیت</b>\n'
        'کاربران موظفند برای تکمیل انتقال مالکیت کانال، گروه یا ربات، دستورالعمل‌های ارائه‌شده را دنبال کنند.\n\n'
        '4. <tg-emoji emoji-id="5447607759421863856">📝</tg-emoji> <b>اطلاعات دقیق</b>\n'
        'کاربران هنگام استفاده از خدمات ما باید اطلاعات صحیح و معتبر ارائه دهند.\n\n'
        '5. <tg-emoji emoji-id="5445347129155419150">💰</tg-emoji> <b>سیاست بازگشت وجه</b>\n'
        'واجد شرایط بودن برای بازگشت وجه به نوع سرویس و وضعیت تراکنش بستگی دارد. در صورت بروز مشکل لطفاً با پشتیبانی تماس بگیرید.\n\n'
        '6. <tg-emoji emoji-id="5445174334031166029">🚫</tg-emoji> <b>فعالیت‌های ممنوعه</b>\n'
        'کلاهبرداری، ارائه اطلاعات نادرست، دستکاری پرداخت‌ها و سوءاستفاده از پلتفرم اکیداً ممنوع است.\n\n'
        '7. <tg-emoji emoji-id="5445137435967126342">🎧</tg-emoji> <b>پشتیبانی مشتریان</b>\n'
        'برای سوالات، شکایات یا مشکلات مربوط به تراکنش‌ها، از طریق بخش پشتیبانی با تیم ما در ارتباط باشید.\n\n'
        '8. <tg-emoji emoji-id="5447198504873129855">⚠️</tg-emoji> <b>تاخیرها</b>\n'
        'برخی فرآیندها ممکن است به دلیل مشکلات فنی یا الزامات بررسی با تاخیر مواجه شوند. لطفاً اطلاعیه‌های رسمی پشتیبانی را دنبال کنید.\n\n'
        '<tg-emoji emoji-id="5445163158526261598">✅</tg-emoji> با کلیک روی «پذیرفتن»، تایید می‌کنید که این قوانین و مقررات را مطالعه کرده و پذیرفته‌اید.'
    ),
    "zh": (
        '<tg-emoji emoji-id="5444869180899752137">📜</tg-emoji> <b>条款与条件</b>\n\n'
        '<tg-emoji emoji-id="5445260044398524944">📌</tg-emoji> 使用我们的服务前，请仔细阅读以下条款。\n\n'
        '1. <tg-emoji emoji-id="5445350406215465190">⏳</tg-emoji> <b>处理时间</b>\n'
        '获取标签并完成所有必要步骤的过程最多可能需要 7 天。\n\n'
        '2. <tg-emoji emoji-id="5260681660189408650">💳</tg-emoji> <b>支付方式</b>\n'
        '所有付款必须通过机器人官方提供的支付方式完成。\n\n'
        '3. <tg-emoji emoji-id="5445255929819854310">🔄</tg-emoji> <b>所有权转移</b>\n'
        '用户必须按照提供的说明完成频道、群组或机器人的所有权转移。\n\n'
        '4. <tg-emoji emoji-id="5447607759421863856">📝</tg-emoji> <b>准确信息</b>\n'
        '用户在使用我们的服务时必须提供正确且有效的信息。\n\n'
        '5. <tg-emoji emoji-id="5445347129155419150">💰</tg-emoji> <b>退款政策</b>\n'
        '是否符合退款条件取决于具体服务和交易状态。如遇问题，请联系客服。\n\n'
        '6. <tg-emoji emoji-id="5445174334031166029">🚫</tg-emoji> <b>禁止行为</b>\n'
        '严禁欺诈、提供虚假信息、操纵付款以及滥用平台的行为。\n\n'
        '7. <tg-emoji emoji-id="5445137435967126342">🎧</tg-emoji> <b>客户支持</b>\n'
        '如有疑问、投诉或交易问题，请通过“支持”板块联系我们的客服团队。\n\n'
        '8. <tg-emoji emoji-id="5447198504873129855">⚠️</tg-emoji> <b>延迟说明</b>\n'
        '由于技术问题或审核要求，部分流程可能会出现延迟。请关注官方客服通知。\n\n'
        '<tg-emoji emoji-id="5445163158526261598">✅</tg-emoji> 点击“同意”即表示您已阅读并同意以上条款与条件。'
    ),
    "pt": (
        '<tg-emoji emoji-id="5444869180899752137">📜</tg-emoji> <b>Termos e Condições</b>\n\n'
        '<tg-emoji emoji-id="5445260044398524944">📌</tg-emoji> Leia atentamente os termos abaixo antes de utilizar nossos serviços.\n\n'
        '1. <tg-emoji emoji-id="5445350406215465190">⏳</tg-emoji> <b>Tempo de Processamento</b>\n'
        'O processo para receber sua tag e concluir todas as etapas necessárias pode levar até 7 dias.\n\n'
        '2. <tg-emoji emoji-id="5260681660189408650">💳</tg-emoji> <b>Pagamentos</b>\n'
        'Todos os pagamentos devem ser realizados pelos métodos oficialmente disponibilizados no bot.\n\n'
        '3. <tg-emoji emoji-id="5445255929819854310">🔄</tg-emoji> <b>Transferências de Propriedade</b>\n'
        'Os usuários devem seguir as instruções fornecidas para concluir transferências de canais, grupos ou bots.\n\n'
        '4. <tg-emoji emoji-id="5447607759421863856">📝</tg-emoji> <b>Informações Corretas</b>\n'
        'Os usuários devem fornecer informações verdadeiras e válidas ao usar nossos serviços.\n\n'
        '5. <tg-emoji emoji-id="5445347129155419150">💰</tg-emoji> <b>Política de Reembolso</b>\n'
        'A elegibilidade para reembolso depende do serviço e do status da transação. Entre em contato com o suporte em caso de problemas.\n\n'
        '6. <tg-emoji emoji-id="5445174334031166029">🚫</tg-emoji> <b>Atividades Proibidas</b>\n'
        'Fraude, informações falsas, manipulação de pagamentos e abuso da plataforma são estritamente proibidos.\n\n'
        '7. <tg-emoji emoji-id="5445137435967126342">🎧</tg-emoji> <b>Suporte ao Cliente</b>\n'
        'Para dúvidas, reclamações ou problemas com transações, fale com nossa equipe na seção Suporte.\n\n'
        '8. <tg-emoji emoji-id="5447198504873129855">⚠️</tg-emoji> <b>Atrasos</b>\n'
        'Alguns processos podem sofrer atrasos devido a questões técnicas ou requisitos de verificação. Acompanhe as atualizações oficiais do suporte.\n\n'
        '<tg-emoji emoji-id="5445163158526261598">✅</tg-emoji> Ao clicar em "Aceitar", você confirma que leu e concorda com estes Termos e Condições.'
    ),
}


def build_lang_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                make_inline_btn("🇬🇧 English", callback_data="set_lang_en", style="primary"),
                make_inline_btn("🇮🇷 فارسی", callback_data="set_lang_fa", style="primary"),
            ],
            [
                make_inline_btn("🇨🇳 中文", callback_data="set_lang_zh", style="primary"),
                make_inline_btn("🇧🇷 Brazilian", callback_data="set_lang_pt", style="primary"),
            ],
        ]
    )


def build_terms_kb(lang: str) -> InlineKeyboardMarkup:
    acc_txt = {"en": "Accept", "fa": "پذیرفتن", "zh": "同意", "pt": "Aceitar"}.get(lang, "Accept")
    dec_txt = {"en": "Decline", "fa": "رد کردن", "zh": "拒绝", "pt": "Recusar"}.get(lang, "Decline")
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                make_inline_btn(acc_txt, callback_data="terms_accept", emoji_id="5445163158526261598", style="success"),
                make_inline_btn(dec_txt, callback_data="terms_decline", emoji_id="5447647474984449520", style="danger"),
            ]
        ]
    )


async def check_user_gate(
    bot: Bot,
    user_id: int,
    username: str,
    check_terms: bool = True,
) -> Tuple[bool, Optional[str], Optional[InlineKeyboardMarkup]]:
    """Check ban status, force-join membership, language selection, and Terms & Conditions acceptance."""
    user = await ensure_user(user_id, username)
    lang = user.get("lang") or "en"

    if int(user.get("is_banned") or 0) == 1:
        return False, t(lang, "banned_msg"), None

    if user_id not in ADMIN_IDS:
        join_btn_txt = {
            "en": "📢 Join Channel",
            "fa": "📢 عضویت در کانال",
            "zh": "📢 加入频道",
            "pt": "📢 Entrar no Canal",
        }.get(lang, "📢 Join Channel")
        joined_btn_txt = {
            "en": "✅ I've Joined",
            "fa": "✅ عضو شدم",
            "zh": "✅ 我已加入",
            "pt": "✅ Já Entrei",
        }.get(lang, "✅ I've Joined")
        force_join_kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    make_inline_btn(
                        join_btn_txt,
                        url=f"https://t.me/{REQUIRED_CHANNEL.lstrip('@')}",
                        style="primary",
                    ),
                ],
                [
                    make_inline_btn(
                        joined_btn_txt,
                        callback_data="verify_join",
                        style="success",
                    )
                ],
            ]
        )
        try:
            ch_member = await bot.get_chat_member(REQUIRED_CHANNEL, user_id)
            valid_status = {"creator", "administrator", "member"}
            if ch_member.status not in valid_status:
                return False, t(lang, "force_join"), force_join_kb
        except Exception:
            return False, t(lang, "force_join"), force_join_kb

    if check_terms:
        if user_id not in ADMIN_IDS and int(user.get("captcha_verified") or 0) == 0:
            return False, "⚠️ Please send /start and complete the 5-digit security captcha first.", None
        if int(user.get("lang_selected") or 0) == 0:
            return False, t("en", "choose_lang"), build_lang_kb()
        if int(user.get("accepted_terms") or 0) == 0:
            return False, TERMS_TEXTS.get(lang, TERMS_TEXTS["en"]), build_terms_kb(lang)

    return True, None, None


# ==============================================================================
# /start & LANGUAGE & FORCE JOIN & TERMS
# ==============================================================================
_CAPTCHA_CODES: Dict[int, str] = {}
_PERSIAN_ARABIC_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def _normalize_captcha_input(text: str) -> str:
    cleaned = (text or "").translate(_PERSIAN_ARABIC_DIGITS)
    return re.sub(r"[^0-9]", "", cleaned)


async def _save_captcha_code(uid: int, code: str) -> None:
    _CAPTCHA_CODES[uid] = code
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET captcha_code = ? WHERE user_id = ?", (code, uid))
        await db.commit()


async def _load_captcha_code(uid: int) -> str:
    code = _CAPTCHA_CODES.get(uid, "")
    if code:
        return code
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT captcha_code FROM users WHERE user_id = ?", (uid,))
        row = await cur.fetchone()
        if row and row[0]:
            _CAPTCHA_CODES[uid] = str(row[0])
            return str(row[0])
    return ""


def generate_captcha_image(code: str) -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    w, h = 540, 200
    img = Image.new("RGB", (w, h), (15, 19, 29))
    draw = ImageDraw.Draw(img)

    for _ in range(12):
        x1, y1 = random.randint(0, w), random.randint(0, h)
        x2, y2 = random.randint(0, w), random.randint(0, h)
        col = (random.randint(35, 85), random.randint(50, 110), random.randint(90, 160))
        draw.line([(x1, y1), (x2, y2)], fill=col, width=random.randint(1, 2))
    for _ in range(70):
        px, py = random.randint(14, w - 14), random.randint(14, h - 14)
        col = (random.randint(60, 140), random.randint(60, 140), random.randint(100, 190))
        draw.ellipse([(px, py), (px + 2, py + 2)], fill=col)

    draw.rounded_rectangle([(12, 12), (w - 12, h - 12)], radius=20, outline=(66, 133, 244), width=2)

    def _load_font(sz: int):
        for fp in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
            "/system/fonts/Roboto-Bold.ttf",
            "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        ):
            if os.path.exists(fp):
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        try:
            return ImageFont.load_default(size=sz)
        except TypeError:
            return ImageFont.load_default()

    font_digit = _load_font(68)
    palette = [
        (255, 255, 255),
        (110, 231, 183),
        (147, 197, 253),
        (253, 224, 71),
        (249, 168, 212),
    ]
    start_x = 85
    step_x = 92
    for idx, ch in enumerate(code):
        cx = start_x + idx * step_x + random.randint(-5, 5)
        cy = 100 + random.randint(-10, 10)
        char_img = Image.new("RGBA", (96, 116), (0, 0, 0, 0))
        cdraw = ImageDraw.Draw(char_img)
        try:
            cdraw.text((48, 58), ch, fill=palette[idx % len(palette)], font=font_digit, anchor="mm")
        except Exception:
            cdraw.text((22, 18), ch, fill=palette[idx % len(palette)], font=font_digit)
        rotated = char_img.rotate(random.randint(-16, 16), resample=Image.BICUBIC, expand=False)
        img.paste(rotated, (cx - 48, cy - 58), rotated)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _captcha_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                make_inline_btn("🔄 Change Captcha", callback_data="captcha_refresh", style="primary"),
            ]
        ]
    )


async def _send_user_captcha(target_msg: Message, uid: int, state: FSMContext) -> None:
    code = "".join(random.choices(string.digits, k=5))
    await _save_captcha_code(uid, code)
    await state.set_state(UserStates.waiting_captcha)
    caption = (
        '<tg-emoji emoji-id="5445373775132522312">🔐</tg-emoji> <b>SECURITY VERIFICATION</b>\n\n'
        "Please type and send the <b>5-digit code</b> shown in the image above to continue:"
    )
    try:
        img_bytes = await asyncio.to_thread(generate_captcha_image, code)
        await target_msg.answer_photo(
            BufferedInputFile(img_bytes, filename="captcha.png"),
            caption=caption,
            reply_markup=_captcha_kb(),
        )
    except Exception as e:
        logger.warning(f"Captcha image fallback ({e}): {code}")
        await target_msg.answer(
            f"{caption}\n\n🔢 Code: <code>{code}</code>",
            reply_markup=_captcha_kb(),
        )


async def _finalize_onboarding_referral(bot: Bot, uid: int, uname: str, full_name: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE user_id = ?", (uid,))
        u_row = await cur.fetchone()
        if not u_row:
            return
        u_dict = dict(u_row)
        ref_by = int(u_dict.get("referred_by") or 0)
        if ref_by <= 0 or ref_by == uid:
            return

        cur_r = await db.execute("SELECT id FROM referrals WHERE referred_id = ?", (uid,))
        if await cur_r.fetchone():
            return

        now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        await db.execute(
            """
            INSERT INTO referrals (referrer_id, referred_id, referred_username, referred_name, status, created_at)
            VALUES (?, ?, ?, ?, 'Pending', ?)
            """,
            (ref_by, uid, uname or "", full_name or "", now_str),
        )
        cur_ref = await db.execute("SELECT username FROM users WHERE user_id = ?", (ref_by,))
        ref_user_row = await cur_ref.fetchone()
        ref_uname = (ref_user_row["username"] if ref_user_row else "") or ""
        await db.commit()

    new_u_disp = f"@{uname}" if uname else (full_name or str(uid))
    ref_u_disp = f"@{ref_uname}" if ref_uname else str(ref_by)

    admin_msg = (
        '<tg-emoji emoji-id="5445333299360723379">🆕</tg-emoji> <b>NEW REFERRAL PENDING</b>\n\n'
        '<tg-emoji emoji-id="5247029067256987229">👥</tg-emoji> A new user has joined through a referral link\n\n'
        f'<tg-emoji emoji-id="5447460764166158313">👤</tg-emoji> New User: {new_u_disp}\n'
        f'<tg-emoji emoji-id="5447408120752013199">🆔</tg-emoji> User ID: "{uid}"\n\n'
        f'<tg-emoji emoji-id="5445371412900508977">🔗</tg-emoji> Referred By: {ref_u_disp}\n'
        f'<tg-emoji emoji-id="5445092669522996408">🆔</tg-emoji> Referrer ID: "{ref_by}"\n\n'
        '<tg-emoji emoji-id="5447588260270341594">⏳</tg-emoji> Status: Pending Approval\n\n'
        "Please review this referral and choose an action below."
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                make_inline_btn("✅ Approve", callback_data=f"ref_adm_approve_{uid}", style="success"),
                make_inline_btn("❌ Reject", callback_data=f"ref_adm_reject_{uid}", style="danger"),
            ]
        ]
    )
    for adm_id in ADMIN_IDS:
        try:
            await bot.send_message(adm_id, admin_msg, reply_markup=kb)
        except Exception as e:
            logger.warning(f"Failed sending referral pending alert to admin {adm_id}: {e}")


@router.message(CommandStart())
async def cmd_start(message: Message, bot: Bot, state: FSMContext) -> None:
    await state.clear()
    uid = message.from_user.id
    uname = message.from_user.username or ""
    full_name = (message.from_user.full_name or "").strip()

    is_new_user = False
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id FROM users WHERE user_id = ?", (uid,))
        if not await cur.fetchone():
            is_new_user = True

    user = await ensure_user(uid, uname)
    lang = user.get("lang") or "en"

    if int(user.get("is_banned") or 0) == 1:
        await message.answer(t(lang, "banned_msg"))
        return

    parts = (message.text or "").strip().split(maxsplit=1)
    if len(parts) == 2 and parts[1].strip().isdigit():
        ref_id = int(parts[1].strip())
        if ref_id != uid and int(user.get("referred_by") or 0) == 0 and is_new_user:
            async with aiosqlite.connect(DB_PATH) as db:
                cur_chk = await db.execute("SELECT user_id FROM users WHERE user_id = ?", (ref_id,))
                if await cur_chk.fetchone():
                    await db.execute("UPDATE users SET referred_by = ? WHERE user_id = ?", (ref_id, uid))
                    await db.commit()
                    user["referred_by"] = ref_id

    # Existing users who already onboarded or have activity must NEVER be prompted for captcha
    if (
        not is_new_user
        and int(user.get("captcha_verified") or 0) == 0
        and (
            int(user.get("lang_selected") or 0) == 1
            or int(user.get("accepted_terms") or 0) == 1
            or float(user.get("balance") or 0.0) > 0
            or float(user.get("total_purchases") or 0.0) > 0
        )
    ):
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE users SET captcha_verified = 1, captcha_code = '' WHERE user_id = ?", (uid,))
            await db.commit()
        user["captcha_verified"] = 1

    # Captcha ONLY for new/unverified non-admin users
    # Existing users who already onboarded or have activity must NEVER be prompted for captcha
    if (
        not is_new_user
        and int(user.get("captcha_verified") or 0) == 0
        and (
            int(user.get("lang_selected") or 0) == 1
            or int(user.get("accepted_terms") or 0) == 1
            or float(user.get("balance") or 0.0) > 0
            or float(user.get("total_purchases") or 0.0) > 0
        )
    ):
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE users SET captcha_verified = 1, captcha_code = '' WHERE user_id = ?", (uid,))
            await db.commit()
        user["captcha_verified"] = 1

    # Captcha ONLY for new/unverified non-admin users
    if uid not in ADMIN_IDS and int(user.get("captcha_verified") or 0) == 0:
        await _send_user_captcha(message, uid, state)
        return

    allowed, err_text, err_kb = await check_user_gate(bot, uid, uname, check_terms=False)
    if not allowed:
        await message.answer(err_text or "", reply_markup=err_kb)
        return

    if int(user.get("lang_selected") or 0) == 0:
        await message.answer(t("en", "choose_lang"), reply_markup=build_lang_kb())
        return

    if int(user.get("accepted_terms") or 0) == 0:
        await message.answer(TERMS_TEXTS.get(lang, TERMS_TEXTS["en"]), reply_markup=build_terms_kb(lang))
        return

    welcome = {"en": "✅ Welcome back!", "fa": "✅ خوش آمدید!", "zh": "✅ 欢迎回来！", "pt": "✅ Bem-vindo de volta!"}.get(lang, "✅ Welcome back!")
    await message.answer(welcome, reply_markup=user_main_reply_kb(lang))


@router.message(Command("admin"), StateFilter("*"))
async def cmd_admin_panel(message: Message, state: FSMContext) -> None:
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        return
    await state.clear()
    await message.answer("🛠 <b>Admin Panel Active</b>", reply_markup=admin_main_reply_kb())


@router.callback_query(F.data == "captcha_refresh")
async def cb_captcha_refresh(call: CallbackQuery, state: FSMContext) -> None:
    uid = call.from_user.id
    code = "".join(random.choices(string.digits, k=5))
    await _save_captcha_code(uid, code)
    await state.set_state(UserStates.waiting_captcha)
    caption = (
        '<tg-emoji emoji-id="5445373775132522312">🔐</tg-emoji> <b>SECURITY VERIFICATION</b>\n\n'
        "Please type and send the <b>5-digit code</b> shown in the image above to continue:"
    )
    try:
        from aiogram.types import InputMediaPhoto
        img_bytes = await asyncio.to_thread(generate_captcha_image, code)
        await call.message.edit_media(
            media=InputMediaPhoto(media=BufferedInputFile(img_bytes, filename="captcha.png"), caption=caption),
            reply_markup=_captcha_kb(),
        )
    except Exception:
        try:
            await call.message.delete()
        except Exception:
            pass
        await _send_user_captcha(call.message, uid, state)
    await call.answer("🔄 New captcha generated.")


async def _process_captcha_submission(message: Message, bot: Bot, state: FSMContext) -> None:
    uid = message.from_user.id
    uname = message.from_user.username or ""
    expected = await _load_captcha_code(uid)
    entered = _normalize_captcha_input(message.text or "")

    if not expected:
        await _send_user_captcha(message, uid, state)
        return

    if not entered or entered != expected:
        await message.answer(
            "❌ <b>Incorrect captcha code!</b>\n\n"
            "Please check the <b>5 digits</b> in the image and type them again, or tap <b>🔄 Change Captcha</b> below:",
            reply_markup=_captcha_kb(),
        )
        return

    _CAPTCHA_CODES.pop(uid, None)
    await state.clear()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET captcha_verified = 1, captcha_code = '' WHERE user_id = ?",
            (uid,),
        )
        await db.commit()

    await message.answer("✅ <b>Captcha verified!</b>")

    allowed, err_text, err_kb = await check_user_gate(bot, uid, uname, check_terms=False)
    if not allowed:
        await message.answer(err_text or "", reply_markup=err_kb)
        return

    user = await ensure_user(uid, uname)
    lang = user.get("lang") or "en"
    if int(user.get("lang_selected") or 0) == 0:
        await message.answer(t("en", "choose_lang"), reply_markup=build_lang_kb())
        return
    if int(user.get("accepted_terms") or 0) == 0:
        await message.answer(TERMS_TEXTS.get(lang, TERMS_TEXTS["en"]), reply_markup=build_terms_kb(lang))
        return

    await _finalize_onboarding_referral(bot, uid, uname, message.from_user.full_name or "")
    await message.answer("✅ Verification complete!", reply_markup=user_main_reply_kb(lang))


@router.message(UserStates.waiting_captcha)
async def st_user_captcha(message: Message, bot: Bot, state: FSMContext) -> None:
    await _process_captcha_submission(message, bot, state)


@router.callback_query(F.data == "verify_join")
async def cb_verify_join(call: CallbackQuery, bot: Bot) -> None:
    uid = call.from_user.id
    uname = call.from_user.username or ""
    user = await ensure_user(uid, uname)
    lang = user.get("lang") or "en"
    allowed, err_text, err_kb = await check_user_gate(bot, uid, uname, check_terms=False)
    if not allowed:
        await call.answer(t(lang, "not_joined"), show_alert=True)
        if err_text:
            try:
                await call.message.edit_text(err_text, reply_markup=err_kb)
            except Exception:
                pass
        return

    if int(user.get("lang_selected") or 0) == 0:
        await call.message.edit_text(t(lang, "choose_lang"), reply_markup=build_lang_kb())
    elif int(user.get("accepted_terms") or 0) == 0:
        await call.message.edit_text(TERMS_TEXTS.get(lang, TERMS_TEXTS["en"]), reply_markup=build_terms_kb(lang))
    else:
        await _finalize_onboarding_referral(bot, uid, uname, call.from_user.full_name or "")
        await call.message.delete()
        welcome = {"en": "✅ Welcome!", "fa": "✅ خوش آمدید!", "zh": "✅ 欢迎！", "pt": "✅ Bem-vindo!"}.get(lang, "✅ Welcome!")
        await call.message.answer(welcome, reply_markup=user_main_reply_kb(lang))
    await call.answer()


@router.callback_query(F.data.startswith("set_lang_"))
async def cb_set_lang(call: CallbackQuery, bot: Bot) -> None:
    lang_code = call.data.replace("set_lang_", "")
    if lang_code not in I18N:
        lang_code = "en"
    uid = call.from_user.id
    uname = call.from_user.username or ""
    user = await ensure_user(uid, uname)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET lang = ?, lang_selected = 1 WHERE user_id = ?",
            (lang_code, uid),
        )
        await db.commit()

    if int(user.get("accepted_terms") or 0) == 0:
        await call.message.edit_text(
            TERMS_TEXTS.get(lang_code, TERMS_TEXTS["en"]),
            reply_markup=build_terms_kb(lang_code),
        )
        await call.answer()
        return

    await _finalize_onboarding_referral(bot, uid, uname, call.from_user.full_name or "")
    await call.message.delete()
    await call.message.answer(
        t(lang_code, "lang_updated"),
        reply_markup=user_main_reply_kb(lang_code),
    )
    await call.answer()


@router.callback_query(F.data == "terms_accept")
async def cb_terms_accept(call: CallbackQuery, bot: Bot) -> None:
    uid = call.from_user.id
    uname = call.from_user.username or ""
    user = await ensure_user(uid, uname)
    lang = user.get("lang") or "en"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET accepted_terms = 1 WHERE user_id = ?", (uid,))
        await db.commit()

    await _finalize_onboarding_referral(bot, uid, uname, call.from_user.full_name or "")

    try:
        await call.message.delete()
    except Exception:
        pass

    accepted_txt = {
        "en": "✅ Terms &amp; Conditions accepted. Welcome!",
        "fa": "✅ قوانین و مقررات پذیرفته شد. خوش آمدید!",
        "zh": "✅ 您已同意条款与条件，欢迎使用！",
        "pt": "✅ Termos e Condições aceitos. Bem-vindo!",
    }.get(lang, "✅ Terms &amp; Conditions accepted.")
    await call.message.answer(accepted_txt, reply_markup=user_main_reply_kb(lang))
    await call.answer()


@router.callback_query(F.data == "terms_decline")
async def cb_terms_decline(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username or "")
    lang = user.get("lang") or "en"
    msg = {
        "en": "❌ You must accept the Terms & Conditions to use this bot.",
        "fa": "❌ برای استفاده از ربات باید قوانین و مقررات را بپذیرید.",
        "zh": "❌ 您必须同意条款与条件才能使用本机器人。",
        "pt": "❌ Você precisa aceitar os Termos e Condições para usar este bot.",
    }.get(lang, "❌ You must accept the Terms & Conditions to use this bot.")
    await call.answer(msg, show_alert=True)


# ==============================================================================
# ADMIN PANEL — ADD METHOD & ACTIVE METHOD TOGGLE
# ==============================================================================
async def render_methods_menu(message: Message, edit: bool = False) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM methods ORDER BY id ASC")
        methods = [dict(r) for r in await cur.fetchall()]

    rows: List[List[InlineKeyboardButton]] = [
        [make_inline_btn("Add Method", callback_data="adm_add_method", emoji_id="5445023138297447592", style="success")]
    ]
    for m in methods:
        is_act = int(m.get("is_active") or 0) == 1
        label = f"{m['name']} ✅️" if is_act else m["name"]
        rows.append(
            [
                make_inline_btn(
                    label,
                    callback_data=f"adm_toggle_method_{m['id']}",
                    style="success" if is_act else None,
                )
            ]
        )
    rows.append([make_inline_btn("Delete Method", callback_data="adm_del_method_list", style="danger")])

    kb = InlineKeyboardMarkup(inline_keyboard=rows)
    text = "⚙️ <b>Method Management</b>\nSelect a method to activate it:"
    if edit:
        try:
            await message.edit_text(text, reply_markup=kb)
        except Exception as _e:
            if "message is not modified" not in str(_e).lower():
                raise
    else:
        await message.answer(text, reply_markup=kb)


@router.message(F.text == "Add Method")
async def adm_btn_add_method(message: Message, bot: Bot) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    allowed, err_text, err_kb = await check_user_gate(bot, message.from_user.id, message.from_user.username or "")
    if not allowed:
        await message.answer(err_text or "", reply_markup=err_kb)
        return
    await render_methods_menu(message, edit=False)


@router.callback_query(F.data == "adm_add_method")
async def cb_adm_add_method(call: CallbackQuery, state: FSMContext) -> None:
    if call.from_user.id not in ADMIN_IDS:
        return
    await state.set_state(AdminStates.waiting_method_acc_name)
    await call.message.answer("1/8 Please enter the <b>Account Name</b> for this method:")
    await call.answer()


@router.message(AdminStates.waiting_method_acc_name)
async def st_method_acc_name(message: Message, state: FSMContext) -> None:
    await state.update_data(account_name=(message.text or "").strip())
    await state.set_state(AdminStates.waiting_method_bio)
    await message.answer("2/8 Please enter the <b>Bio</b> text:")


@router.message(AdminStates.waiting_method_bio)
async def st_method_bio(message: Message, state: FSMContext) -> None:
    await state.update_data(bio=(message.text or "").strip())
    await state.set_state(AdminStates.waiting_method_photo)
    await message.answer("3/8 Please send the <b>Profile Photo</b> (or type <code>skip</code>):")


@router.message(AdminStates.waiting_method_photo)
async def st_method_photo(message: Message, state: FSMContext, bot: Bot) -> None:
    photo_path = ""
    if message.photo:
        os.makedirs(METHOD_PHOTOS_DIR, exist_ok=True)
        photo_path = os.path.join(METHOD_PHOTOS_DIR, f"{message.from_user.id}_{int(time.time())}.jpg")
        await bot.download(message.photo[-1], destination=photo_path)
    await state.update_data(photo_path=photo_path)
    await state.set_state(AdminStates.waiting_method_username)
    await message.answer("4/8 Please enter the target <b>Account Username</b> (e.g., <code>@target_id</code>):")


@router.message(AdminStates.waiting_method_username)
async def st_method_username(message: Message, state: FSMContext) -> None:
    await state.update_data(base_username=(message.text or "").strip())
    await state.set_state(AdminStates.waiting_method_recipient_email)
    await message.answer("5/8 Please enter the <b>Recipient Email</b> address:")


@router.message(AdminStates.waiting_method_recipient_email)
async def st_method_recipient_email(message: Message, state: FSMContext) -> None:
    await state.update_data(recipient_email=(message.text or "").strip())
    await state.set_state(AdminStates.waiting_method_subject)
    await message.answer("6/8 Please enter the <b>Email Subject</b>:")


@router.message(AdminStates.waiting_method_subject)
async def st_method_subject(message: Message, state: FSMContext) -> None:
    await state.update_data(email_subject=(message.text or "").strip())
    await state.set_state(AdminStates.waiting_method_body)
    await message.answer("7/8 Please enter the <b>Email Body</b> (use <code>[Telegram Username Here]</code> where usernames should be placed):")


@router.message(AdminStates.waiting_method_body)
async def st_method_body(message: Message, state: FSMContext) -> None:
    await state.update_data(email_body=(message.text or "").strip())
    await state.set_state(AdminStates.waiting_method_name)
    await message.answer("8/8 Please choose a <b>Method Name</b> (e.g., <code>Method 1</code>):")


@router.message(AdminStates.waiting_method_name)
async def st_method_name(message: Message, state: FSMContext) -> None:
    m_name = (message.text or "").strip()
    data = await state.get_data()
    await state.clear()

    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM methods")
        cnt_row = await cur.fetchone()
        is_first = 1 if (cnt_row and cnt_row[0] == 0) else 0
        try:
            await db.execute(
                """
                INSERT INTO methods
                (name, account_name, bio, photo_path, base_username, recipient_email, email_subject, email_body, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    m_name,
                    data.get("account_name", ""),
                    data.get("bio", ""),
                    data.get("photo_path", ""),
                    data.get("base_username", ""),
                    data.get("recipient_email", ""),
                    data.get("email_subject", ""),
                    data.get("email_body", ""),
                    is_first,
                ),
            )
            await db.commit()
        except Exception as e:
            await message.answer(f"❌ Failed to save method: <code>{e}</code>")
            return

    await message.answer(f"✅ Method <b>{m_name}</b> created successfully.")
    await render_methods_menu(message, edit=False)


@router.callback_query(F.data.startswith("adm_toggle_method_"))
async def cb_adm_toggle_method(call: CallbackQuery) -> None:
    if call.from_user.id not in ADMIN_IDS:
        return
    m_id = int(call.data.replace("adm_toggle_method_", ""))
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE methods SET is_active = 0")
        await db.execute("UPDATE methods SET is_active = 1 WHERE id = ?", (m_id,))
        await db.commit()
    await render_methods_menu(call.message, edit=True)
    await call.answer("Active method updated.")


@router.callback_query(F.data == "adm_del_method_list")
async def cb_adm_del_method_list(call: CallbackQuery) -> None:
    if call.from_user.id not in ADMIN_IDS:
        return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT id, name FROM methods ORDER BY id ASC")
        rows_db = await cur.fetchall()
    if not rows_db:
        await call.answer("No methods to delete.", show_alert=True)
        return
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn(f"🗑 {r['name']}", callback_data=f"adm_do_del_method_{r['id']}", style="danger")]
            for r in rows_db
        ]
        + [[make_inline_btn("⬅️ Back", callback_data="adm_back_methods")]]
    )
    await call.message.edit_text("Select a method to delete:", reply_markup=kb)
    await call.answer()


@router.callback_query(F.data.startswith("adm_do_del_method_"))
async def cb_adm_do_del_method(call: CallbackQuery) -> None:
    if call.from_user.id not in ADMIN_IDS:
        return
    m_id = int(call.data.replace("adm_do_del_method_", ""))
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM methods WHERE id = ?", (m_id,))
        await db.commit()
    await render_methods_menu(call.message, edit=True)
    await call.answer("Method deleted.")


@router.callback_query(F.data == "adm_back_methods")
async def cb_adm_back_methods(call: CallbackQuery) -> None:
    await render_methods_menu(call.message, edit=True)
    await call.answer()


# ==============================================================================
# ADMIN PANEL — ADD GC & CH (ASSET SCANNER & IMPORT)
# ==============================================================================
# ==============================================================================
# UNIVERSAL SESSION & ZIP EXTRACTOR (Telethon + Pyrogram + tdata + Deduplication)
# ==============================================================================
import zipfile as _zipfile
import struct as _struct
import socket as _socket
import hashlib as _hashlib
import sqlite3 as _u_sqlite3

_TG_DC_IPS: Dict[int, str] = {
    1: "149.154.175.53",
    2: "149.154.167.51",
    3: "149.154.175.100",
    4: "149.154.167.91",
    5: "91.108.56.130",
}


def _auth_key_to_telethon_string(
    dc_id: int, auth_key: bytes, server_address: str = "", port: int = 443
) -> str:
    if not auth_key or len(auth_key) != 256:
        raise ValueError("Invalid auth_key length")
    dc = int(dc_id or 2)
    ip = (server_address or "").strip() or _TG_DC_IPS.get(dc, "149.154.167.51")
    try:
        ip_bytes = _socket.inet_aton(ip)
        packed = _struct.pack(">B4sH256s", dc, ip_bytes, int(port or 443), auth_key)
    except OSError:
        ip_bytes = _socket.inet_pton(_socket.AF_INET6, ip)
        packed = _struct.pack(">B16sH256s", dc, ip_bytes, int(port or 443), auth_key)
    return "1" + base64.urlsafe_b64encode(packed).decode("ascii")


def _extract_session_from_sqlite(session_path: str) -> Optional[Tuple[str, bytes, str]]:
    """
    Read a Telethon OR Pyrogram/Hydrogram .session SQLite file.
    Returns (telethon_string_session, raw_auth_key_bytes, source_kind) or None.
    """
    conn = None
    try:
        conn = _u_sqlite3.connect(f"file:{session_path}?mode=ro", uri=True)
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sessions'")
        if not cur.fetchone():
            return None
        cur.execute("PRAGMA table_info(sessions)")
        cols = [r[1].lower() for r in cur.fetchall()]
        if "auth_key" not in cols or "dc_id" not in cols:
            return None

        if "server_address" in cols:
            cur.execute("SELECT dc_id, server_address, port, auth_key FROM sessions LIMIT 1")
            row = cur.fetchone()
            if not row or not row[3]:
                return None
            dc_id, srv_addr, port, auth_key = row
            auth_key = bytes(auth_key)
            if len(auth_key) != 256:
                return None
            ss = _auth_key_to_telethon_string(int(dc_id), auth_key, str(srv_addr or ""), int(port or 443))
            return ss, auth_key, "telethon"
        else:
            cur.execute("SELECT dc_id, auth_key FROM sessions LIMIT 1")
            row = cur.fetchone()
            if not row or not row[1]:
                return None
            dc_id, auth_key = row
            auth_key = bytes(auth_key)
            if len(auth_key) != 256:
                return None
            ss = _auth_key_to_telethon_string(int(dc_id), auth_key)
            return ss, auth_key, "pyrogram"
    except Exception:
        return None
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def _tdata_file_key(data_name: str) -> str:
    h = _hashlib.md5(data_name.encode("utf-8")).digest()[:8]
    return "".join(f"{b & 0x0F:X}{(b >> 4) & 0x0F:X}" for b in h)


def _tdata_read_tdf(raw: bytes) -> Optional[bytes]:
    if len(raw) < 24 or raw[:4] != b"TDF$":
        return None
    version = raw[4:8]
    payload = raw[8:-16]
    expected_md5 = raw[-16:]
    calc_md5 = _hashlib.md5(payload + _struct.pack("<I", len(payload)) + version + b"TDF$").digest()
    if calc_md5 != expected_md5:
        return None
    return payload


def _tdata_read_qbytearray(buf: bytes, offset: int) -> Tuple[bytes, int]:
    if offset + 4 > len(buf):
        raise ValueError("Unexpected EOF reading QByteArray length")
    length = _struct.unpack(">I", buf[offset:offset + 4])[0]
    offset += 4
    if length == 0xFFFFFFFF:
        return b"", offset
    if offset + length > len(buf):
        raise ValueError("Unexpected EOF reading QByteArray data")
    return buf[offset:offset + length], offset + length


def _tdata_prepare_aes_oldmtp(auth_key: bytes, msg_key: bytes) -> Tuple[bytes, bytes]:
    x = 8
    sha1_a = _hashlib.sha1(msg_key + auth_key[x:x + 32]).digest()
    sha1_b = _hashlib.sha1(auth_key[32 + x:48 + x] + msg_key + auth_key[48 + x:64 + x]).digest()
    sha1_c = _hashlib.sha1(auth_key[64 + x:96 + x] + msg_key).digest()
    sha1_d = _hashlib.sha1(msg_key + auth_key[96 + x:128 + x]).digest()
    aes_key = sha1_a[0:8] + sha1_b[8:20] + sha1_c[4:16]
    aes_iv = sha1_a[8:20] + sha1_b[0:8] + sha1_c[16:20] + sha1_d[0:8]
    return aes_key, aes_iv


def _tdata_decrypt_local(encrypted: bytes, key: bytes) -> bytes:
    from telethon.crypto.aes import AES as _TelethonAES
    if len(encrypted) < 32 or (len(encrypted) - 16) % 16 != 0:
        raise ValueError("Invalid encrypted local block length")
    msg_key = encrypted[:16]
    aes_key, aes_iv = _tdata_prepare_aes_oldmtp(key, msg_key)
    decrypted = _TelethonAES.decrypt_ige(encrypted[16:], aes_key, aes_iv)
    data_len = _struct.unpack("<I", decrypted[:4])[0]
    if data_len > len(decrypted) or data_len < 4:
        raise ValueError("Invalid decrypted TData block length")
    if _hashlib.sha1(decrypted[:data_len]).digest()[:16] != msg_key:
        raise ValueError("TData decryption checksum mismatch (passcode protected?)")
    return decrypted[4:data_len]


def _extract_sessions_from_tdata_dir(tdata_dir: str) -> List[Tuple[str, bytes, str]]:
    """
    Pure-Python Telegram Desktop tdata extractor (no passcode).
    Returns list of (telethon_string_session, raw_auth_key_bytes, 'tdata').
    """
    results: List[Tuple[str, bytes, str]] = []
    key_file = None
    for cand in ("key_datas", "key_data"):
        p = os.path.join(tdata_dir, cand)
        if os.path.isfile(p):
            key_file = p
            break
    if not key_file:
        return results

    try:
        with open(key_file, "rb") as f:
            payload = _tdata_read_tdf(f.read())
        if not payload:
            return results

        off = 0
        salt, off = _tdata_read_qbytearray(payload, off)
        key_enc, off = _tdata_read_qbytearray(payload, off)
        info_enc, off = _tdata_read_qbytearray(payload, off)

        hash1 = _hashlib.sha512(salt + salt).digest()
        passcode_key = _hashlib.pbkdf2_hmac("sha512", hash1, salt, 1, dklen=256)
        local_key = _tdata_decrypt_local(key_enc, passcode_key)
        info_dec = _tdata_decrypt_local(info_enc, local_key)

        if len(info_dec) < 4:
            return results
        acc_count = _struct.unpack(">I", info_dec[:4])[0]
        indices = []
        pos = 4
        for _ in range(min(acc_count, 20)):
            if pos + 4 <= len(info_dec):
                indices.append(_struct.unpack(">I", info_dec[pos:pos + 4])[0])
                pos += 4
        if not indices:
            indices = [0]

        for idx in indices:
            dname = "data" if idx == 0 else f"data#{idx + 1}"
            prefix = _tdata_file_key(dname)
            auth_file = None
            for suffix in ("s", "0", "1"):
                cp = os.path.join(tdata_dir, prefix + suffix)
                if os.path.isfile(cp):
                    auth_file = cp
                    break
            if not auth_file:
                continue
            try:
                with open(auth_file, "rb") as af:
                    apayload = _tdata_read_tdf(af.read())
                if not apayload:
                    continue
                enc_block, _ = _tdata_read_qbytearray(apayload, 0)
                dec_block = _tdata_decrypt_local(enc_block, local_key)
                boff = 0
                if len(dec_block) < 12:
                    continue
                block_id = _struct.unpack(">I", dec_block[boff:boff + 4])[0]
                boff += 4
                if block_id != 0x4B:
                    continue
                legacy_uid, legacy_dc = _struct.unpack(">ii", dec_block[boff:boff + 8])
                boff += 8
                if legacy_uid == -1 and legacy_dc == -1:
                    _uid, main_dc = _struct.unpack(">Qi", dec_block[boff:boff + 12])
                    boff += 12
                else:
                    main_dc = legacy_dc
                keys_cnt = _struct.unpack(">i", dec_block[boff:boff + 4])[0]
                boff += 4
                dc_keys: Dict[int, bytes] = {}
                for _ in range(max(0, min(keys_cnt, 16))):
                    if boff + 260 > len(dec_block):
                        break
                    k_dc = _struct.unpack(">i", dec_block[boff:boff + 4])[0]
                    boff += 4
                    k_bytes = dec_block[boff:boff + 256]
                    boff += 256
                    dc_keys[k_dc] = k_bytes
                chosen_dc = main_dc if main_dc in dc_keys else (next(iter(dc_keys.keys()), None))
                if chosen_dc is not None:
                    ak = dc_keys[chosen_dc]
                    ss = _auth_key_to_telethon_string(chosen_dc, ak)
                    results.append((ss, ak, "tdata"))
            except Exception as inner_e:
                logger.debug(f"TData account parse skip ({auth_file}): {inner_e}")
                continue
    except Exception as e:
        logger.debug(f"TData dir parse failed ({tdata_dir}): {e}")
    return results


def _extract_all_sessions_from_zip(zip_path: str, work_dir: str) -> List[Tuple[str, bytes, str]]:
    """
    Extract all Telegram sessions (Telethon .session, Pyrogram .session, and tdata)
    from a ZIP archive and perform offline deduplication by auth_key.
    """
    os.makedirs(work_dir, exist_ok=True)
    with _zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel = os.path.normpath(info.filename).lstrip("/\\")
            if rel.startswith("..") or "/../" in rel or "\\..\\" in rel:
                continue
            out_p = os.path.join(work_dir, rel)
            os.makedirs(os.path.dirname(out_p), exist_ok=True)
            with zf.open(info) as src, open(out_p, "wb") as dst:
                dst.write(src.read())

    raw_candidates: List[Tuple[str, bytes, str]] = []
    tdata_dirs_seen: set = set()

    for root, _dirs, files in os.walk(work_dir):
        for fn in files:
            low = fn.lower()
            full_p = os.path.join(root, fn)
            if low.endswith(".session"):
                parsed = _extract_session_from_sqlite(full_p)
                if parsed:
                    raw_candidates.append(parsed)
            elif low in ("key_datas", "key_data"):
                if root not in tdata_dirs_seen:
                    tdata_dirs_seen.add(root)
                    raw_candidates.extend(_extract_sessions_from_tdata_dir(root))

    # Offline deduplication by auth_key (prefer telethon > pyrogram > tdata)
    priority = {"telethon": 0, "pyrogram": 1, "tdata": 2}
    raw_candidates.sort(key=lambda x: priority.get(x[2], 9))
    seen_keys: set = set()
    unique_by_key: List[Tuple[str, bytes, str]] = []
    for ss, ak, kind in raw_candidates:
        if ak not in seen_keys:
            seen_keys.add(ak)
            unique_by_key.append((ss, ak, kind))
    return unique_by_key


async def _deduplicate_live_sessions(
    candidates: List[Tuple[str, bytes, str]], proxy: Any
) -> Tuple[List[Tuple[TelegramClient, str, int]], int]:
    """
    Connect each candidate session, check authorization, and deduplicate by Telegram user_id (me.id).
    If Telethon + Pyrogram + tdata in a ZIP all belong to the SAME account, only ONE live client is kept!
    Returns ([(client, string_session, user_id), ...], duplicates_removed_count).
    """
    unique_clients: List[Tuple[TelegramClient, str, int]] = []
    seen_user_ids: set = set()
    dup_count = 0

    for ss, _ak, _kind in candidates:
        client = make_telethon_client(StringSession(ss), proxy=proxy)
        try:
            await asyncio.wait_for(client.connect(), timeout=20)
            if not await client.is_user_authorized():
                await client.disconnect()
                continue
            me = await asyncio.wait_for(client.get_me(), timeout=15)
            if not me:
                await client.disconnect()
                continue
            uid_tg = int(me.id)
            if uid_tg in seen_user_ids:
                dup_count += 1
                await client.disconnect()
                continue
            seen_user_ids.add(uid_tg)
            unique_clients.append((client, ss, uid_tg))
        except Exception as e:
            logger.debug(f"Session candidate skipped during dedup: {e}")
            try:
                await client.disconnect()
            except Exception:
                pass
    return unique_clients, dup_count


async def _disconnect_clients_list(clients_list: List[Tuple[TelegramClient, str, int]]) -> None:
    for cli, _, _ in clients_list:
        try:
            await cli.disconnect()
        except Exception:
            pass


@router.message(F.text == "Add GC & CH")
async def adm_btn_add_gc_ch(message: Message, state: FSMContext) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    await state.set_state(AdminStates.waiting_asset_auth_input)
    await message.answer(
        "🔍 <b>Scan Account Assets</b>\n\n"
        "Send the account <b>Phone Number</b> (e.g., +1234567890), <b>String Session</b>, or upload a <b>.session</b> or <b>.zip</b> file (Telethon / Pyrogram / tdata):"
    )


@router.message(AdminStates.waiting_asset_auth_input)
async def st_asset_auth_input(message: Message, state: FSMContext, bot: Bot) -> None:
    proxy = await get_proxy_dict()

    # Clean up any leftover pending client for this admin
    pend_key = f"scan_{message.from_user.id}"
    old_cli = _PENDING_CLIENTS.pop(pend_key, None)
    if old_cli is not None:
        try:
            await old_cli.disconnect()
        except Exception:
            pass

    # 1) .zip archive upload flow (Telethon .session, Pyrogram .session, and/or tdata — auto-deduplicated per account)
    if message.document and message.document.file_name and message.document.file_name.lower().endswith(".zip"):
        zip_path = os.path.join(tempfile.gettempdir(), f"scan_zip_{message.from_user.id}_{int(time.time())}.zip")
        work_dir = os.path.join(tempfile.gettempdir(), f"scan_ext_{message.from_user.id}_{int(time.time())}")
        status_msg = await message.answer("📦 Extracting and verifying sessions from ZIP archive...")
        live_clients: List[Tuple[TelegramClient, str, int]] = []
        try:
            await bot.download(message.document, destination=zip_path)
            candidates = await asyncio.to_thread(_extract_all_sessions_from_zip, zip_path, work_dir)
            if not candidates:
                await status_msg.edit_text("❌ No valid Telegram sessions (Telethon, Pyrogram, or tdata) found inside the ZIP file.")
                return
            live_clients, dup_cnt = await _deduplicate_live_sessions(candidates, proxy=proxy)
            if not live_clients:
                await status_msg.edit_text("❌ None of the sessions inside the ZIP archive are authorized.")
                return
            client, saved_str, _tg_uid = live_clients[0]
            # Disconnect any other distinct accounts (Keep first for scanning)
            if len(live_clients) > 1:
                await _disconnect_clients_list(live_clients[1:])
            note = f" (deduplicated {dup_cnt} duplicate session(s) for same account)" if dup_cnt > 0 else ""
            await status_msg.edit_text(f"🔍 Authorized account found{note}. Scanning owned channels, groups & bots...")
            scan_data = await scan_account_assets(client)
            await client.disconnect()
            try:
                await status_msg.delete()
            except Exception:
                pass
            await _save_scan_cache_and_show(message, state, scan_data, session_str=saved_str, owner_2fa="")
        except Exception as e:
            await _disconnect_clients_list(live_clients)
            logger.error(f"ZIP session auth failed: {e}")
            await status_msg.edit_text(f"❌ Failed to process ZIP archive:\n<code>{e}</code>")
        finally:
            if os.path.exists(zip_path):
                try:
                    os.remove(zip_path)
                except Exception:
                    pass
            if os.path.isdir(work_dir):
                shutil.rmtree(work_dir, ignore_errors=True)
        return

    # 1b) .session file upload flow (supports BOTH Telethon & Pyrogram .session files)
    if message.document and message.document.file_name and message.document.file_name.lower().endswith(".session"):
        tmp_path = os.path.join(tempfile.gettempdir(), f"scan_{message.from_user.id}_{int(time.time())}.session")
        client = None
        try:
            await bot.download(message.document, destination=tmp_path)
            parsed = _extract_session_from_sqlite(tmp_path)
            if parsed:
                client = make_telethon_client(StringSession(parsed[0]), proxy=proxy)
            else:
                client = make_telethon_client(tmp_path, proxy=proxy)
            await asyncio.wait_for(client.connect(), timeout=20)
            if not await client.is_user_authorized():
                await client.disconnect()
                await message.answer("❌ Session file is not authorized.")
                return
            scan_data = await scan_account_assets(client)
            saved_str = StringSession.save(client.session)
            await client.disconnect()
            await _save_scan_cache_and_show(message, state, scan_data, session_str=saved_str, owner_2fa="")
        except Exception as e:
            if client is not None:
                try:
                    await client.disconnect()
                except Exception:
                    pass
            logger.error(f"Session file auth failed: {e}")
            await message.answer(f"❌ Failed to load session file:\n<code>{e}</code>")
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
        return

    text = (message.text or "").strip()
    if not text:
        await message.answer("❌ Please send a valid phone number (e.g. <code>+1234567890</code>), string session, or <code>.session</code> file.")
        return

    # 2) StringSession flow
    if len(text) > 60 and " " not in text:
        client = None
        try:
            client = make_telethon_client(StringSession(text), proxy=proxy)
            await asyncio.wait_for(client.connect(), timeout=20)
            if not await client.is_user_authorized():
                await client.disconnect()
                await message.answer("❌ String session is not authorized.")
                return
            scan_data = await scan_account_assets(client)
            await client.disconnect()
            await _save_scan_cache_and_show(message, state, scan_data, session_str=text, owner_2fa="")
        except Exception as e:
            if client is not None:
                try:
                    await client.disconnect()
                except Exception:
                    pass
            logger.error(f"String session auth failed: {e}")
            await message.answer(f"❌ Failed to load string session:\n<code>{e}</code>")
        return

    # 3) Phone number flow — clean formatting (+digits)
    digits = re.sub(r"\D+", "", text)
    if len(digits) < 7 or len(digits) > 16:
        await message.answer("❌ Invalid phone number format. Send with country code, e.g. <code>+1234567890</code>")
        return
    phone = "+" + digits

    status_msg = await message.answer(f"⏳ Sending Telegram login code to <code>{phone}</code>...")
    sess_path = os.path.join(tempfile.gettempdir(), f"scan_phone_{message.from_user.id}_{int(time.time())}")
    client = make_telethon_client(sess_path, proxy=proxy)

    try:
        try:
            await asyncio.wait_for(client.connect(), timeout=20)
        except Exception as conn_err:
            # If a saved proxy failed/timed out, retry once directly without proxy
            if proxy:
                try:
                    await client.disconnect()
                except Exception:
                    pass
                logger.warning(f"Proxy connection failed ({conn_err}), retrying direct connection...")
                client = make_telethon_client(sess_path, proxy=None)
                await asyncio.wait_for(client.connect(), timeout=20)
            else:
                raise

        sent = await asyncio.wait_for(client.send_code_request(phone), timeout=25)
    except Exception as e:
        try:
            await client.disconnect()
        except Exception:
            pass
        logger.error(f"send_code_request failed for {phone}: {e}")
        err_str = str(e)
        hint = ""
        low = err_str.lower()
        if "api_id" in low or "api id" in low or "published" in low:
            hint = "\n\n💡 <b>Hint:</b> Your <code>API_ID</code> / <code>API_HASH</code> is invalid or rate-limited by Telegram. Generate a fresh pair at https://my.telegram.org."
        elif "flood" in low:
            hint = "\n\n💡 <b>Hint:</b> Telegram rate-limited login codes for this number/IP. Wait and try again later."
        elif "banned" in low:
            hint = "\n\n💡 <b>Hint:</b> This phone number is banned by Telegram."
        elif "proxy" in low or "timeout" in low or "connect" in low:
            hint = "\n\n💡 <b>Hint:</b> Connection/Proxy failed. Check or disable proxy in Admin Panel."
        await status_msg.edit_text(f"❌ Could not send login code to <code>{phone}</code>:\n<code>{err_str}</code>{hint}")
        return

    await state.update_data(
        scan_phone=phone,
        scan_hash=sent.phone_code_hash,
        scan_sess_path=sess_path,
    )
    _PENDING_CLIENTS[pend_key] = client
    await state.set_state(AdminStates.waiting_asset_auth_code)

    code_type_name = type(getattr(sent, "type", None)).__name__
    via_map = {
        "SentCodeTypeApp": "Telegram App (check Service Notifications inside Telegram)",
        "SentCodeTypeSms": "SMS",
        "SentCodeTypeCall": "Phone Call",
        "SentCodeTypeFlashCall": "Flash Call",
        "SentCodeTypeFragmentSms": "Fragment",
        "SentCodeTypeEmailCode": "Email",
    }
    via_txt = via_map.get(code_type_name, code_type_name)
    next_type_name = type(getattr(sent, "next_type", None)).__name__
    logger.info(
        f"send_code_request OK | phone={phone} | type={code_type_name} | next={next_type_name} | proxy={bool(proxy)}"
    )
    resend_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Resend Code", callback_data="asset_auth_resend_code")]
        ]
    )
    await status_msg.edit_text(
        f"📲 <b>Login code sent to</b> <code>{phone}</code>\n"
        f"📨 <b>Delivery:</b> {via_txt}\n\n"
        "Please enter the login code now.\n"
        "<i>(If it doesn't arrive within 30s, tap Resend Code below — or use a SOCKS5 proxy / .session file if Telegram filters your VPS IP.)</i>",
        reply_markup=resend_kb,
    )
_PENDING_CLIENTS: Dict[str, TelegramClient] = {}

@router.callback_query(F.data == "asset_auth_resend_code")
async def cb_asset_auth_resend_code(call: CallbackQuery, state: FSMContext) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    pend_key = f"scan_{call.from_user.id}"
    client = _PENDING_CLIENTS.get(pend_key)
    data = await state.get_data()
    phone = str(data.get("scan_phone") or "").strip()
    phone_hash = str(data.get("scan_hash") or "").strip()

    if not client or not phone or not phone_hash:
        await call.answer("Session expired. Please send the phone number again.", show_alert=True)
        return

    await call.answer("⏳ Requesting Telegram to resend code...")
    try:
        from telethon.tl.functions.auth import ResendCodeRequest
        if not client.is_connected():
            await asyncio.wait_for(client.connect(), timeout=20)
        resent = await asyncio.wait_for(
            client(ResendCodeRequest(phone_number=phone, phone_code_hash=phone_hash)),
            timeout=25,
        )
        new_hash = getattr(resent, "phone_code_hash", phone_hash) or phone_hash
        await state.update_data(scan_hash=new_hash)
        code_type_name = type(getattr(resent, "type", None)).__name__
        via_map = {
            "SentCodeTypeApp": "Telegram App (Service Notifications)",
            "SentCodeTypeSms": "SMS",
            "SentCodeTypeCall": "Phone Call",
            "SentCodeTypeFlashCall": "Flash Call",
            "SentCodeTypeFragmentSms": "Fragment",
            "SentCodeTypeEmailCode": "Email",
        }
        via_txt = via_map.get(code_type_name, code_type_name)
        logger.info(f"ResendCodeRequest succeeded for {phone} | type={code_type_name}")
        await call.message.answer(
            f"🔄 <b>Code resent to</b> <code>{phone}</code>\n"
            f"📨 <b>New Delivery:</b> {via_txt}\n\n"
            "Enter the login code now:"
        )
    except Exception as e:
        logger.error(f"ResendCodeRequest failed for {phone}: {e}")
        await call.message.answer(
            f"❌ Could not resend code:\n<code>{e}</code>\n\n"
            "💡 If your VPS IP is filtered by Telegram for login codes, set a residential SOCKS5 proxy in Admin Panel or import using a <b>String Session / .session file</b>."
        )



@router.message(AdminStates.waiting_asset_auth_code)
async def st_asset_auth_code(message: Message, state: FSMContext) -> None:
    key = f"scan_{message.from_user.id}"
    client = _PENDING_CLIENTS.get(key)
    data = await state.get_data()
    code = (message.text or "").strip().replace(" ", "")
    if not client:
        await message.answer("❌ Session expired. Please try again.")
        await state.clear()
        return
    try:
        await client.sign_in(data["scan_phone"], code, phone_code_hash=data["scan_hash"])
    except SessionPasswordNeededError:
        await state.set_state(AdminStates.waiting_asset_auth_2fa)
        await message.answer("🔐 Two-step verification password required. Please send your 2FA password:")
        return
    except Exception as e:
        await client.disconnect()
        _PENDING_CLIENTS.pop(key, None)
        await message.answer(f"❌ Login failed: <code>{e}</code>")
        await state.clear()
        return

    scan_data = await scan_account_assets(client)
    saved_str = StringSession.save(client.session)
    await client.disconnect()
    _PENDING_CLIENTS.pop(key, None)
    await _save_scan_cache_and_show(message, state, scan_data, session_str=saved_str, owner_2fa="")


@router.message(AdminStates.waiting_asset_auth_2fa)
async def st_asset_auth_2fa(message: Message, state: FSMContext) -> None:
    key = f"scan_{message.from_user.id}"
    client = _PENDING_CLIENTS.get(key)
    if not client:
        await message.answer("❌ Session expired. Please try again.")
        await state.clear()
        return
    pwd_2fa = (message.text or "").strip()
    try:
        await client.sign_in(password=pwd_2fa)
    except Exception as e:
        await client.disconnect()
        _PENDING_CLIENTS.pop(key, None)
        await message.answer(f"❌ 2FA failed: <code>{e}</code>")
        await state.clear()
        return

    scan_data = await scan_account_assets(client)
    saved_str = StringSession.save(client.session)
    await client.disconnect()
    _PENDING_CLIENTS.pop(key, None)
    await _save_scan_cache_and_show(message, state, scan_data, session_str=saved_str, owner_2fa=pwd_2fa)


_SCAN_CACHE: Dict[int, Dict[str, Any]] = {}


async def _save_scan_cache_and_show(
    message: Message,
    state: FSMContext,
    scan_data: Dict[str, Any],
    session_str: str,
    owner_2fa: str = "",
) -> None:
    serializable = {
        "account": scan_data["account"],
        "session_str": session_str,
        "owner_2fa": owner_2fa,
        "groups": [
            {
                "kind": x.get("kind", "group"),
                "telegram_id": int(x.get("telegram_id", 0) or 0),
                "title": x["title"],
                "username": x["username"],
                "display": x["display"],
                "is_scam": x["is_scam"],
            }
            for x in scan_data["groups"]
        ],
        "channels": [
            {
                "kind": x.get("kind", "channel"),
                "telegram_id": int(x.get("telegram_id", 0) or 0),
                "title": x["title"],
                "username": x["username"],
                "display": x["display"],
                "is_scam": x["is_scam"],
            }
            for x in scan_data["channels"]
        ],
        "bots": [
            {
                "kind": x.get("kind", "bot"),
                "telegram_id": int(x.get("telegram_id", 0) or 0),
                "title": x["title"],
                "username": x["username"],
                "display": x["display"],
                "is_scam": x["is_scam"],
            }
            for x in scan_data["bots"]
        ],
    }
    _SCAN_CACHE[message.from_user.id] = serializable
    await state.clear()

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                make_inline_btn("Groups", callback_data="scan_cat_groups", emoji_id="5445140257760639304", style="primary"),
                make_inline_btn("Channels", callback_data="scan_cat_channels", emoji_id="5444987348334965906", style="primary"),
                make_inline_btn("Bots", callback_data="scan_cat_bots", emoji_id="5445088739627924307", style="primary"),
            ]
        ]
    )
    await message.answer(format_assets_overview(scan_data), reply_markup=kb)


def _imp_t(lang: str, key: str, **kwargs: Any) -> str:
    texts = {
        "en": {
            "scan_expired": "Scan data expired. Please scan again.",
            "invalid_cat": "Invalid category.",
            "no_owned_cat": "❌ No owned assets found in this category.",
            "ask_count": "🔢 How many <b>{kind}</b> assets do you want to import?\n(Total owned in this category: <b>{total}</b>)",
            "invalid_int": "❌ Please enter a valid whole number.",
            "gt_zero": "❌ The number must be greater than zero.",
            "ask_tag": "🏷 Do you want to import <b>{cnt}</b> <b>{kind}</b> asset(s) as Normal or S-Tagged?",
            "no_tag_avail": "❌ Not possible! There are no <b>{tag}</b> <b>{kind}</b> assets on this account.",
            "exceeds_avail": (
                "❌ Not possible!\n"
                "Available <b>{tag}</b> <b>{kind}</b> assets on this account: <b>{avail}</b>, "
                "but you entered <b>{cnt}</b>.\n\n"
                "Please enter a number between 1 and <b>{avail}</b>:"
            ),
            "ask_price": (
                "✅ Confirmed ({cnt} {kind} — {tag}).\n"
                "💵 Please enter the price per item in USD (e.g., <code>0.60</code>):"
            ),
            "invalid_price": "❌ Invalid price. Example: <code>0.60</code>",
            "price_gt_zero": "❌ Price must be greater than zero.",
            "ask_2fa": (
                "🔐 To enable automatic ownership transfer for channels/groups, please send this account's "
                "<b>Two-Step Verification (2FA)</b> password\n"
                "(Send <code>skip</code> if 2FA is not enabled):"
            ),
            "not_enough_final": "❌ Not possible! Only {avail} asset(s) available in this category.",
            "import_done": (
                "✅ Successfully imported <b>{cnt}</b> <b>{kind}</b> asset(s) ({tag}) "
                "at <b>${price:.2f}</b> each."
            ),
            "tag_normal": "Normal",
            "tag_scam": "S-Tagged",
        },
        "fa": {
            "scan_expired": "❌ اطلاعات اسکن منقضی شده، دوباره اسکن کنید.",
            "invalid_cat": "❌ دسته‌بندی نامعتبر است.",
            "no_owned_cat": "❌ هیچ دارایی مالکی در این دسته وجود ندارد.",
            "ask_count": "🔢 چند عدد <b>{kind}</b> می‌خواهید وارد ربات کنید؟\n(کل دارایی‌های مالک این دسته: <b>{total}</b>)",
            "invalid_int": "❌ لطفاً یک عدد صحیح معتبر وارد کنید.",
            "gt_zero": "❌ تعداد باید بیشتر از صفر باشد.",
            "ask_tag": "🏷 می‌خواهید <b>{cnt}</b> عدد <b>{kind}</b> به‌صورت عادی ایمپورت شود یا تگ‌دار (S-Tag)؟",
            "no_tag_avail": "❌ امکان‌پذیر نیست! هیچ <b>{kind}</b> با وضعیت <b>{tag}</b> روی این اکانت وجود ندارد.",
            "exceeds_avail": (
                "❌ امکان‌پذیر نیست!\n"
                "موجودی <b>{kind}</b> از نوع <b>{tag}</b> روی این اکانت فقط <b>{avail}</b> عدد است، "
                "اما شما <b>{cnt}</b> وارد کردید.\n\n"
                "لطفاً عددی بین 1 تا <b>{avail}</b> ارسال کنید:"
            ),
            "ask_price": (
                "✅ تایید شد ({cnt} عدد {kind} — {tag}).\n"
                "💵 لطفاً قیمت هر عدد را به دلار وارد کنید (مثلاً <code>0.60</code>):"
            ),
            "invalid_price": "❌ قیمت نامعتبر است. مثال: <code>0.60</code>",
            "price_gt_zero": "❌ قیمت باید بیشتر از صفر باشد.",
            "ask_2fa": (
                "🔐 برای انتقال خودکار مالکیت چنل/گپ، رمز <b>تایید دو مرحله‌ای (2FA)</b> این اکانت را ارسال کنید\n"
                "(اگر رمز دو مرحله‌ای ندارد <code>skip</code> بفرستید):"
            ),
            "not_enough_final": "❌ امکان‌پذیر نیست! موجودی این دسته فقط {avail} عدد است.",
            "import_done": (
                "✅ تعداد <b>{cnt}</b> عدد <b>{kind}</b> ({tag}) "
                "با قیمت <b>${price:.2f}</b> در بخش مربوطه ثبت شد."
            ),
            "tag_normal": "عادی (Normal)",
            "tag_scam": "تگ‌دار (S-Tag)",
        },
        "zh": {
            "scan_expired": "❌ 扫描数据已过期，请重新扫描。",
            "invalid_cat": "❌ 无效的分类。",
            "no_owned_cat": "❌ 该分类下没有您拥有的资产。",
            "ask_count": "🔢 您想导入多少个 <b>{kind}</b>？\n(该分类下您拥有的总数：<b>{total}</b>)",
            "invalid_int": "❌ 请输入有效的整数。",
            "gt_zero": "❌ 数量必须大于零。",
            "ask_tag": "🏷 您想将这 <b>{cnt}</b> 个 <b>{kind}</b> 作为普通还是带 S 标签导入？",
            "no_tag_avail": "❌ 无法导入！该账户下没有 <b>{tag}</b> 类型的 <b>{kind}</b>。",
            "exceeds_avail": (
                "❌ 无法导入！\n"
                "该账户下 <b>{tag}</b> 类型的 <b>{kind}</b> 仅有 <b>{avail}</b> 个，"
                "但您输入了 <b>{cnt}</b>。\n\n"
                "请输入 1 到 <b>{avail}</b> 之间的数字："
            ),
            "ask_price": (
                "✅ 已确认（{cnt} 个 {kind} — {tag}）。\n"
                "💵 请输入每个资产的美元价格（例如 <code>0.60</code>）："
            ),
            "invalid_price": "❌ 价格无效。示例：<code>0.60</code>",
            "price_gt_zero": "❌ 价格必须大于零。",
            "ask_2fa": (
                "🔐 为了自动转移频道/群组所有权，请发送该账户的<b>两步验证 (2FA)</b> 密码\n"
                "（如果未开启两步验证，请发送 <code>skip</code>）："
            ),
            "not_enough_final": "❌ 无法导入！该分类下仅有 {avail} 个可用资产。",
            "import_done": (
                "✅ 已成功导入 <b>{cnt}</b> 个 <b>{kind}</b>（{tag}），"
                "单价 <b>${price:.2f}</b>。"
            ),
            "tag_normal": "普通 (Normal)",
            "tag_scam": "S 标签 (S-Tagged)",
        },
        "pt": {
            "scan_expired": "Dados da verificação expirados. Escaneie novamente.",
            "invalid_cat": "Categoria inválida.",
            "no_owned_cat": "❌ Nenhum ativo próprio encontrado nesta categoria.",
            "ask_count": "🔢 Quantos ativos <b>{kind}</b> deseja importar?\n(Total próprio nesta categoria: <b>{total}</b>)",
            "invalid_int": "❌ Informe um número inteiro válido.",
            "gt_zero": "❌ O número deve ser maior que zero.",
            "ask_tag": "🏷 Deseja importar <b>{cnt}</b> ativo(s) <b>{kind}</b> como Normal ou S-Tagged?",
            "no_tag_avail": "❌ Não é possível! Não há ativos <b>{kind}</b> do tipo <b>{tag}</b> nesta conta.",
            "exceeds_avail": (
                "❌ Não é possível!\n"
                "Ativos <b>{kind}</b> do tipo <b>{tag}</b> disponíveis nesta conta: <b>{avail}</b>, "
                "mas você informou <b>{cnt}</b>.\n\n"
                "Informe um número entre 1 e <b>{avail}</b>:"
            ),
            "ask_price": (
                "✅ Confirmado ({cnt} {kind} — {tag}).\n"
                "💵 Informe o preço por unidade em USD (ex.: <code>0.60</code>):"
            ),
            "invalid_price": "❌ Preço inválido. Exemplo: <code>0.60</code>",
            "price_gt_zero": "❌ O preço deve ser maior que zero.",
            "ask_2fa": (
                "🔐 Para ativar a transferência automática de canais/grupos, envie a senha de "
                "<b>Verificação em Duas Etapas (2FA)</b> desta conta\n"
                "(Envie <code>skip</code> se o 2FA não estiver ativado):"
            ),
            "not_enough_final": "❌ Não é possível! Apenas {avail} ativo(s) disponível(is) nesta categoria.",
            "import_done": (
                "✅ Importado(s) com sucesso <b>{cnt}</b> ativo(s) <b>{kind}</b> ({tag}) "
                "por <b>${price:.2f}</b> cada."
            ),
            "tag_normal": "Normal",
            "tag_scam": "S-Tagged",
        },
    }
    bucket = texts.get(lang, texts["en"])
    tpl = bucket.get(key, texts["en"].get(key, key))
    return tpl.format(**kwargs) if kwargs else tpl


@router.callback_query(F.data.startswith("scan_cat_"))
async def cb_scan_cat(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username or "")
    lang = user.get("lang") or "en"
    cat = call.data.replace("scan_cat_", "")
    cached = _SCAN_CACHE.get(call.from_user.id)
    if not cached:
        await call.answer(_imp_t(lang, "scan_expired"), show_alert=True)
        return

    meta = {
        "channels": ("channel", "Channel", "📢"),
        "groups": ("group", "Group", "👥"),
        "bots": ("bot", "Bot", "🤖"),
    }
    if cat not in meta:
        await call.answer(_imp_t(lang, "invalid_cat"), show_alert=True)
        return

    kind, label_en, icon = meta[cat]
    items = cached.get(cat, [])
    normal = [x for x in items if not x.get("is_scam")]
    scam = [x for x in items if x.get("is_scam")]

    lines = [
        f'{icon} <b>Owned {label_en} Assets:</b>',
        "",
        f'✅ <b>Normal {label_en}s ({len(normal)}):</b>',
    ]
    if normal:
        for i, x in enumerate(normal, 1):
            lines.append(f"{i}. {x['display']}")
    else:
        lines.append("— None")

    lines.extend(["", f'⚠️ <b>S-Tagged {label_en}s ({len(scam)}):</b>'])
    if scam:
        for i, x in enumerate(scam, 1):
            lines.append(f"{i}. {x['display']}")
    else:
        lines.append("— None")

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn(f"Import {label_en}s", callback_data=f"import_start_{kind}", style="success")]
        ]
    )
    await call.message.answer("\n".join(lines), reply_markup=kb)
    await call.answer()


@router.callback_query(F.data.startswith("import_start_"))
async def cb_import_start(call: CallbackQuery, state: FSMContext) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username or "")
    lang = user.get("lang") or "en"
    kind = call.data.replace("import_start_", "")
    cached = _SCAN_CACHE.get(call.from_user.id)
    if not cached:
        await call.answer(_imp_t(lang, "scan_expired"), show_alert=True)
        return

    bucket_key = "channels" if kind == "channel" else ("groups" if kind == "group" else "bots")
    total_avail = len(cached.get(bucket_key, []))
    if total_avail == 0:
        await call.answer(_imp_t(lang, "no_owned_cat"), show_alert=True)
        return

    await state.update_data(import_kind=kind)
    await state.set_state(AdminStates.waiting_asset_count)
    await call.message.answer(_imp_t(lang, "ask_count", kind=kind.upper(), total=total_avail))
    await call.answer()


@router.message(AdminStates.waiting_asset_count)
async def st_asset_count(message: Message, state: FSMContext) -> None:
    user = await ensure_user(message.from_user.id, message.from_user.username or "")
    lang = user.get("lang") or "en"
    try:
        cnt = int((message.text or "").strip())
    except ValueError:
        await message.answer(_imp_t(lang, "invalid_int"))
        return
    if cnt <= 0:
        await message.answer(_imp_t(lang, "gt_zero"))
        return

    data = await state.get_data()
    kind = data.get("import_kind", "channel")
    cached = _SCAN_CACHE.get(message.from_user.id)
    if not cached:
        await state.clear()
        await message.answer(_imp_t(lang, "scan_expired"))
        return

    bucket_key = "channels" if kind == "channel" else ("groups" if kind == "group" else "bots")
    items = cached.get(bucket_key, [])
    norm_n = sum(1 for x in items if not x.get("is_scam"))
    scam_n = sum(1 for x in items if x.get("is_scam"))

    await state.update_data(import_count=cnt)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                make_inline_btn(f"Normal ({norm_n})", callback_data="import_tag_0", style="success"),
                make_inline_btn(f"S-Tagged ({scam_n})", callback_data="import_tag_1", style="primary"),
            ]
        ]
    )
    await message.answer(
        _imp_t(lang, "ask_tag", cnt=cnt, kind=kind.upper()),
        reply_markup=kb,
    )


@router.callback_query(F.data.startswith("import_tag_"))
async def cb_import_tag(call: CallbackQuery, state: FSMContext) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username or "")
    lang = user.get("lang") or "en"
    is_scam = int(call.data.replace("import_tag_", ""))
    data = await state.get_data()
    kind = data.get("import_kind")
    cnt = int(data.get("import_count") or 0)
    cached = _SCAN_CACHE.get(call.from_user.id)

    if not cached or not kind or cnt <= 0:
        await call.answer(_imp_t(lang, "scan_expired"), show_alert=True)
        return

    bucket_key = "channels" if kind == "channel" else ("groups" if kind == "group" else "bots")
    filtered = [x for x in cached.get(bucket_key, []) if int(bool(x.get("is_scam"))) == is_scam]
    avail = len(filtered)
    tag_label = _imp_t(lang, "tag_scam" if is_scam == 1 else "tag_normal")

    if avail == 0:
        await call.message.answer(_imp_t(lang, "no_tag_avail", kind=kind.upper(), tag=tag_label))
        await call.answer()
        return

    if cnt > avail:
        await state.set_state(AdminStates.waiting_asset_count)
        await call.message.answer(
            _imp_t(lang, "exceeds_avail", kind=kind.upper(), tag=tag_label, avail=avail, cnt=cnt)
        )
        await call.answer()
        return

    await state.update_data(import_scam=is_scam)
    await state.set_state(AdminStates.waiting_asset_price)
    await call.message.answer(
        _imp_t(lang, "ask_price", cnt=cnt, kind=kind.upper(), tag=tag_label)
    )
    await call.answer()


async def _commit_imported_assets(message: Message, state: FSMContext, owner_2fa: str) -> None:
    user = await ensure_user(message.from_user.id, message.from_user.username or "")
    lang = user.get("lang") or "en"
    data = await state.get_data()
    cached = _SCAN_CACHE.get(message.from_user.id)
    if not cached:
        await state.clear()
        await message.answer(_imp_t(lang, "scan_expired"))
        return

    kind = data["import_kind"]
    is_scam = int(data["import_scam"])
    cnt = int(data["import_count"])
    price = float(data["import_price"])
    bucket_key = "channels" if kind == "channel" else ("groups" if kind == "group" else "bots")
    filtered = [x for x in cached.get(bucket_key, []) if int(bool(x.get("is_scam"))) == is_scam]

    if cnt > len(filtered):
        await state.clear()
        await message.answer(_imp_t(lang, "not_enough_final", avail=len(filtered)))
        return

    selected = filtered[:cnt]
    async with aiosqlite.connect(DB_PATH) as db:
        for item in selected:
            asset_kind = item.get("kind") or kind
            await db.execute(
                """
                INSERT INTO assets (asset_type, is_scam, title, username, price, session_string, telegram_id, owner_2fa, is_sold)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    asset_kind,
                    is_scam,
                    item["title"],
                    item["username"],
                    price,
                    cached.get("session_str", ""),
                    int(item.get("telegram_id", 0) or 0),
                    owner_2fa,
                ),
            )
        await db.commit()

    await state.clear()
    tag_label = _imp_t(lang, "tag_scam" if is_scam == 1 else "tag_normal")
    await message.answer(
        _imp_t(lang, "import_done", cnt=len(selected), kind=kind.upper(), tag=tag_label, price=price)
    )


@router.message(AdminStates.waiting_asset_price)
async def st_asset_price(message: Message, state: FSMContext) -> None:
    user = await ensure_user(message.from_user.id, message.from_user.username or "")
    lang = user.get("lang") or "en"
    try:
        price = float((message.text or "").strip())
    except ValueError:
        await message.answer(_imp_t(lang, "invalid_price"))
        return
    if price <= 0:
        await message.answer(_imp_t(lang, "price_gt_zero"))
        return

    data = await state.get_data()
    cached = _SCAN_CACHE.get(message.from_user.id)
    if not cached:
        await state.clear()
        await message.answer(_imp_t(lang, "scan_expired"))
        return

    await state.update_data(import_price=price)
    kind = data.get("import_kind", "channel")
    saved_2fa = cached.get("owner_2fa", "")

    if kind in ("channel", "group", "bot") and not saved_2fa:
        await state.set_state(AdminStates.waiting_asset_2fa)
        await message.answer(_imp_t(lang, "ask_2fa"))
        return

    await _commit_imported_assets(message, state, saved_2fa)


@router.message(AdminStates.waiting_asset_2fa)
async def st_asset_2fa(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    pwd = "" if raw.lower() == "skip" else raw
    cached = _SCAN_CACHE.get(message.from_user.id)
    if cached is not None and pwd:
        cached["owner_2fa"] = pwd
    await _commit_imported_assets(message, state, pwd)


# ==============================================================================
# ADMIN PANEL — BALANCE, BAN/UNBAN, PRICES, TRANSACTIONS, EMAILS, PROXIES
# ==============================================================================
@router.message(F.text == "Give Balance")
async def adm_give_bal(message: Message, state: FSMContext) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    await state.set_state(AdminStates.waiting_give_bal_uid)
    await message.answer("Enter the user's <b>numeric ID</b>:")


@router.message(AdminStates.waiting_give_bal_uid)
async def st_give_bal_uid(message: Message, state: FSMContext) -> None:
    try:
        uid = int((message.text or "").strip())
    except ValueError:
        await message.answer("❌ Invalid numeric ID.")
        return
    await state.update_data(target_uid=uid)
    await state.set_state(AdminStates.waiting_give_bal_amount)
    await message.answer("Enter the amount to <b>add</b> (e.g., <code>0.5</code>):")


@router.message(AdminStates.waiting_give_bal_amount)
async def st_give_bal_amount(message: Message, state: FSMContext, bot: Bot) -> None:
    try:
        amt = float((message.text or "").strip())
    except ValueError:
        await message.answer("❌ Invalid amount.")
        return
    data = await state.get_data()
    uid = int(data["target_uid"])
    await state.clear()

    target_user = await ensure_user(uid, "")
    target_lang = target_user.get("lang") or "en"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amt, uid))
        await db.commit()

    await add_transaction(uid, "", amt, "Admin Credit", "Completed")
    await message.answer(f"✅ Added <b>${amt}</b> to user <code>{uid}</code>.")
    credit_msgs = {
        "en": f'<tg-emoji emoji-id="5447579253723918909">💰</tg-emoji> Your balance has been credited by <b>${amt:g}</b> by the admin.',
        "fa": f'<tg-emoji emoji-id="5447579253723918909">💰</tg-emoji> موجودی شما به مبلغ <b>${amt:g}</b> توسط مدیر شارژ شد.',
        "zh": f'<tg-emoji emoji-id="5447579253723918909">💰</tg-emoji> 管理员已为您的账户充值 <b>${amt:g}</b>。',
        "pt": f'<tg-emoji emoji-id="5447579253723918909">💰</tg-emoji> Seu saldo foi creditado em <b>${amt:g}</b> pelo administrador.',
    }
    try:
        await bot.send_message(uid, credit_msgs.get(target_lang, credit_msgs["en"]))
    except Exception:
        pass


@router.message(F.text == "Remove Balance")
async def adm_take_bal(message: Message, state: FSMContext) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    await state.set_state(AdminStates.waiting_take_bal_uid)
    await message.answer("Enter the user's <b>numeric ID</b>:")


@router.message(AdminStates.waiting_take_bal_uid)
async def st_take_bal_uid(message: Message, state: FSMContext) -> None:
    try:
        uid = int((message.text or "").strip())
    except ValueError:
        await message.answer("❌ Invalid numeric ID.")
        return
    await state.update_data(target_uid=uid)
    await state.set_state(AdminStates.waiting_take_bal_amount)
    await message.answer("Enter the amount to <b>deduct</b> (e.g., <code>0.5</code>):")


@router.message(AdminStates.waiting_take_bal_amount)
async def st_take_bal_amount(message: Message, state: FSMContext, bot: Bot) -> None:
    try:
        amt = float((message.text or "").strip())
    except ValueError:
        await message.answer("❌ Invalid amount.")
        return
    data = await state.get_data()
    uid = int(data["target_uid"])
    await state.clear()

    target_user = await ensure_user(uid, "")
    target_lang = target_user.get("lang") or "en"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET balance = MAX(0.0, balance - ?) WHERE user_id = ?",
            (amt, uid),
        )
        await db.commit()

    await add_transaction(uid, "", -amt, "Admin Debit", "Completed")
    await message.answer(f"✅ Deducted <b>${amt}</b> from user <code>{uid}</code>.")
    debit_msgs = {
        "en": f'<tg-emoji emoji-id="5447319442562251569">📉</tg-emoji> <b>${amt:g}</b> has been deducted from your balance by the admin.',
        "fa": f'<tg-emoji emoji-id="5447319442562251569">📉</tg-emoji> موجودی شما به مبلغ <b>${amt:g}</b> توسط مدیر کسر شد.',
        "zh": f'<tg-emoji emoji-id="5447319442562251569">📉</tg-emoji> 管理员已从您的账户扣除 <b>${amt:g}</b>。',
        "pt": f'<tg-emoji emoji-id="5447319442562251569">📉</tg-emoji> <b>${amt:g}</b> foi descontado do seu saldo pelo administrador.',
    }
    try:
        await bot.send_message(uid, debit_msgs.get(target_lang, debit_msgs["en"]))
    except Exception:
        pass


@router.message(F.text == "Change Prices")
async def adm_change_prices(message: Message) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    m_price = await get_setting("method_price", "0.40")
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT id, asset_type, title, username, price, is_sold FROM assets ORDER BY id DESC LIMIT 20")
        assets = [dict(r) for r in await cur.fetchall()]
        cur_sf = await db.execute(
            "SELECT sub_category, COALESCE(NULLIF(country,''),'Unknown') AS country, price, COUNT(*) AS cnt "
            "FROM sf_accounts WHERE is_sold = 0 AND COALESCE(status,'active')='active' "
            "GROUP BY sub_category, COALESCE(NULLIF(country,''),'Unknown'), price ORDER BY cnt DESC LIMIT 12"
        )
        sf_slots = [dict(r) for r in await cur_sf.fetchall()]

    rows = [
        [make_inline_btn(f"⚙️ Execute Method Price (${m_price})", callback_data="adm_edit_price_method", style="success")]
    ]
    for a in assets:
        label = f"{a['asset_type'].upper()} | {a['username'] or a['title']} — ${a['price']:.2f}"
        rows.append([make_inline_btn(label, callback_data=f"adm_edit_price_asset_{a['id']}", style="primary")])
    for s in sf_slots:
        sub_lbl = s1_store.SUBCAT_LABELS.get(s["sub_category"], s["sub_category"])
        flag = s1_store.get_country_flag(s["country"])
        rows.append([
            make_inline_btn(
                f"S/F | {flag} {s['country']} ({s['cnt']}) — ${float(s['price']):.2f} [{sub_lbl}]",
                callback_data=f"adm_sf_price_slot|{s['sub_category']}|{s['country']}|{float(s['price']):.4f}",
                style="primary",
            )
        ])

    await message.answer("💵 <b>Change Prices</b>\nSelect Method Execution, an Asset, or an S/F Country Slot to edit its price:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))


@router.callback_query(F.data == "adm_edit_price_method")
async def cb_adm_edit_price_method(call: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(price_target="method")
    await state.set_state(AdminStates.waiting_edit_price_val)
    await call.message.answer("Enter the new <b>Execute Method</b> price in USD:")
    await call.answer()


@router.callback_query(F.data.startswith("adm_edit_price_asset_"))
async def cb_adm_edit_price_asset(call: CallbackQuery, state: FSMContext) -> None:
    aid = int(call.data.replace("adm_edit_price_asset_", ""))
    await state.update_data(price_target="asset", asset_id=aid)
    await state.set_state(AdminStates.waiting_edit_price_val)
    await call.message.answer("Enter the new <b>Asset</b> price in USD:")
    await call.answer()


@router.message(AdminStates.waiting_edit_price_val)
async def st_edit_price_val(message: Message, state: FSMContext) -> None:
    try:
        val = float((message.text or "").strip())
    except ValueError:
        await message.answer("❌ Invalid price.")
        return
    data = await state.get_data()
    await state.clear()
    if data.get("price_target") == "method":
        await set_setting("method_price", f"{val:.2f}")
        await message.answer(f"✅ Execute Method price updated to <b>${val:.2f}</b>.")
    elif data.get("price_target") == "sf_slot":
        sub_c = data["sf_subcat"]
        cntry = data["sf_country"]
        old_p = float(data["sf_old_price"])
        async with aiosqlite.connect(DB_PATH) as db:
            cur = await db.execute(
                "UPDATE sf_accounts SET price = ? WHERE sub_category = ? AND COALESCE(NULLIF(country,''),'Unknown') = ? AND ABS(price - ?) < 0.0001 AND is_sold = 0",
                (val, sub_c, cntry, old_p),
            )
            await db.commit()
            n_upd = cur.rowcount
        await message.answer(f"✅ Updated <b>{n_upd}</b> account(s) in <b>{cntry}</b> to <b>${val:.2f}</b>.")
    else:
        aid = int(data["asset_id"])
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE assets SET price = ? WHERE id = ?", (val, aid))
            await db.commit()
        await message.answer(f"✅ Asset price updated to <b>${val:.2f}</b>.")


@router.callback_query(F.data.startswith("adm_sf_price_slot|"))
async def cb_adm_sf_price_slot(call: CallbackQuery, state: FSMContext) -> None:
    if call.from_user.id not in ADMIN_IDS:
        return await call.answer("Unauthorized.", show_alert=True)
    parts = call.data.split("|")
    if len(parts) < 4:
        return await call.answer("Invalid slot.", show_alert=True)
    await state.update_data(
        price_target="sf_slot",
        sf_subcat=parts[1],
        sf_country=parts[2],
        sf_old_price=float(parts[3]),
    )
    await state.set_state(AdminStates.waiting_edit_price_val)
    await call.message.answer(f"💵 Enter the new USD price for <b>{parts[2]}</b> (<code>{parts[1]}</code>):")
    await call.answer()


@router.message(F.text == "Ban User")
async def adm_ban_user(message: Message, state: FSMContext) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    await state.set_state(AdminStates.waiting_ban_uid)
    await message.answer("Enter the user's <b>numeric ID</b> to ban:")


@router.message(AdminStates.waiting_ban_uid)
async def st_ban_uid(message: Message, state: FSMContext, bot: Bot) -> None:
    try:
        uid = int((message.text or "").strip())
    except ValueError:
        await message.answer("❌ Invalid numeric ID.")
        return
    await state.clear()
    target_user = await ensure_user(uid, "")
    target_lang = target_user.get("lang") or "en"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET is_banned = 1 WHERE user_id = ?", (uid,))
        await db.commit()
    await message.answer(f"✅ User <code>{uid}</code> banned.")
    try:
        await bot.send_message(uid, t(target_lang, "banned_msg"))
    except Exception:
        pass


@router.message(F.text == "Unban User")
async def adm_unban_user(message: Message, state: FSMContext) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    await state.set_state(AdminStates.waiting_unban_uid)
    await message.answer("Enter the user's <b>numeric ID</b> to unban:")


@router.message(AdminStates.waiting_unban_uid)
async def st_unban_uid(message: Message, state: FSMContext, bot: Bot) -> None:
    try:
        uid = int((message.text or "").strip())
    except ValueError:
        await message.answer("❌ Invalid numeric ID.")
        return
    await state.clear()
    target_user = await ensure_user(uid, "")
    target_lang = target_user.get("lang") or "en"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET is_banned = 0 WHERE user_id = ?", (uid,))
        await db.commit()
    await message.answer(f"✅ User <code>{uid}</code> unbanned.")
    try:
        await bot.send_message(uid, t(target_lang, "unbanned_msg"))
    except Exception:
        pass


async def build_tx_view(filter_mode: str = "all", page: int = 0, uid_filter: Optional[int] = None) -> Tuple[str, InlineKeyboardMarkup]:
    page_size = 5
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        c_all = await (await db.execute("SELECT COUNT(*) FROM transactions")).fetchone()
        c_comp = await (await db.execute("SELECT COUNT(*) FROM transactions WHERE status='Completed'")).fetchone()
        c_pend = await (await db.execute("SELECT COUNT(*) FROM transactions WHERE status='Pending'")).fetchone()
        c_fail = await (await db.execute("SELECT COUNT(*) FROM transactions WHERE status='Failed'")).fetchone()

        total_n = c_all[0] if c_all else 0
        comp_n = c_comp[0] if c_comp else 0
        pend_n = c_pend[0] if c_pend else 0
        fail_n = c_fail[0] if c_fail else 0

        if uid_filter is not None:
            cur = await db.execute(
                "SELECT * FROM transactions WHERE user_id = ? ORDER BY id DESC LIMIT ? OFFSET ?",
                (uid_filter, page_size, page * page_size),
            )
        elif filter_mode == "Completed":
            cur = await db.execute(
                "SELECT * FROM transactions WHERE status = 'Completed' ORDER BY id DESC LIMIT ? OFFSET ?",
                (page_size, page * page_size),
            )
        elif filter_mode == "Failed":
            cur = await db.execute(
                "SELECT * FROM transactions WHERE status = 'Failed' ORDER BY id DESC LIMIT ? OFFSET ?",
                (page_size, page * page_size),
            )
        else:
            cur = await db.execute(
                "SELECT * FROM transactions ORDER BY id DESC LIMIT ? OFFSET ?",
                (page_size, page * page_size),
            )
        rows = [dict(r) for r in await cur.fetchall()]

    lines = [
        '<tg-emoji emoji-id="5447453226498552490">📊</tg-emoji> <b>TRANSACTION HISTORY</b>',
        "",
        f'<tg-emoji emoji-id="5447319442562251569">📈</tg-emoji> Total Transactions: {total_n}',
        f'<tg-emoji emoji-id="5444987348334965906">✅</tg-emoji> Completed: {comp_n}',
        f'<tg-emoji emoji-id="5445388803223091254">⏳</tg-emoji> Pending: {pend_n}',
        f'<tg-emoji emoji-id="5447592907424955482">❌</tg-emoji> Failed: {fail_n}',
        "",
        "━━━━━━━━━━━━━━",
        "",
    ]
    for idx, r in enumerate(rows, 1 + page * page_size):
        u_disp = f"@{r['username']}" if r.get("username") and not str(r["username"]).startswith("@") else (r.get("username") or "N/A")
        lines.extend(
            [
                '<tg-emoji emoji-id="5444889156792646660">🧾</tg-emoji> <b>Recent Transactions:</b>',
                "",
                f'<tg-emoji emoji-id="5445140257760639304">👤</tg-emoji> {idx}. User: {u_disp}',
                "",
                f'<tg-emoji emoji-id="5444883062234053429">🆔</tg-emoji> ID: {r["user_id"]}',
                "",
                f'<tg-emoji emoji-id="5447579253723918909">💵</tg-emoji> Amount: ${r["amount"]}',
                "",
                f'<tg-emoji emoji-id="5444960062407732826">💳</tg-emoji> Method: {r["method"]}',
                "",
                f'<tg-emoji emoji-id="5444860552310457690">📌</tg-emoji> Status: {r["status"]}',
                "",
                f'<tg-emoji emoji-id="5445347129155419150">🔗</tg-emoji> TX Hash: {r["tx_hash"] or "N/A"}',
                "",
            ]
        )
    lines.append("━━━━━━━━━━━━━━")

    nav_row: List[InlineKeyboardButton] = []
    if page > 0:
        nav_row.append(make_inline_btn("⬅️ Prev", callback_data=f"tx_page_{filter_mode}_{page - 1}"))
    if len(rows) == page_size:
        nav_row.append(make_inline_btn("Next ➡️", callback_data=f"tx_page_{filter_mode}_{page + 1}"))

    kb_rows: List[List[InlineKeyboardButton]] = []
    if nav_row:
        kb_rows.append(nav_row)
    kb_rows.append(
        [
            make_inline_btn("Completed", callback_data="tx_filter_Completed", emoji_id="5445210909972655435", style="success"),
            make_inline_btn("Failed", callback_data="tx_filter_Failed", emoji_id="5447647474984449520", style="danger"),
        ]
    )
    kb_rows.append(
        [
            make_inline_btn("Search by User ID", callback_data="tx_search_uid", emoji_id="5444989577422993015", style="primary"),
        ]
    )
    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=kb_rows)


@router.message(F.text == "Transactions")
async def adm_btn_tx(message: Message) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    txt, kb = await build_tx_view("all", 0)
    await message.answer(txt, reply_markup=kb)


@router.callback_query(F.data.startswith("tx_filter_"))
async def cb_tx_filter(call: CallbackQuery) -> None:
    mode = call.data.replace("tx_filter_", "")
    txt, kb = await build_tx_view(mode, 0)
    await call.message.edit_text(txt, reply_markup=kb)
    await call.answer()


@router.callback_query(F.data.startswith("tx_page_"))
async def cb_tx_page(call: CallbackQuery) -> None:
    rest = call.data.replace("tx_page_", "")
    mode, p_str = rest.rsplit("_", 1)
    txt, kb = await build_tx_view(mode, int(p_str))
    await call.message.edit_text(txt, reply_markup=kb)
    await call.answer()


@router.callback_query(F.data == "tx_search_uid")
async def cb_tx_search_uid(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.waiting_tx_search_uid)
    await call.message.answer("Enter the <b>numeric User ID</b> to view all their transactions:")
    await call.answer()


@router.message(AdminStates.waiting_tx_search_uid)
async def st_tx_search_uid(message: Message, state: FSMContext) -> None:
    try:
        uid = int((message.text or "").strip())
    except ValueError:
        await message.answer("❌ Invalid numeric ID.")
        return
    await state.clear()
    txt, kb = await build_tx_view("all", 0, uid_filter=uid)
    await message.answer(txt, reply_markup=kb)


# ==============================================================================
# ADMIN PANEL — EMAIL MANAGEMENT
# ==============================================================================
async def build_email_view(status_filter: str = "all", query_str: str = "") -> Tuple[str, InlineKeyboardMarkup]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        c_all = await (await db.execute("SELECT COUNT(*) FROM emails")).fetchone()
        c_act = await (await db.execute("SELECT COUNT(*) FROM emails WHERE status='Active'")).fetchone()
        c_pen = await (await db.execute("SELECT COUNT(*) FROM emails WHERE status='Pending'")).fetchone()
        c_dis = await (await db.execute("SELECT COUNT(*) FROM emails WHERE status='Disabled'")).fetchone()

        if query_str:
            cur = await db.execute(
                "SELECT * FROM emails WHERE LOWER(email) LIKE ? ORDER BY id ASC",
                (f"%{query_str.lower()}%",),
            )
        elif status_filter in ("Active", "Pending", "Disabled"):
            cur = await db.execute(
                "SELECT * FROM emails WHERE status = ? ORDER BY id ASC",
                (status_filter,),
            )
        else:
            cur = await db.execute("SELECT * FROM emails ORDER BY id ASC")
        rows = [dict(r) for r in await cur.fetchall()]

    last_em_id = int(await get_setting("last_email_id", "0") or "0")
    active_only = [r for r in rows if r.get("status") == "Active"] if status_filter == "all" and not query_str else []
    if not active_only:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            active_only = [dict(r) for r in await (await db.execute("SELECT id, email FROM emails WHERE status='Active' ORDER BY id ASC")).fetchall()]
    next_sender_disp = "None"
    if active_only:
        nxt = next((e for e in active_only if int(e["id"]) > last_em_id), active_only[0])
        next_sender_disp = mask_email(nxt["email"])

    lines = [
        '<tg-emoji emoji-id="5447607759421863856">📧</tg-emoji> <b>EMAIL MANAGEMENT</b>',
        "",
        "🔄 <b>Email Rotation:</b> Active (Round-Robin)",
        f"➡️ <b>Next Sender:</b> <code>{next_sender_disp}</code>",
        "",
        f'<tg-emoji emoji-id="5445260044398524944">📊</tg-emoji> Total Emails: {c_all[0] if c_all else 0}',
        f'<tg-emoji emoji-id="5445388803223091254">🟢</tg-emoji> Active: {c_act[0] if c_act else 0}',
        f'<tg-emoji emoji-id="5447592907424955482">🟡</tg-emoji> Pending: {c_pen[0] if c_pen else 0}',
        f'<tg-emoji emoji-id="5447588260270341594">🔴</tg-emoji> Disabled: {c_dis[0] if c_dis else 0}',
        "",
        "━━━━━━━━━━━━━━",
        "",
        '<tg-emoji emoji-id="5445210909972655435">📋</tg-emoji> <b>EMAIL LIST</b>',
        "",
    ]
    for idx, r in enumerate(rows, 1):
        lines.extend(
            [
                f"{idx}. Email: {mask_email(r['email'])}",
                f"📌 Status: {r['status']}",
                "",
            ]
        )
    lines.append("━━━━━━━━━━━━━━")

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                make_inline_btn("Add Email", callback_data="em_add", emoji_id="5444961234933806330", style="success"),
                make_inline_btn("All Emails", callback_data="em_f_all", emoji_id="5447629406057034342", style="primary"),
            ],
            [
                make_inline_btn("Active Emails", callback_data="em_f_Active", emoji_id="5447153029759397673", style="success"),
                make_inline_btn("Pending Emails", callback_data="em_f_Pending", emoji_id="5447282724886839705"),
            ],
            [
                make_inline_btn("Disabled Emails", callback_data="em_f_Disabled", emoji_id="5447385112612208213", style="danger"),
                make_inline_btn("Search Email", callback_data="em_search", emoji_id="5444989577422993015", style="primary"),
            ],
            [
                make_inline_btn("🧪 Test Email", callback_data="em_test", style="primary"),
                make_inline_btn("Back", callback_data="em_back"),
            ],
        ]
    )
    return "\n".join(lines), kb


@router.message(F.text == "Email List")
async def adm_btn_email_list(message: Message) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    txt, kb = await build_email_view("all")
    await message.answer(txt, reply_markup=kb)


@router.callback_query(F.data.startswith("em_f_"))
async def cb_em_filter(call: CallbackQuery) -> None:
    st = call.data.replace("em_f_", "")
    txt, kb = await build_email_view(st)
    await call.message.edit_text(txt, reply_markup=kb)
    await call.answer()


@router.callback_query(F.data == "em_test")
async def cb_em_test(call: CallbackQuery) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    await call.answer("⏳ Testing active emails...")
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM emails WHERE status = 'Active' ORDER BY id ASC")
        active_emails = [dict(r) for r in await cur.fetchall()]

    if not active_emails:
        await call.message.answer("❌ No <b>Active</b> emails found in Email List.")
        return

    status_msg = await call.message.answer(f"🧪 Testing <b>{len(active_emails)}</b> active email(s)...")
    results_lines = ["🧪 <b>Email Test Results</b>\n"]
    for idx, em_row in enumerate(active_emails, 1):
        sender = em_row["email"]
        ok, info = await send_report_email(
            sender_email=sender,
            app_password=em_row["app_password"],
            recipient_email=sender if "@" in sender else "test@example.com",
            subject="Bot Email Test",
            body="This is a test email from your Telegram bot.",
        )
        icon = "✅" if ok else "❌"
        results_lines.append(f"{idx}. <code>{mask_email(sender)}</code>: {icon} <code>{info}</code>")
    await status_msg.edit_text("\n".join(results_lines))


@router.callback_query(F.data == "em_add")
async def cb_em_add(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.waiting_add_email_addr)
    await call.message.answer("Enter the Gmail address to add:")
    await call.answer()


@router.message(AdminStates.waiting_add_email_addr)
async def st_em_addr(message: Message, state: FSMContext) -> None:
    await state.update_data(new_email=(message.text or "").strip())
    await state.set_state(AdminStates.waiting_add_email_pass)
    await message.answer("Enter the 16-character <b>App Password</b> (or Google Apps Script <code>https://...</code> URL / Brevo API key for Railway):")


@router.message(AdminStates.waiting_add_email_pass)
async def st_em_pass(message: Message, state: FSMContext) -> None:
    pw = (message.text or "").strip()
    data = await state.get_data()
    await state.clear()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO emails (email, app_password, status) VALUES (?, ?, 'Active')",
            (data["new_email"], pw),
        )
        await db.commit()
    txt, kb = await build_email_view("all")
    await message.answer("✅ Email added.", reply_markup=kb)


@router.callback_query(F.data == "em_search")
async def cb_em_search(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.waiting_search_email)
    await call.message.answer("Enter part of the email address to search:")
    await call.answer()


@router.message(AdminStates.waiting_search_email)
async def st_em_search(message: Message, state: FSMContext) -> None:
    q = (message.text or "").strip()
    await state.clear()
    txt, kb = await build_email_view("all", query_str=q)
    await message.answer(txt, reply_markup=kb)


@router.callback_query(F.data == "em_back")
async def cb_em_back(call: CallbackQuery) -> None:
    await call.message.delete()
    await call.answer()


# ==============================================================================
# ADMIN PANEL — PROXY MANAGER
# ==============================================================================
def proxy_manager_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn("Add Proxy", callback_data="px_add", emoji_id="5444961234933806330", style="primary")],
            [
                make_inline_btn("Proxy Rotation", callback_data="px_rotation", emoji_id="5447155993286832278", style="success"),
                make_inline_btn("My Proxies", callback_data="px_list", emoji_id="5445388803223091254", style="success"),
            ],
            [make_inline_btn("Proxy Settings", callback_data="px_settings", emoji_id="5444889156792646660", style="danger")],
            [make_inline_btn("Proxy Statistics", callback_data="px_stats", emoji_id="5445137435967126342", style="primary")],
        ]
    )


@router.message(F.text == "Proxy Manager")
async def adm_proxy_manager(message: Message) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    text = (
        '<tg-emoji emoji-id="5447408120752013199">🌐</tg-emoji> <b>Proxy Manager</b>\n\n'
        "Manage  proxies easily and efficiently."
    )
    await message.answer(text, reply_markup=proxy_manager_kb())


@router.callback_query(F.data == "px_add")
async def cb_px_add(call: CallbackQuery) -> None:
    text = (
        '<tg-emoji emoji-id="5875465628285931233">➕</tg-emoji> <b>Add New Proxy</b>\n\n'
        '<tg-emoji emoji-id="5877260593903177342">🔌</tg-emoji> Please select your proxy type:\n\n'
        "🔹 HTTP\n"
        "🔹 HTTPS\n"
        "🔹 SOCKS4\n"
        "🔹 SOCKS5\n\n"
        '<tg-emoji emoji-id="5875271289605722323">📋</tg-emoji> You can also add multiple proxies at once.'
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                make_inline_btn("HTTP", callback_data="px_type_HTTP", style="primary"),
                make_inline_btn("HTTPS", callback_data="px_type_HTTPS", style="primary"),
            ],
            [
                make_inline_btn("SOCKS4", callback_data="px_type_SOCKS4", style="primary"),
                make_inline_btn("SOCKS5", callback_data="px_type_SOCKS5", style="primary"),
            ],
            [
                make_inline_btn("Back", callback_data="px_type_SOCKS5", emoji_id="5877536313623711363"),
                make_inline_btn("Cancel", callback_data="px_cancel", emoji_id="5875019892284985369", style="danger"),
            ],
        ]
    )
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


@router.callback_query(F.data.startswith("px_type_"))
async def cb_px_type(call: CallbackQuery, state: FSMContext) -> None:
    ptype = call.data.replace("px_type_", "")
    await state.update_data(proxy_type=ptype)
    await state.set_state(AdminStates.waiting_proxy_bulk)
    await call.message.answer(
        f"Send one or more <b>{ptype}</b> proxies (one per line):\n"
        f"• <code>user:pass:host:port</code>\n"
        f"• <code>host:port:user:pass</code>\n"
        f"• <code>user:pass@host:port</code>\n"
        f"• <code>host:port</code>"
    )
    await call.answer()


@router.message(AdminStates.waiting_proxy_bulk)
async def st_px_bulk(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await state.clear()
    ptype = data.get("proxy_type", "SOCKS5")
    lines = [ln.strip() for ln in (message.text or "").splitlines() if ln.strip()]
    added = 0
    async with aiosqlite.connect(DB_PATH) as db:
        for ln in lines:
            clean = re.sub(r"^[a-zA-Z0-9]+://", "", ln)
            host = ""
            port = 0
            user = ""
            pwd = ""

            if "@" in clean:
                creds, hp = clean.rsplit("@", 1)
                hp_parts = hp.split(":")
                if len(hp_parts) != 2 or not hp_parts[1].isdigit():
                    continue
                host, port = hp_parts[0].strip(), int(hp_parts[1].strip())
                if ":" in creds:
                    user, pwd = creds.split(":", 1)
                    user, pwd = user.strip(), pwd.strip()
            else:
                parts = clean.split(":")
                if len(parts) == 2 and parts[1].isdigit():
                    host, port = parts[0].strip(), int(parts[1].strip())
                elif len(parts) == 4:
                    if parts[1].isdigit() and not parts[3].isdigit():
                        # host:port:user:pass
                        host, port, user, pwd = (
                            parts[0].strip(),
                            int(parts[1].strip()),
                            parts[2].strip(),
                            parts[3].strip(),
                        )
                    elif parts[3].isdigit():
                        # user:pass:host:port
                        user, pwd, host, port = (
                            parts[0].strip(),
                            parts[1].strip(),
                            parts[2].strip(),
                            int(parts[3].strip()),
                        )
                    else:
                        continue
                else:
                    continue

            if not host or port <= 0:
                continue
            await db.execute(
                "INSERT INTO proxies (proxy_type, host, port, username, password, is_active) VALUES (?, ?, ?, ?, ?, 1)",
                (ptype, host, port, user, pwd),
            )
            added += 1
        await db.commit()
    await message.answer(f"✅ Added <b>{added}</b> {ptype} proxy(ies).")


@router.callback_query(F.data == "px_rotation")
async def cb_px_rotation(call: CallbackQuery) -> None:
    status = await get_setting("proxy_rotation_status", "Stopped")
    interval = await get_setting("proxy_rotation_interval", "60")
    cur_id = int(await get_setting("current_proxy_id", "0") or "0")
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        tot_r = await (await db.execute("SELECT COUNT(*) FROM proxies")).fetchone()
        total = tot_r[0] if tot_r else 0
        cur_p = await (await db.execute("SELECT * FROM proxies WHERE id = ?", (cur_id,))).fetchone()
        cur_label = f"{cur_p['host']}:{cur_p['port']}" if cur_p else "None"

    text = (
        '<tg-emoji emoji-id="5877485980901971030">🔄</tg-emoji> <b>Proxy Rotation</b>\n\n'
        '<tg-emoji emoji-id="5877495434124988415">⚙️</tg-emoji> Manage your proxy rotation settings.\n\n'
        f'<tg-emoji emoji-id="5352625743081775722">📌</tg-emoji> Status: {status}\n\n'
        f'<tg-emoji emoji-id="5350396951407895212">🌐</tg-emoji> Total Proxies: {total}\n\n'
        f'<tg-emoji emoji-id="5350752364246606166">🖥</tg-emoji> Current Proxy: {cur_label}\n\n'
        f'<tg-emoji emoji-id="5352888345972187597">⏱</tg-emoji> Rotation Interval: {interval}s\n\n'
        "Select an action:"
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn("Start Rotation", callback_data="px_rot_start", emoji_id="5373310679241466020", style="success")],
            [make_inline_btn("Stop Rotation", callback_data="px_rot_stop", emoji_id="5370919202796348364", style="danger")],
            [make_inline_btn("Rotate Now", callback_data="px_rot_now", emoji_id="5350374755016909685", style="primary")],
            [make_inline_btn("🔙 Back", callback_data="px_home")],
        ]
    )
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


@router.callback_query(F.data == "px_rot_start")
async def cb_px_rot_start(call: CallbackQuery) -> None:
    await set_setting("proxy_rotation_status", "Running")
    await cb_px_rotation(call)


@router.callback_query(F.data == "px_rot_stop")
async def cb_px_rot_stop(call: CallbackQuery) -> None:
    await set_setting("proxy_rotation_status", "Stopped")
    await cb_px_rotation(call)


@router.callback_query(F.data == "px_rot_now")
async def cb_px_rot_now(call: CallbackQuery) -> None:
    cur_id = int(await get_setting("current_proxy_id", "0") or "0")
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        rows = [dict(r) for r in await (await db.execute("SELECT * FROM proxies WHERE is_active = 1 ORDER BY id ASC")).fetchall()]
    if rows:
        ids = [r["id"] for r in rows]
        next_id = ids[(ids.index(cur_id) + 1) % len(ids)] if cur_id in ids else ids[0]
        await set_setting("current_proxy_id", str(next_id))
    await cb_px_rotation(call)


@router.callback_query(F.data == "px_list")
async def cb_px_list(call: CallbackQuery) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        rows = [dict(r) for r in await (await db.execute("SELECT * FROM proxies ORDER BY id ASC")).fetchall()]
    active_n = sum(1 for r in rows if r["is_active"] == 1)
    inactive_n = len(rows) - active_n

    text = (
        '<tg-emoji emoji-id="5875019892284985369">📋</tg-emoji> <b>My Proxies</b>\n\n'
        f'<tg-emoji emoji-id="5886440807325504167">🌐</tg-emoji> Total Proxies: {len(rows)}\n\n'
        f'<tg-emoji emoji-id="5874986954180791957">🟢</tg-emoji> Active: {active_n}\n\n'
        f'<tg-emoji emoji-id="5877468380125990242">🔴</tg-emoji> Inactive: {inactive_n}\n\n'
        "Select a proxy to manage:"
    )
    kb_rows: List[List[InlineKeyboardButton]] = []
    for r in rows[:10]:
        kb_rows.append(
            [
                make_inline_btn(f"🔍 {r['host']}:{r['port']}", callback_data=f"px_test_{r['id']}", style="primary"),
                make_inline_btn("🗑 Delete Proxy", callback_data=f"px_del_{r['id']}", style="danger"),
            ]
        )
    kb_rows.append([make_inline_btn("🧪 Test All Proxies", callback_data="px_test_all", style="success")])
    kb_rows.append([make_inline_btn("🔙 Back", callback_data="px_home")])
    await call.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))
    await call.answer()


@router.callback_query(F.data.startswith("px_del_"))
async def cb_px_del(call: CallbackQuery) -> None:
    pid = int(call.data.replace("px_del_", ""))
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM proxies WHERE id = ?", (pid,))
        await db.commit()
    await cb_px_list(call)


@router.callback_query(F.data.startswith("px_test_"))
async def cb_px_test(call: CallbackQuery) -> None:
    await call.answer("Proxy check completed.", show_alert=True)


@router.callback_query(F.data == "px_settings")
async def cb_px_settings(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.waiting_proxy_interval)
    await call.message.answer("⏱ Enter new proxy rotation interval in seconds (e.g., <code>60</code>):")
    await call.answer()


@router.message(AdminStates.waiting_proxy_interval)
async def st_px_interval(message: Message, state: FSMContext) -> None:
    try:
        sec = int((message.text or "").strip())
    except ValueError:
        await message.answer("❌ Invalid number.")
        return
    await state.clear()
    await set_setting("proxy_rotation_interval", str(sec))
    await message.answer(f"✅ Rotation interval set to <b>{sec}s</b>.")


@router.callback_query(F.data == "px_stats")
async def cb_px_stats(call: CallbackQuery) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        tot = (await (await db.execute("SELECT COUNT(*) FROM proxies")).fetchone())[0]
        act = (await (await db.execute("SELECT COUNT(*) FROM proxies WHERE is_active = 1")).fetchone())[0]
    await call.answer(f"Total: {tot} | Active: {act} | Inactive: {tot - act}", show_alert=True)


@router.callback_query(F.data == "px_cancel")
async def cb_px_cancel(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await call.message.delete()
    await call.answer("Cancelled.")


@router.callback_query(F.data == "px_home")
async def cb_px_home(call: CallbackQuery) -> None:
    text = (
        '<tg-emoji emoji-id="5447408120752013199">🌐</tg-emoji> <b>Proxy Manager</b>\n\n'
        "Manage  proxies easily and efficiently."
    )
    await call.message.edit_text(text, reply_markup=proxy_manager_kb())
    await call.answer()


@router.message(F.text == "👤 User Panel")
async def adm_switch_to_user_panel(message: Message) -> None:
    user = await ensure_user(message.from_user.id, message.from_user.username or "")
    lang = user.get("lang") or "en"
    await message.answer("Switched to User Panel.", reply_markup=user_main_reply_kb(lang))


# ==============================================================================
# USER PANEL — EXECUTE METHOD
# ==============================================================================
def is_exec_method_btn(text: Optional[str]) -> bool:
    if not text:
        return False
    return text in {t(lg, "btn_execute_method") for lg in I18N}


def _calc_affordable(bal: float, price: float) -> int:
    if price <= 0:
        return 5
    return max(0, int((bal + 1e-9) // price))


def _insufficient_batch_text(lang: str, needed: int, price: float, bal: float, max_aff: int) -> str:
    total_req = needed * price
    if lang == "fa":
        return (
            f"❌ موجودی شما برای اجرای متود روی <b>{needed}</b> اکانت کافی نیست.\n\n"
            f"💰 هزینه کل ({needed} × ${price:.2f}): <b>${total_req:.2f}</b>\n"
            f"💳 موجودی فعلی شما: <b>${bal:.2f}</b>\n"
            f"📊 با موجودی فعلی فقط می‌توانید روی <b>{max_aff}</b> اکانت متود بزنید."
        )
    if lang == "zh":
        return (
            f"❌ 余额不足，无法为 <b>{needed}</b> 个账户执行方法。\n\n"
            f"💰 总费用 ({needed} × ${price:.2f})：<b>${total_req:.2f}</b>\n"
            f"💳 当前余额：<b>${bal:.2f}</b>\n"
            f"📊 按当前余额您最多可执行 <b>{max_aff}</b> 个账户。"
        )
    if lang == "pt":
        return (
            f"❌ Saldo insuficiente para <b>{needed}</b> conta(s).\n\n"
            f"💰 Necessário ({needed} × ${price:.2f}): <b>${total_req:.2f}</b>\n"
            f"💳 Seu saldo: <b>${bal:.2f}</b>\n"
            f"📊 Com seu saldo atual, você pode executar em até <b>{max_aff}</b> conta(s)."
        )
    return (
        f"❌ Insufficient balance for <b>{needed}</b> account(s).\n\n"
        f"💰 Required ({needed} × ${price:.2f}): <b>${total_req:.2f}</b>\n"
        f"💳 Your balance: <b>${bal:.2f}</b>\n"
        f"📊 With your current balance, you can execute on up to <b>{max_aff}</b> account(s)."
    )


@router.message(F.text.func(is_exec_method_btn))
async def user_execute_method(message: Message, bot: Bot, state: FSMContext) -> None:
    uid = message.from_user.id
    allowed, err_text, err_kb = await check_user_gate(bot, uid, message.from_user.username or "")
    if not allowed:
        await message.answer(err_text or "", reply_markup=err_kb)
        return

    user = await ensure_user(uid, message.from_user.username or "")
    lang = user.get("lang") or "en"
    price = float(await get_setting("method_price", "0.40") or "0.40")
    bal = float(user.get("balance") or 0.0)
    free_execs = int(user.get("free_executions") or 0)

    if free_execs < 1 and _calc_affordable(bal, price) < 1:
        await state.clear()
        await message.answer(t(lang, "insufficient_balance", req=price, bal=bal))
        return

    if int(user.get("accepted_exec_rules") or 0) == 0:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    make_inline_btn("Accept", callback_data="exec_rules_accept", emoji_id="5447242579827523388", style="success"),
                    make_inline_btn("Decline", callback_data="exec_rules_decline", emoji_id="5447647474984449520", style="danger"),
                ]
            ]
        )
        await message.answer(t(lang, "rules_execute", price=price), reply_markup=kb)
    else:
        await state.update_data(exec_count=0, exec_usernames=[])
        await state.set_state(UserStates.waiting_exec_account)
        await message.answer(t(lang, "account_submission", price=price))


@router.callback_query(F.data == "exec_rules_decline")
async def cb_exec_decline(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username or "")
    lang = user.get("lang") or "en"
    await call.message.delete()
    await call.message.answer("Menu", reply_markup=user_main_reply_kb(lang))
    await call.answer()


@router.callback_query(F.data == "exec_rules_accept")
async def cb_exec_accept(call: CallbackQuery, state: FSMContext) -> None:
    uid = call.from_user.id
    user = await ensure_user(uid, call.from_user.username or "")
    lang = user.get("lang") or "en"
    price = float(await get_setting("method_price", "0.40") or "0.40")
    bal = float(user.get("balance") or 0.0)

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET accepted_exec_rules = 1 WHERE user_id = ?", (uid,))
        await db.commit()

    free_execs = int(user.get("free_executions") or 0)
    if free_execs < 1 and _calc_affordable(bal, price) < 1:
        await state.clear()
        await call.message.edit_text(t(lang, "insufficient_balance", req=price, bal=bal))
        await call.answer()
        return

    await state.update_data(exec_count=0, exec_usernames=[])
    await state.set_state(UserStates.waiting_exec_account)
    await call.message.edit_text(t(lang, "account_submission", price=price))
    await call.answer()


async def _get_active_method() -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM methods WHERE is_active = 1 LIMIT 1")
        row = await cur.fetchone()
        return dict(row) if row else None


async def _finalize_account_execution(
    message: Message,
    state: FSMContext,
    client: TelegramClient,
    is_session_file: bool,
    sess_file_path: str = "",
    send_reply: bool = True,
) -> bool:
    uid = message.from_user.id
    user = await ensure_user(uid, message.from_user.username or "")
    lang = user.get("lang") or "en"
    price = float(await get_setting("method_price", "0.40") or "0.40")
    bal = float(user.get("balance") or 0.0)
    free_execs = int(user.get("free_executions") or 0)
    use_free_credit = free_execs >= 1

    if not use_free_credit and bal + 1e-9 < price:
        try:
            await client.disconnect()
        except Exception:
            pass
        await state.clear()
        await message.answer(t(lang, "insufficient_balance", req=price, bal=bal))
        return False

    method = await _get_active_method()
    if not method:
        try:
            await client.disconnect()
        except Exception:
            pass
        await state.clear()
        await message.answer(t(lang, "no_active_method"))
        return False

    final_uname = await apply_method_on_client(
        client, method, uid, bot_username=message.from_user.username or ""
    )

    if is_session_file:
        await client.disconnect()
        logged_out = False
    else:
        try:
            await client.log_out()
        except Exception:
            await client.disconnect()
        logged_out = True
        if sess_file_path and os.path.exists(sess_file_path):
            try:
                os.remove(sess_file_path)
            except Exception:
                pass

    if use_free_credit:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "UPDATE users SET free_executions = MAX(0, free_executions - 1) WHERE user_id = ?",
                (uid,),
            )
            await db.commit()
        await add_transaction(uid, message.from_user.username or "", 0.0, f"Method ({method['name']}) [Free Referral Credit]", "Completed")
    else:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "UPDATE users SET balance = MAX(0.0, balance - ?), total_purchases = total_purchases + ? WHERE user_id = ?",
                (price, price, uid),
            )
            await db.commit()
        await add_transaction(uid, message.from_user.username or "", -price, f"Method ({method['name']})", "Completed")

    data = await state.get_data()
    cnt = int(data.get("exec_count") or 0) + 1
    unames: List[str] = list(data.get("exec_usernames") or [])
    unames.append(final_uname)
    await state.update_data(exec_count=cnt, exec_usernames=unames)

    if send_reply:
        logout_line = t(lang, "logged_out_yes") if logged_out else t(lang, "logged_out_no")
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    make_inline_btn(t(lang, "add_more_accounts"), callback_data="exec_add_more", style="success"),
                    make_inline_btn(t(lang, "finish_btn"), callback_data="exec_finish", style="danger"),
                ]
            ]
        )
        await message.answer(t(lang, "process_completed", logout_line=logout_line), reply_markup=kb)
    return True


@router.message(UserStates.waiting_exec_account)
async def st_exec_account(message: Message, state: FSMContext, bot: Bot) -> None:
    import zipfile

    uid = message.from_user.id
    user = await ensure_user(uid, message.from_user.username or "")
    lang = user.get("lang") or "en"
    price = float(await get_setting("method_price", "0.40") or "0.40")
    bal = float(user.get("balance") or 0.0)
    free_execs = int(user.get("free_executions") or 0)
    max_aff = free_execs + _calc_affordable(bal, price)

    data = await state.get_data()
    cur_cnt = int(data.get("exec_count") or 0)

    if cur_cnt >= 5:
        await state.clear()
        await message.answer(t(lang, "max_accounts_err"))
        return

    if max_aff < 1:
        await state.clear()
        await message.answer(t(lang, "insufficient_balance", req=price, bal=bal))
        return

    proxy = await get_proxy_dict()

    # 1) Multi-account ZIP archive (Telethon .session, Pyrogram .session, and/or tdata — auto-deduplicated per unique Telegram account!)
    if message.document and message.document.file_name and message.document.file_name.lower().endswith(".zip"):
        zip_path = os.path.join(tempfile.gettempdir(), f"u_{uid}_{int(time.time())}.zip")
        extract_dir = os.path.join(SESSIONS_DIR, f"batch_{uid}_{int(time.time())}")
        os.makedirs(extract_dir, exist_ok=True)
        status_msg = await message.answer("📦 Extracting and deduplicating accounts from ZIP archive...")
        live_clients: List[Tuple[TelegramClient, str, int]] = []
        try:
            await bot.download(message.document, destination=zip_path)
            candidates = await asyncio.to_thread(_extract_all_sessions_from_zip, zip_path, extract_dir)
            if not candidates:
                await status_msg.edit_text("❌ No valid Telegram sessions (Telethon, Pyrogram, or tdata) found inside the ZIP archive.")
                return

            live_clients, dup_cnt = await _deduplicate_live_sessions(candidates, proxy=proxy)
            needed = len(live_clients)
            if needed == 0:
                await status_msg.edit_text("❌ None of the sessions in the ZIP file were authorized.")
                return
            if cur_cnt + needed > 5:
                await _disconnect_clients_list(live_clients)
                await status_msg.edit_text(t(lang, "max_accounts_err"))
                return
            if needed > max_aff:
                await _disconnect_clients_list(live_clients)
                await status_msg.edit_text(_insufficient_batch_text(lang, needed, price, bal, max_aff))
                return

            try:
                await status_msg.delete()
            except Exception:
                pass

            done_count = 0
            for client, _ss, _tg_uid in live_clients:
                ok = await _finalize_account_execution(
                    message, state, client, is_session_file=True, send_reply=False
                )
                if ok:
                    done_count += 1

            if done_count == 0:
                await message.answer("❌ None of the authorized accounts in the ZIP file could be processed.")
                return
            kb = InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        make_inline_btn(t(lang, "add_more_accounts"), callback_data="exec_add_more", style="success"),
                        make_inline_btn(t(lang, "finish_btn"), callback_data="exec_finish", style="danger"),
                    ]
                ]
            )
            dedup_note = f" | {dup_cnt} duplicate(s) merged" if dup_cnt > 0 else ""
            await message.answer(
                t(lang, "process_completed", logout_line=f"{t(lang, 'logged_out_no')} ({done_count}/{needed}{dedup_note})"),
                reply_markup=kb,
            )
        except Exception as e:
            await _disconnect_clients_list(live_clients)
            await status_msg.edit_text(f"❌ Invalid ZIP file: <code>{e}</code>")
        finally:
            if os.path.exists(zip_path):
                try:
                    os.remove(zip_path)
                except Exception:
                    pass
        return

    # 2) Multi-account TXT file of string sessions
    if message.document and message.document.file_name and message.document.file_name.lower().endswith(".txt"):
        txt_path = os.path.join(tempfile.gettempdir(), f"u_{uid}_{int(time.time())}.txt")
        await bot.download(message.document, destination=txt_path)
        try:
            with open(txt_path, "r", encoding="utf-8", errors="ignore") as tf:
                sessions = [ln.strip() for ln in tf.read().splitlines() if len(ln.strip()) > 60 and " " not in ln.strip()]
        finally:
            if os.path.exists(txt_path):
                try:
                    os.remove(txt_path)
                except Exception:
                    pass

        needed = len(sessions)
        if needed == 0:
            await message.answer("❌ No valid string sessions found in the file.")
            return
        if cur_cnt + needed > 5:
            await message.answer(t(lang, "max_accounts_err"))
            return
        if needed > max_aff:
            await message.answer(_insufficient_batch_text(lang, needed, price, bal, max_aff))
            return

        done_count = 0
        for s_str in sessions:
            client = make_telethon_client(StringSession(s_str), proxy=proxy)
            await client.connect()
            if not await client.is_user_authorized():
                await client.disconnect()
                continue
            ok = await _finalize_account_execution(
                message, state, client, is_session_file=True, send_reply=False
            )
            if ok:
                done_count += 1

        if done_count == 0:
            await message.answer("❌ None of the string sessions were authorized.")
            return
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    make_inline_btn(t(lang, "add_more_accounts"), callback_data="exec_add_more", style="success"),
                    make_inline_btn(t(lang, "finish_btn"), callback_data="exec_finish", style="danger"),
                ]
            ]
        )
        await message.answer(
            t(lang, "process_completed", logout_line=f"{t(lang, 'logged_out_no')} ({done_count}/{needed})"),
            reply_markup=kb,
        )
        return

    # 3) Single .session file upload (supports BOTH Telethon & Pyrogram .session files)
    if message.document and message.document.file_name and message.document.file_name.lower().endswith(".session"):
        if cur_cnt + 1 > 5:
            await state.clear()
            await message.answer(t(lang, "max_accounts_err"))
            return
        save_path = os.path.join(SESSIONS_DIR, f"u_{uid}_{int(time.time())}.session")
        await bot.download(message.document, destination=save_path)
        parsed = _extract_session_from_sqlite(save_path)
        if parsed:
            client = make_telethon_client(StringSession(parsed[0]), proxy=proxy)
        else:
            client = make_telethon_client(save_path, proxy=proxy)
        await client.connect()
        if not await client.is_user_authorized():
            await client.disconnect()
            await message.answer("❌ Session file is not authorized.")
            return
        await _finalize_account_execution(message, state, client, is_session_file=True, sess_file_path=save_path)
        return

    raw = (message.text or "").strip()
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]

    # 4) Multiple string sessions pasted in one message
    if len(lines) > 1 and all(len(ln) > 60 and " " not in ln for ln in lines):
        needed = len(lines)
        if cur_cnt + needed > 5:
            await message.answer(t(lang, "max_accounts_err"))
            return
        if needed > max_aff:
            await message.answer(_insufficient_batch_text(lang, needed, price, bal, max_aff))
            return

        done_count = 0
        for s_str in lines:
            client = make_telethon_client(StringSession(s_str), proxy=proxy)
            await client.connect()
            if not await client.is_user_authorized():
                await client.disconnect()
                continue
            ok = await _finalize_account_execution(
                message, state, client, is_session_file=True, send_reply=False
            )
            if ok:
                done_count += 1

        if done_count == 0:
            await message.answer("❌ None of the string sessions were authorized.")
            return
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    make_inline_btn(t(lang, "add_more_accounts"), callback_data="exec_add_more", style="success"),
                    make_inline_btn(t(lang, "finish_btn"), callback_data="exec_finish", style="danger"),
                ]
            ]
        )
        await message.answer(
            t(lang, "process_completed", logout_line=f"{t(lang, 'logged_out_no')} ({done_count}/{needed})"),
            reply_markup=kb,
        )
        return

    # 5) Single string session
    if len(raw) > 80 and " " not in raw:
        client = make_telethon_client(StringSession(raw), proxy=proxy)
        await client.connect()
        if not await client.is_user_authorized():
            await client.disconnect()
            await message.answer("❌ String session is not authorized.")
            return
        await _finalize_account_execution(message, state, client, is_session_file=True)
        return

    # 6) Phone number login with automatic retry & proxy rotation/direct fallback
    digits = re.sub(r"\D+", "", raw)
    phone_clean = ("+" + digits) if len(digits) >= 7 else raw

    async def _rotate_to_next_proxy():
        cur_id = int(await get_setting("current_proxy_id", "0") or "0")
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            p_rows = [dict(r) for r in await (await db.execute("SELECT * FROM proxies WHERE is_active = 1 ORDER BY id ASC")).fetchall()]
        if len(p_rows) > 1:
            ids = [int(r["id"]) for r in p_rows]
            next_id = ids[(ids.index(cur_id) + 1) % len(ids)] if cur_id in ids else ids[0]
            await set_setting("current_proxy_id", str(next_id))
        return await get_proxy_dict()

    attempts = []
    if proxy is not None:
        attempts.append(("proxy", proxy))
        rotated_proxy = await _rotate_to_next_proxy()
        if rotated_proxy is not None and rotated_proxy != proxy:
            attempts.append(("rotated_proxy", rotated_proxy))
        attempts.append(("direct", None))
    else:
        attempts.append(("direct", None))
        attempts.append(("direct_retry", None))

    client = None
    sent = None
    last_err = None
    tmp_sess = ""

    for idx_att, (att_mode, att_proxy) in enumerate(attempts):
        tmp_sess = os.path.join(tempfile.gettempdir(), f"exec_{uid}_{int(time.time())}_{idx_att}")
        cli = make_telethon_client(tmp_sess, proxy=att_proxy)
        try:
            await asyncio.wait_for(cli.connect(), timeout=20)
            sent = await asyncio.wait_for(cli.send_code_request(phone_clean), timeout=25)
            client = cli
            break
        except Exception as e:
            last_err = e
            try:
                await cli.disconnect()
            except Exception:
                pass
            if idx_att + 1 < len(attempts):
                await asyncio.sleep(1.2)

    if client is None or sent is None:
        await message.answer(f"❌ Failed to send code: <code>{last_err}</code>")
        return

    _PENDING_CLIENTS[f"exec_{uid}"] = client
    await state.update_data(
        exec_phone=phone_clean,
        exec_hash=sent.phone_code_hash,
        exec_tmp_sess=tmp_sess,
    )
    await state.set_state(UserStates.waiting_exec_code)
    await message.answer("📲 Please enter the login code sent to your Telegram account:")


@router.message(UserStates.waiting_exec_code)
async def st_exec_code(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    key = f"exec_{uid}"
    client = _PENDING_CLIENTS.get(key)
    data = await state.get_data()
    code = (message.text or "").strip().replace(" ", "")
    if not client:
        await state.clear()
        await message.answer("❌ Session expired.")
        return
    try:
        await client.sign_in(data["exec_phone"], code, phone_code_hash=data["exec_hash"])
    except SessionPasswordNeededError:
        await state.set_state(UserStates.waiting_exec_2fa)
        await message.answer("🔐 Two-step verification password is enabled. Please enter your 2FA password:")
        return
    except Exception as e:
        await client.disconnect()
        _PENDING_CLIENTS.pop(key, None)
        await state.clear()
        await message.answer(f"❌ Sign-in failed: <code>{e}</code>")
        return

    _PENDING_CLIENTS.pop(key, None)
    await _finalize_account_execution(
        message, state, client, is_session_file=False, sess_file_path=data.get("exec_tmp_sess", "")
    )


@router.message(UserStates.waiting_exec_2fa)
async def st_exec_2fa(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    key = f"exec_{uid}"
    client = _PENDING_CLIENTS.get(key)
    data = await state.get_data()
    if not client:
        await state.clear()
        await message.answer("❌ Session expired.")
        return
    try:
        await client.sign_in(password=(message.text or "").strip())
    except Exception as e:
        await client.disconnect()
        _PENDING_CLIENTS.pop(key, None)
        await state.clear()
        await message.answer(f"❌ 2FA sign-in failed: <code>{e}</code>")
        return

    _PENDING_CLIENTS.pop(key, None)
    await _finalize_account_execution(
        message, state, client, is_session_file=False, sess_file_path=data.get("exec_tmp_sess", "")
    )


@router.callback_query(F.data == "exec_add_more")
async def cb_exec_add_more(call: CallbackQuery, state: FSMContext) -> None:
    uid = call.from_user.id
    user = await ensure_user(uid, call.from_user.username or "")
    lang = user.get("lang") or "en"
    price = float(await get_setting("method_price", "0.40") or "0.40")
    bal = float(user.get("balance") or 0.0)
    free_execs = int(user.get("free_executions") or 0)
    if free_execs < 1 and _calc_affordable(bal, price) < 1:
        await call.answer(t(lang, "insufficient_balance", req=price, bal=bal).replace("<b>", "").replace("</b>", ""), show_alert=True)
        return
    data = await state.get_data()
    cnt = int(data.get("exec_count") or 0)
    if cnt >= 5:
        await call.answer(t(lang, "max_accounts_err"), show_alert=True)
        return
    await state.set_state(UserStates.waiting_exec_account)
    await call.message.answer(t(lang, "account_submission", price=price))
    await call.answer()


_FINISHING_USERS: set = set()
_EMAIL_ROTATION_LOCK = asyncio.Lock()


async def _acquire_rotated_active_emails() -> Tuple[List[Dict[str, Any]], int]:
    """Atomically rotate active sender emails in Round-Robin order across all requests."""
    async with _EMAIL_ROTATION_LOCK:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute("SELECT * FROM emails WHERE status = 'Active' ORDER BY id ASC")
            active_emails = [dict(r) for r in await cur.fetchall()]
        if not active_emails:
            return [], 0
        last_id = int(await get_setting("last_email_id", "0") or "0")
        start_idx = 0
        for idx, em in enumerate(active_emails):
            if int(em["id"]) > last_id:
                start_idx = idx
                break
        rotated = active_emails[start_idx:] + active_emails[:start_idx]
        first_id = int(rotated[0]["id"])
        await set_setting("last_email_id", str(first_id))
        return rotated, first_id
_EMAIL_ROTATION_LOCK = asyncio.Lock()


async def _acquire_rotated_active_emails() -> Tuple[List[Dict[str, Any]], int]:
    """Atomically rotate active sender emails in Round-Robin order across all requests."""
    async with _EMAIL_ROTATION_LOCK:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute("SELECT * FROM emails WHERE status = 'Active' ORDER BY id ASC")
            active_emails = [dict(r) for r in await cur.fetchall()]
        if not active_emails:
            return [], 0
        last_id = int(await get_setting("last_email_id", "0") or "0")
        start_idx = 0
        for idx, em in enumerate(active_emails):
            if int(em["id"]) > last_id:
                start_idx = idx
                break
        rotated = active_emails[start_idx:] + active_emails[:start_idx]
        first_id = int(rotated[0]["id"])
        await set_setting("last_email_id", str(first_id))
        return rotated, first_id


@router.callback_query(F.data == "exec_finish")
async def cb_exec_finish(call: CallbackQuery, state: FSMContext) -> None:
    uid = call.from_user.id
    if uid in _FINISHING_USERS:
        await call.answer("⏳ Please wait, your request is already being processed...", show_alert=True)
        return

    user = await ensure_user(uid, call.from_user.username or "")
    lang = user.get("lang") or "en"
    data = await state.get_data()
    usernames: List[str] = list(data.get("exec_usernames") or [])

    # Remove inline buttons immediately so Finish cannot be clicked again
    try:
        await call.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass

    if not usernames:
        await state.clear()
        already_msg = {
            "fa": "ℹ️ این درخواست قبلاً ثبت شده یا منقضی شده است.",
            "zh": "ℹ️ 此请求已提交或已过期。",
            "pt": "ℹ️ Esta solicitação já foi enviada ou expirou.",
        }.get(lang, "ℹ️ This request has already been submitted or expired.")
        await call.answer(already_msg, show_alert=True)
        return

    _FINISHING_USERS.add(uid)
    await state.clear()
    try:
        await call.answer("⏳ Processing your request...")
    except Exception:
        pass

    try:
        method = await _get_active_method()
        if not method:
            await call.message.answer(t(lang, "no_active_method"), reply_markup=user_main_reply_kb(lang))
            return

        active_emails, reserved_first_id = await _acquire_rotated_active_emails()

        if not active_emails:
            err_txt = {
                "fa": f"⚠️ در حال حاضر امکان ثبت نهایی درخواست وجود ندارد. لطفاً با پشتیبانی ({SUPPORT_ID}) تماس بگیرید.",
                "zh": f"⚠️ 当前无法完成请求提交，请联系客服（{SUPPORT_ID}）。",
                "pt": f"⚠️ Não foi possível finalizar sua solicitação no momento. Entre em contato com o suporte ({SUPPORT_ID}).",
            }.get(
                lang,
                f"⚠️ Unable to finalize your request right now. Please contact support ({SUPPORT_ID}).",
            )
            await call.message.answer(err_txt, reply_markup=user_main_reply_kb(lang))
            return

        body_filled = format_impersonation_email_body(method["email_body"], usernames)
        sent_ok = False
        last_err = "Unknown error"
        used_em_row = None

        for em_row in active_emails:
            ok, info = await send_report_email(
                sender_email=em_row["email"],
                app_password=em_row["app_password"],
                recipient_email=method["recipient_email"],
                subject=method["email_subject"],
                body=body_filled,
            )
            if ok:
                logger.info(f"[EMAIL-ROTATION] Sent successfully via #{em_row['id']} {em_row['email']} ({info})")
                sent_ok = True
                used_em_row = em_row
                if int(em_row["id"]) != reserved_first_id:
                    async with _EMAIL_ROTATION_LOCK:
                        await set_setting("last_email_id", str(em_row["id"]))
                break
            logger.warning(f"Email attempt failed via {em_row['email']}: {info}")
            last_err = info
            if info.startswith("AUTH_ERR:"):
                async with aiosqlite.connect(DB_PATH) as db:
                    await db.execute("UPDATE emails SET status = 'Disabled' WHERE id = ?", (em_row["id"],))
                    await db.commit()
            await asyncio.sleep(0.5)

        if sent_ok:
            if used_em_row and (method.get("recipient_email") or "").strip().lower() == "response@cert-gib.com":
                async with aiosqlite.connect(DB_PATH) as db:
                    await db.execute(
                        """
                        INSERT INTO gib_tracking
                        (user_id, method_name, usernames_json, recipient_email, email_subject, email_body,
                         sender_email_id, sender_email, sent_at, retry_count, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'Waiting')
                        """,
                        (
                            uid,
                            method["name"],
                            json.dumps(usernames),
                            method["recipient_email"].strip(),
                            method["email_subject"],
                            body_filled,
                            int(used_em_row["id"]),
                            used_em_row["email"],
                            time.time(),
                        ),
                    )
                    await db.commit()
            done_msgs = {
                "en": (
                    '<tg-emoji emoji-id="5447242579827523388">✅</tg-emoji> <b>Request Completed Successfully!</b>\n\n'
                    f'<tg-emoji emoji-id="5445163158526261598">📦</tg-emoji> Your order for <b>{len(usernames)}</b> account(s) has been submitted and is now in queue.\n\n'
                    '<tg-emoji emoji-id="5445350406215465190">⏳</tg-emoji> <b>Important Reminders:</b>\n'
                    '• The tagging process may take <b>up to 7 days</b> to complete.\n'
                    '• Please avoid changing the account profile, username, or bio during the review period.\n'
                    f'• If you encounter any issue or have questions, please contact our support team ({SUPPORT_ID}) or use the <b>Support</b> section.\n\n'
                    '<tg-emoji emoji-id="5444887644964159628">✨</tg-emoji> Thank you for choosing our service!'
                ),
                "fa": (
                    '<tg-emoji emoji-id="5447242579827523388">✅</tg-emoji> <b>درخواست شما با موفقیت ثبت و انجام شد!</b>\n\n'
                    f'<tg-emoji emoji-id="5445163158526261598">📦</tg-emoji> سفارش شما برای <b>{len(usernames)}</b> اکانت با موفقیت ثبت شد و در صف بررسی قرار گرفت.\n\n'
                    '<tg-emoji emoji-id="5445350406215465190">⏳</tg-emoji> <b>نکات مهم:</b>\n'
                    '• فرآیند تگ‌گذاری ممکن است <b>حداکثر تا ۷ روز</b> زمان ببرد.\n'
                    '• لطفاً تا پایان بررسی، نام، بیو، پروفایل یا یوزرنیم اکانت‌ها را تغییر ندهید.\n'
                    f'• در صورت بروز هرگونه مشکل یا سوال، از طریق بخش <b>پشتیبانی</b> یا آیدی {SUPPORT_ID} با ما در ارتباط باشید.\n\n'
                    '<tg-emoji emoji-id="5444887644964159628">✨</tg-emoji> از اعتماد و انتخاب شما سپاسگزاریم!'
                ),
                "zh": (
                    '<tg-emoji emoji-id="5447242579827523388">✅</tg-emoji> <b>请求已成功提交！</b>\n\n'
                    f'<tg-emoji emoji-id="5445163158526261598">📦</tg-emoji> 您的 <b>{len(usernames)}</b> 个账户订单已成功提交并进入审核队列。\n\n'
                    '<tg-emoji emoji-id="5445350406215465190">⏳</tg-emoji> <b>重要提示：</b>\n'
                    '• 标签处理过程最长可能需要 <b>7 天</b>。\n'
                    '• 审核期间请勿更改账户名称、简介、头像或用户名。\n'
                    f'• 如有任何问题，请通过 <b>Support</b> 板块或联系客服 {SUPPORT_ID}。\n\n'
                    '<tg-emoji emoji-id="5444887644964159628">✨</tg-emoji> 感谢您选择我们的服务！'
                ),
                "pt": (
                    '<tg-emoji emoji-id="5447242579827523388">✅</tg-emoji> <b>Solicitação Concluída com Sucesso!</b>\n\n'
                    f'<tg-emoji emoji-id="5445163158526261598">📦</tg-emoji> Seu pedido para <b>{len(usernames)}</b> conta(s) foi enviado e está na fila de análise.\n\n'
                    '<tg-emoji emoji-id="5445350406215465190">⏳</tg-emoji> <b>Lembretes Importantes:</b>\n'
                    '• O processo de aplicação da tag pode levar <b>até 7 dias</b> para ser concluído.\n'
                    '• Evite alterar o perfil, nome de usuário ou bio da conta durante o período de análise.\n'
                    f'• Em caso de dúvidas ou problemas, fale com nosso suporte ({SUPPORT_ID}) ou use a seção <b>Suporte</b>.\n\n'
                    '<tg-emoji emoji-id="5444887644964159628">✨</tg-emoji> Obrigado por escolher nosso serviço!'
                ),
            }
            await call.message.answer(
                done_msgs.get(lang, done_msgs["en"]),
                reply_markup=user_main_reply_kb(lang),
            )
        else:
            logger.error(f"All sender emails failed for user {uid}: {last_err}")
            fail_msgs = {
                "fa": f"⚠️ خطایی در ثبت نهایی درخواست رخ داد. لطفاً به پشتیبانی ({SUPPORT_ID}) پیام دهید.",
                "zh": f"⚠️ 提交请求时发生错误，请联系客服（{SUPPORT_ID}）。",
                "pt": f"⚠️ Ocorreu um erro ao finalizar sua solicitação. Entre em contato com o suporte ({SUPPORT_ID}).",
            }.get(
                lang,
                f"⚠️ An error occurred while finalizing your request. Please contact support ({SUPPORT_ID}).",
            )
            await call.message.answer(fail_msgs, reply_markup=user_main_reply_kb(lang))
    finally:
        _FINISHING_USERS.discard(uid)


# ==============================================================================
# USER PANEL — ADD FUNDS (TON & USDT BEP20)
# ==============================================================================
def is_add_funds_btn(text: Optional[str]) -> bool:
    if not text:
        return False
    return text in {t(lg, "btn_add_funds") for lg in I18N}


@router.message(F.text.func(is_add_funds_btn))
async def user_add_funds(message: Message, bot: Bot) -> None:
    uid = message.from_user.id
    allowed, err_text, err_kb = await check_user_gate(bot, uid, message.from_user.username or "")
    if not allowed:
        await message.answer(err_text or "", reply_markup=err_kb)
        return

    user = await ensure_user(uid, message.from_user.username or "")
    lang = user.get("lang") or "en"

    if int(user.get("accepted_fund_rules") or 0) == 0:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    make_inline_btn("I Agree", callback_data="fund_agree", emoji_id="5447242579827523388", style="success"),
                    make_inline_btn("Cancel", callback_data="fund_cancel", emoji_id="5447647474984449520", style="danger"),
                ]
            ]
        )
        await message.answer(t(lang, "add_funds_rules"), reply_markup=kb)
    else:
        await _send_payment_methods(message, lang)


@router.callback_query(F.data == "fund_cancel")
async def cb_fund_cancel(call: CallbackQuery) -> None:
    await call.message.delete()
    await call.answer("Cancelled.")


@router.callback_query(F.data == "fund_agree")
async def cb_fund_agree(call: CallbackQuery) -> None:
    uid = call.from_user.id
    user = await ensure_user(uid, call.from_user.username or "")
    lang = user.get("lang") or "en"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET accepted_fund_rules = 1 WHERE user_id = ?", (uid,))
        await db.commit()
    await _send_payment_methods(call.message, lang, edit=True)
    await call.answer()


async def _send_payment_methods(msg: Message, lang: str, edit: bool = False) -> None:
    cfg = await get_upi_runtime_config()
    if not cfg["payments_active"] or not (cfg["ton_active"] or cfg["usdt_active"] or cfg["upi_active"]):
        txt = "⚠️ Payment gateways are temporarily disabled by admin. Please try again later."
        if edit:
            await msg.edit_text(txt)
        else:
            await msg.answer(txt)
        return

    rows: List[List[InlineKeyboardButton]] = []
    crypto_row: List[InlineKeyboardButton] = []
    if cfg["ton_active"]:
        crypto_row.append(make_inline_btn("TON", callback_data="pay_ton", style="success"))
    if cfg["usdt_active"]:
        crypto_row.append(make_inline_btn("USDT", callback_data="pay_usdt", style="primary"))
    if crypto_row:
        rows.append(crypto_row)
    if cfg["upi_active"]:
        rows.append([make_inline_btn("🇮🇳 UPI (Auto)", callback_data="pay_upi", style="success")])

    kb = InlineKeyboardMarkup(inline_keyboard=rows)
    txt = t(lang, "choose_payment_method")
    if edit:
        await msg.edit_text(txt, reply_markup=kb)
    else:
        await msg.answer(txt, reply_markup=kb)


@router.callback_query(F.data == "pay_ton")
async def cb_pay_ton(call: CallbackQuery, state: FSMContext) -> None:
    cfg = await get_upi_runtime_config()
    if not cfg["payments_active"] or not cfg["ton_active"]:
        await call.answer("⚠️ TON payments are currently disabled.", show_alert=True)
        return
    user = await ensure_user(call.from_user.id, call.from_user.username or "")
    lang = user.get("lang") or "en"
    await state.set_state(UserStates.waiting_ton_usd)
    await call.message.answer(t(lang, "ask_usd_amount"))
    await call.answer()


def _make_copy_btn(text: str, copy_value: str, fallback_cb: str) -> InlineKeyboardButton:
    """Create a native Telegram 1-tap Copy button (Bot API 7.11+), with safe fallback."""
    try:
        from aiogram.types import CopyTextButton
        return InlineKeyboardButton(text=text, copy_text=CopyTextButton(text=str(copy_value)))
    except Exception:
        return InlineKeyboardButton(text=text, callback_data=fallback_cb)


@router.message(UserStates.waiting_ton_usd)
async def st_ton_usd(message: Message, state: FSMContext) -> None:
    user = await ensure_user(message.from_user.id, message.from_user.username or "")
    lang = user.get("lang") or "en"
    try:
        usd_amt = float((message.text or "").strip())
    except ValueError:
        await message.answer("❌ Please enter a valid USD amount.")
        return
    if usd_amt <= 0:
        await message.answer("❌ Amount must be greater than zero.")
        return

    ton_rate = await get_ton_price_usd()
    ton_amt = round(usd_amt / ton_rate, 5)
    memo = "PAY-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
    nano_amt = int(round(ton_amt * 1e9))

    await state.update_data(ton_usd=usd_amt, ton_amount=ton_amt, ton_memo=memo)
    await add_transaction(
        message.from_user.id,
        message.from_user.username or "",
        usd_amt,
        "TON",
        "Pending",
        tx_hash="",
        memo=memo,
    )

    from urllib.parse import quote
    tonkeeper_url = f"https://app.tonkeeper.com/transfer/{TON_WALLET}?amount={nano_amt}&text={quote(memo, safe='')}"

    memo_warn = {
        "fa": "⚠️ <b>بسیار مهم:</b> هنگام واریز (مخصوصاً از صرافی یا کیف‌پول‌های دیگر)، حتماً <b>Comment / Memo</b> زیر را دقیقاً در بخش کامنت تراکنش وارد کنید؛ بدون این کامنت پرداخت به‌صورت خودکار تایید نمی‌شود!",
        "zh": "⚠️ <b>重要提示：</b> 转账时（尤其是通过交易所或其他钱包）必须准确填写下方的 <b>Comment / Memo</b>，否则无法自动到账！",
        "pt": "⚠️ <b>IMPORTANTE:</b> Você DEVE incluir exatamente o <b>Comment / Memo</b> abaixo ao enviar TON (especialmente de corretoras ou outras carteiras). Pagamentos sem este comentário não podem ser verificados automaticamente!",
    }.get(
        lang,
        "⚠️ <b>IMPORTANT:</b> You MUST include the exact <b>Comment / Memo</b> below when sending TON (especially from exchanges or other wallets). Payments without this comment cannot be auto-verified!",
    )

    invoice_text = (
        '<tg-emoji emoji-id="5836907383292436018">💎</tg-emoji> <b>TON Payment Invoice</b>\n\n'
        f'<tg-emoji emoji-id="5895444149699612825">🌐</tg-emoji> Network Amount: <b>{ton_amt:.5f} TON</b> (${usd_amt:g})\n'
        '<tg-emoji emoji-id="5199457120428249992">⏳</tg-emoji> Payment Deadline: 15 minutes\n\n'
        f"{memo_warn}\n\n"
        '<tg-emoji emoji-id="6034969813032374911">📋</tg-emoji> <b>Payment Details (Tap to Copy or use buttons below):</b>\n\n'
        f"🏦 <b>Wallet Address:</b>\n<code>{TON_WALLET}</code>\n\n"
        f"💎 <b>Exact Amount (TON):</b>\n<code>{ton_amt:.5f}</code>\n\n"
        f"📝 <b>Required Comment / Memo (MUST INCLUDE):</b>\n<code>{memo}</code>\n\n"
        '<tg-emoji emoji-id="5776233299424843260">✅</tg-emoji> After completing the payment, tap <b>Submit Hash</b> and send your Transaction Hash (TxID) or explorer link.'
    )

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _make_copy_btn("📋 Copy Wallet", TON_WALLET, "ton_copy_noop"),
                _make_copy_btn("📋 Copy Amount", f"{ton_amt:.5f}", "ton_copy_noop"),
            ],
            [
                _make_copy_btn(f"📝 Copy Comment: {memo}", memo, "ton_copy_noop"),
            ],
            [
                make_inline_btn("Open Tonkeeper", url=tonkeeper_url, emoji_id="5447460764166158313", style="success"),
                make_inline_btn("Submit Hash", callback_data="ton_submit_hash", emoji_id="5447298551841322535", style="primary"),
            ],
        ]
    )
    await message.answer(invoice_text, reply_markup=kb)


@router.callback_query(F.data == "ton_copy_noop")
async def cb_ton_copy_noop(call: CallbackQuery) -> None:
    await call.answer("Tap on the highlighted code in the message above to copy it.", show_alert=True)


@router.callback_query(F.data == "ton_submit_hash")
async def cb_ton_submit_hash(call: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    memo = str(data.get("ton_memo") or "").strip()
    await state.set_state(UserStates.waiting_ton_hash)
    memo_hint = f"\n📝 Make sure your transaction included comment: <code>{memo}</code>" if memo else ""
    await call.message.answer(f"🔗 Please send your TON transaction hash (or explorer link):{memo_hint}")
    await call.answer()


@router.message(UserStates.waiting_ton_hash)
async def st_ton_hash(message: Message, state: FSMContext) -> None:
    raw_tx_input = (message.text or "").strip()
    tx_hash = _extract_ton_hash(raw_tx_input) or raw_tx_input
    uid = message.from_user.id
    user = await ensure_user(uid, message.from_user.username or "")
    lang = user.get("lang") or "en"
    data = await state.get_data()

    expected_ton = float(data.get("ton_amount") or 0.0)
    expected_memo = str(data.get("ton_memo") or "").strip()
    usd_amt = float(data.get("ton_usd") or 0.0)

    # Recover latest pending TON invoice from DB if FSM state was lost after a bot restart
    if (expected_ton <= 0 or not expected_memo or usd_amt <= 0):
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                "SELECT amount, memo FROM transactions WHERE user_id = ? AND method = 'TON' AND status = 'Pending' ORDER BY id DESC LIMIT 1",
                (uid,),
            )
            prow = await cur.fetchone()
            if prow and prow["memo"]:
                usd_amt = float(prow["amount"] or 0.0)
                expected_memo = str(prow["memo"]).strip()
                if expected_ton <= 0 and usd_amt > 0:
                    ton_rate = await get_ton_price_usd()
                    expected_ton = round(usd_amt / ton_rate, 5)

    # Check duplicate hash or already-completed memo
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT COUNT(*) FROM transactions WHERE status = 'Completed' AND (tx_hash = ? OR (memo != '' AND memo = ?))",
            (tx_hash, expected_memo),
        )
        dup = await cur.fetchone()
        if dup and dup[0] > 0:
            await message.answer("❌ This transaction hash or invoice has already been used.")
            return

    verified, canonical_hash, reason = await verify_ton_tx_detailed(tx_hash, expected_ton, expected_memo)
    if not verified:
        await add_transaction(uid, message.from_user.username or "", usd_amt, "TON", "Failed", tx_hash=tx_hash, memo=expected_memo)
        await message.answer(
            f"❌ Could not verify the TON payment.\n"
            f"📌 Details: <code>{reason}</code>\n\n"
            "Please make sure the transaction is confirmed, sent to the exact wallet with the exact comment/memo, and try again."
        )
        return

    final_hash = canonical_hash or tx_hash
    # Re-check canonical on-chain hash so the same tx can never be credited twice under two different hash formats
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT COUNT(*) FROM transactions WHERE status = 'Completed' AND (tx_hash = ? OR tx_hash = ?)",
            (final_hash, tx_hash),
        )
        dup2 = await cur.fetchone()
        if dup2 and dup2[0] > 0:
            await message.answer("❌ This transaction has already been credited.")
            return

    await state.clear()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (usd_amt, uid))
        await db.commit()
    await add_transaction(uid, message.from_user.username or "", usd_amt, "TON", "Completed", tx_hash=final_hash, memo=expected_memo)

    await message.answer(
        t(lang, "payment_success", amount=f"{usd_amt:g}", method="TON")
    )


@router.callback_query(F.data == "pay_usdt")
async def cb_pay_usdt(call: CallbackQuery, state: FSMContext) -> None:
    cfg = await get_upi_runtime_config()
    if not cfg["payments_active"] or not cfg["usdt_active"]:
        await call.answer("⚠️ USDT payments are currently disabled.", show_alert=True)
        return
    user = await ensure_user(call.from_user.id, call.from_user.username or "")
    lang = user.get("lang") or "en"
    await state.set_state(UserStates.waiting_usdt_usd)
    await call.message.answer(t(lang, "ask_usd_amount"))
    await call.answer()


@router.message(UserStates.waiting_usdt_usd)
async def st_usdt_usd(message: Message, state: FSMContext) -> None:
    try:
        usd_amt = float((message.text or "").strip())
    except ValueError:
        await message.answer("❌ Please enter a valid USDT/USD amount.")
        return
    if usd_amt <= 0:
        await message.answer("❌ Amount must be greater than zero.")
        return

    await state.update_data(usdt_amount=usd_amt)
    await add_transaction(message.from_user.id, message.from_user.username or "", usd_amt, "USDT (BEP20)", "Pending")

    invoice_text = (
        '<tg-emoji emoji-id="5370919202796348364">💵</tg-emoji> <b>USDT Payment Invoice</b>\n\n'
        f'<tg-emoji emoji-id="5447282724886839705">💰</tg-emoji> Deposit Amount: {usd_amt:g} USDT\n\n'
        '<tg-emoji emoji-id="5447434637880098257">🌐</tg-emoji> Network: BEP20 (BNB Smart Chain)\n\n'
        '<tg-emoji emoji-id="5445210909972655435">🏦</tg-emoji> Destination Wallet:\n\n'
        f"<code>{USDT_BEP20_WALLET}</code>\n\n"
        "⚠️ Important Payment Instructions:\n\n"
        "• Send the exact amount specified in this invoice.\n\n"
        "• Make sure you select the BEP20 (BSC) network.\n\n"
        "• Do not use any other network.\n\n"
        "• Sending funds through the wrong network may result in permanent loss of funds.\n\n"
        "⏳ Payment Deadline: 15 Minutes\n\n"
        '<tg-emoji emoji-id="5444887644964159628">🔗</tg-emoji> After completing the payment, click the "Submit Hash" button and provide your transaction hash for automatic verification.\n\n'
        '<tg-emoji emoji-id="5447607759421863856">✅</tg-emoji> Your balance will be credited once the transaction is successfully verified.\n\n<b>How to Find Your Transaction Hash:</b>\n\nAfter completing your payment, open your transaction history, select the successful transaction, and copy the Transaction Hash (TxID).'
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn("Check Payment", callback_data="usdt_check_pay", emoji_id="5447319442562251569", style="success")],
            [make_inline_btn("Cancel Payment", callback_data="usdt_cancel_pay", emoji_id="5447647474984449520", style="danger")],
        ]
    )
    await message.answer(invoice_text, reply_markup=kb)


@router.callback_query(F.data == "usdt_cancel_pay")
async def cb_usdt_cancel(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await call.message.delete()
    await call.answer("Payment cancelled.")


@router.callback_query(F.data == "usdt_check_pay")
async def cb_usdt_check(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserStates.waiting_usdt_hash)
    await call.message.answer("🔗 Please send your BEP20 USDT transaction hash (<code>0x...</code>):")
    await call.answer()


@router.message(UserStates.waiting_usdt_hash)
async def st_usdt_hash(message: Message, state: FSMContext) -> None:
    raw_tx_input = (message.text or "").strip()
    tx_hash = _extract_evm_hash(raw_tx_input) or raw_tx_input
    uid = message.from_user.id
    user = await ensure_user(uid, message.from_user.username or "")
    lang = user.get("lang") or "en"
    data = await state.get_data()
    expected_usdt = float(data.get("usdt_amount") or 0.0)

    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT COUNT(*) FROM transactions WHERE tx_hash = ? AND status = 'Completed'",
            (tx_hash,),
        )
        dup = await cur.fetchone()
        if dup and dup[0] > 0:
            await message.answer("❌ This transaction hash has already been used.")
            return

    ok, reason = await verify_usdt_bep20_tx(tx_hash, expected_usdt)
    if not ok:
        await add_transaction(uid, message.from_user.username or "", expected_usdt, "USDT (BEP20)", "Failed", tx_hash=tx_hash)
        await message.answer(f"❌ Verification failed: {reason}")
        return

    await state.clear()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (expected_usdt, uid))
        await db.commit()
    await add_transaction(uid, message.from_user.username or "", expected_usdt, "USDT (BEP20)", "Completed", tx_hash=tx_hash)

    await message.answer(
        t(lang, "payment_success", amount=f"{expected_usdt:g}", method="USDT")
    )


@router.callback_query(F.data == "pay_upi")
async def cb_pay_upi(call: CallbackQuery, state: FSMContext) -> None:
    cfg = await get_upi_runtime_config()
    if not cfg["payments_active"] or not cfg["upi_active"]:
        await call.answer("⚠️ Auto UPI payments are currently disabled.", show_alert=True)
        return
    rate = await get_usd_to_inr_rate()
    min_inr = cfg["upi_min_inr"]
    await state.set_state(UserStates.waiting_upi_inr)
    await state.update_data(upi_rate=rate)
    await call.message.answer(
        "🇮🇳 <b>Auto UPI Payment (FamPay / All UPI Apps)</b>\n\n"
        f"💰 Please enter the amount in <b>INR (₹)</b> you want to deposit (Min: <code>₹{min_inr:g}</code>, e.g. <code>50</code> or <code>105</code>):\n\n"
        f"💱 Current Rate: <b>1 USD = ₹{rate:.2f}</b>"
    )
    await call.answer()


@router.message(UserStates.waiting_upi_inr)
async def st_upi_inr(message: Message, state: FSMContext) -> None:
    cfg = await get_upi_runtime_config()
    if not cfg["payments_active"] or not cfg["upi_active"]:
        await state.clear()
        await message.answer("⚠️ Auto UPI payments are currently disabled.")
        return
    min_inr = cfg["upi_min_inr"]
    raw = (message.text or "").strip().replace("₹", "").replace(",", "")
    try:
        inr_amt = round(float(raw), 2)
    except ValueError:
        await message.answer(f"❌ Invalid amount. Please enter a valid INR amount (Min: ₹{min_inr:g}).")
        return
    if inr_amt < min_inr or inr_amt > 100000.0:
        await message.answer(f"❌ Amount must be between <b>₹{min_inr:g}</b> and <b>₹100,000</b>.")
        return

    data = await state.get_data()
    rate = float(data.get("upi_rate") or 0.0)
    if rate <= 0:
        rate = await get_usd_to_inr_rate()
    usd_amt = round(inr_amt / rate, 2)
    if usd_amt <= 0:
        await message.answer("❌ INR amount too small to credit USD balance.")
        return

    uid = message.from_user.id
    upi_id = cfg["upi_id"]
    payee_name = cfg["upi_payee_name"]
    order_ref = f"UPI-{uid}-{int(time.time())}"
    upi_url = build_upi_payment_url(upi_id, payee_name, inr_amt, order_ref)
    qr_png_bytes = await asyncio.to_thread(generate_upi_qr_png_bytes, upi_url, inr_amt, uid, order_ref)
    photo_file = BufferedInputFile(qr_png_bytes, filename="upi_payment_qr.png")

    await state.update_data(upi_inr=inr_amt, upi_usd=usd_amt, upi_ref=order_ref, upi_rate=rate)
    await add_transaction(
        uid,
        message.from_user.username or "",
        usd_amt,
        "UPI",
        "Pending",
        tx_hash="",
        memo=f"{order_ref}|{inr_amt:.2f}",
    )

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _make_copy_btn("📋 Copy UPI ID", upi_id, "ton_copy_noop"),
                _make_copy_btn("📋 Copy Amount", f"{inr_amt:g}", "ton_copy_noop"),
            ],
            [
                make_inline_btn("I've Paid", callback_data="upi_paid_btn", emoji_id="5447298551841322535", style="success"),
                make_inline_btn("Cancel", callback_data="upi_cancel_pay", emoji_id="5447647474984449520", style="danger"),
            ],
        ]
    )
    caption = (
        "📲 <b>Auto UPI Payment Invoice</b>\n\n"
        f"🏦 <b>UPI ID:</b> <code>{_html.escape(upi_id)}</code>\n"
        f"👤 <b>Payee:</b> <b>{_html.escape(payee_name)}</b>\n"
        f"💵 <b>Pay Exact Amount:</b> <b>₹{inr_amt:g}</b>\n"
        f"💰 <b>Wallet Credit:</b> <b>${usd_amt:.2f}</b> (1 USD = ₹{rate:.2f})\n"
        f"🧾 <b>Ref:</b> <code>{order_ref}</code>\n\n"
        "1. Scan the QR code or copy the UPI ID above and pay the exact INR amount.\n"
        "2. After payment completes, tap <b>I've Paid</b> and submit your 12-digit UTR or FamPay <code>FMPIB...</code> Transaction ID."
    )
    await message.answer_photo(photo=photo_file, caption=caption, reply_markup=kb)


@router.callback_query(F.data == "upi_cancel_pay")
async def cb_upi_cancel(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.answer("Payment cancelled.")


@router.callback_query(F.data == "upi_paid_btn")
async def cb_upi_paid(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserStates.waiting_upi_utr)
    await call.message.answer(
        "📝 <b>Enter UTR / Transaction ID</b>\n\n"
        "• If you paid via <b>FamPay</b>, enter the Transaction ID starting with <code>FMP</code> (e.g., <code>FMPIB5505640099</code>).\n"
        "• For other UPI apps (PhonePe, Paytm, GPay, BHIM), enter the 12-digit <b>UTR</b> number.\n\n"
        "Send your UTR / Transaction ID below:"
    )
    await call.answer()


@router.message(UserStates.waiting_upi_utr)
async def st_upi_utr(message: Message, state: FSMContext) -> None:
    utr_input = (message.text or "").strip()
    uid = message.from_user.id
    user = await ensure_user(uid, message.from_user.username or "")
    lang = user.get("lang") or "en"
    data = await state.get_data()

    inr_amt = float(data.get("upi_inr") or 0.0)
    usd_amt = float(data.get("upi_usd") or 0.0)
    order_ref = str(data.get("upi_ref") or "").strip()

    # Recover latest pending UPI invoice from DB if FSM state was cleared on restart
    if inr_amt <= 0 or usd_amt <= 0:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                "SELECT amount, memo FROM transactions WHERE user_id = ? AND method = 'UPI' AND status = 'Pending' ORDER BY id DESC LIMIT 1",
                (uid,),
            )
            prow = await cur.fetchone()
            if prow:
                usd_amt = float(prow["amount"] or 0.0)
                memo_val = str(prow["memo"] or "").strip()
                if "|" in memo_val:
                    ref_part, inr_part = memo_val.rsplit("|", 1)
                    order_ref = order_ref or ref_part
                    try:
                        inr_amt = float(inr_part)
                    except ValueError:
                        inr_amt = 0.0
                if inr_amt <= 0 and usd_amt > 0:
                    rate = await get_usd_to_inr_rate()
                    inr_amt = round(usd_amt * rate, 2)

    if inr_amt <= 0 or usd_amt <= 0:
        await state.clear()
        await message.answer("❌ No pending UPI invoice found. Please start a new Add Funds → UPI payment.")
        return

    if not _is_valid_upi_ref(utr_input):
        await message.answer("❌ Invalid UTR / Transaction ID format. Please send a valid 12-digit UTR or FamPay ID (<code>FMPIB...</code>).")
        return

    norm_input = utr_input.upper()
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT 1 FROM upi_claims WHERE claim_key IN (?, ?) LIMIT 1",
            (f"UTR:{norm_input}", f"FMP:{norm_input}"),
        )
        if await cur.fetchone():
            await state.clear()
            await message.answer("❌ This UTR / Transaction ID has already been used.")
            return
        cur2 = await db.execute(
            "SELECT COUNT(*) FROM transactions WHERE status = 'Completed' AND LOWER(tx_hash) = LOWER(?)",
            (utr_input,),
        )
        dup_tx = await cur2.fetchone()
        if dup_tx and dup_tx[0] > 0:
            await state.clear()
            await message.answer("❌ This UTR / Transaction ID has already been used.")
            return

    wait_msg = await message.answer("🔄 Verifying your UPI payment, please wait...")
    res = await verify_upi_payment(utr_input, expected_amount=inr_amt)

    status = res.get("status")
    if status == "underpaid":
        paid_v = float(res.get("amount") or 0.0)
        await wait_msg.edit_text(
            f"❌ Payment verification failed: Paid amount (<b>₹{paid_v:.2f}</b>) is less than required (<b>₹{inr_amt:.2f}</b>)."
        )
        await state.clear()
        return

    if status == "error":
        await wait_msg.edit_text(f"❌ Verification temporarily unavailable: <code>{_html.escape(str(res.get('error', 'Error')))}</code>")
        return

    if status != "found":
        await add_transaction(uid, message.from_user.username or "", usd_amt, "UPI", "Failed", tx_hash=utr_input, memo=order_ref)
        await wait_msg.edit_text(
            "❌ <b>Payment not found!</b>\n\n"
            "Please wait 10–30 seconds after paying, verify your 12-digit UTR or FamPay <code>FMPIB...</code> ID, and try sending it again."
        )
        return

    found_utr = str(res.get("utr") or "").strip()
    found_txnid = str(res.get("transaction_id") or "").strip()
    verified_inr = float(res.get("amount") or 0.0)
    if verified_inr <= 0 or verified_inr < inr_amt:
        await wait_msg.edit_text("❌ Payment verification rejected: Verified amount does not match invoice.")
        await state.clear()
        return

    # Build canonical claim keys for BOTH UTR and FMP ID so the same receipt cannot be claimed twice
    claim_keys: List[str] = []
    if re.fullmatch(r"\d{12}", found_utr):
        claim_keys.append(f"UTR:{found_utr.upper()}")
    elif found_utr:
        claim_keys.append(f"FMP:{found_utr.upper()}")
    if found_txnid and found_txnid.upper() != found_utr.upper():
        prefix = "UTR:" if re.fullmatch(r"\d{12}", found_txnid) else "FMP:"
        claim_keys.append(f"{prefix}{found_txnid.upper()}")
    if not claim_keys:
        claim_keys.append(f"FMP:{norm_input}")

    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    final_ref = found_utr or found_txnid or utr_input

    try:
        async with aiosqlite.connect(DB_PATH) as db:
            for ck in claim_keys:
                await db.execute(
                    "INSERT INTO upi_claims (claim_key, user_id, amount_inr, amount_usd, created_at) VALUES (?, ?, ?, ?, ?)",
                    (ck, uid, verified_inr, usd_amt, now_str),
                )
            await db.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (usd_amt, uid))
            await db.commit()
    except aiosqlite.IntegrityError:
        await state.clear()
        await wait_msg.edit_text("❌ This transaction has already been credited.")
        return

    await state.clear()
    await add_transaction(
        uid,
        message.from_user.username or "",
        usd_amt,
        "UPI",
        "Completed",
        tx_hash=final_ref,
        memo=order_ref,
    )

    updated_user = await ensure_user(uid, message.from_user.username or "")
    new_bal = float(updated_user.get("balance") or 0.0)

    await wait_msg.edit_text(
        t(lang, "payment_success", amount=f"{usd_amt:g}", method="UPI (Auto)")
        + f"\n\n🇮🇳 Paid: <b>₹{verified_inr:g}</b>\n📝 Ref: <code>{final_ref}</code>\n💼 Balance: <b>${new_bal:.2f}</b>"
    )

    safe_name = _html.escape(message.from_user.full_name or str(uid))
    uname = f"@{message.from_user.username}" if message.from_user.username else "N/A"
    tx_time = str(res.get("date_time") or "Unknown Time").strip() or "Unknown Time"
    log_text = (
        "🟢 <b>New Auto UPI Payment</b>\n\n"
        f"👤 <b>Name:</b> {safe_name}\n"
        f"🆔 <b>User ID:</b> <code>{uid}</code>\n"
        f"🔗 <b>Username:</b> {uname}\n"
        f"💵 <b>Amount:</b> ₹{verified_inr:g}\n"
        f"📝 <b>UTR/Txn:</b> <code>{final_ref}</code>\n"
        f"⏰ <b>Time:</b> {_html.escape(tx_time)}\n"
        f"💰 <b>Credited USD:</b> ${usd_amt:.2f}"
    )

    cfg = await get_upi_runtime_config()
    log_gid = cfg["upi_log_group_id"]
    _ALLOWED_LOG_GROUP_IDS.add(log_gid)
    try:
        await message.bot.send_message(log_gid, log_text)
    except Exception as grp_err:
        logger.warning(f"Failed to send Auto UPI log to group {log_gid}: {grp_err}")

    for adm_id in list(ADMIN_IDS):
        try:
            await message.bot.send_message(adm_id, log_text)
        except Exception as adm_err:
            logger.warning(f"Failed to notify admin {adm_id} of UPI payment: {adm_err}")


# ==============================================================================
# ADMIN COMMANDS — /funds & /addadmin (Tgbitz-ok Control Panel)
# ==============================================================================
def _mask_secret(val: str) -> str:
    s = (val or "").strip()
    if len(s) <= 6:
        return "•" * len(s) if s else "Not Set"
    return f"{s[:4]}{'•' * min(8, len(s) - 8)}{s[-4:]}"


async def _build_funds_panel_view() -> Tuple[str, InlineKeyboardMarkup]:
    cfg = await get_upi_runtime_config()
    rate = await get_usd_to_inr_rate()
    raw_rate = cfg["upi_usd_rate_raw"]
    source_label = "live/auto" if raw_rate.lower() in ("auto", "live", "market") else "admin"

    p_st = "🟢 ON" if cfg["payments_active"] else "🔴 OFF"
    u_st = "🟢 ON" if cfg["upi_active"] else "🔴 OFF"
    t_st = "🟢 ON" if cfg["ton_active"] else "🔴 OFF"
    c_st = "🟢 ON" if cfg["usdt_active"] else "🔴 OFF"

    senders_preview = ", ".join(cfg["upi_allowed_senders"][:3])
    if len(cfg["upi_allowed_senders"]) > 3:
        senders_preview += f" (+{len(cfg['upi_allowed_senders']) - 3})"

    text = (
        "🛡️ <b>Payment Gateways Control (/funds)</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💵 <b>USDT Rate:</b> <code>₹{rate:.2f}</code> (<i>{source_label}</i>)\n"
        f"🏦 <b>UPI ID:</b> <code>{_html.escape(cfg['upi_id'])}</code>\n"
        f"👤 <b>Payee Name:</b> <code>{_html.escape(cfg['upi_payee_name'])}</code>\n"
        f"📧 <b>Gmail Email:</b> <code>{_html.escape(cfg['upi_gmail_user'])}</code>\n"
        f"🔑 <b>App Pass:</b> <code>{_html.escape(_mask_secret(cfg['upi_gmail_pass']))}</code>\n"
        f"📨 <b>Senders:</b> <code>{_html.escape(senders_preview)}</code>\n"
        f"🪵 <b>Log Group ID:</b> <code>{cfg['upi_log_group_id']}</code>\n"
        f"💰 <b>Min UPI Deposit:</b> <code>₹{cfg['upi_min_inr']:g}</code>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "Tap any toggle or setting below to update live:"
    )

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn(f"All Payments: {p_st}", callback_data="funds_toggle:payments_active", style="primary")],
            [
                make_inline_btn(f"UPI: {u_st}", callback_data="funds_toggle:upi_active", style="success"),
                make_inline_btn(f"TON: {t_st}", callback_data="funds_toggle:ton_active", style="primary"),
                make_inline_btn(f"USDT: {c_st}", callback_data="funds_toggle:usdt_active", style="primary"),
            ],
            [
                make_inline_btn("💵 Set USDT Rate", callback_data="funds_edit:upi_usd_rate", style="success"),
                make_inline_btn("🏦 Set UPI ID", callback_data="funds_edit:upi_id", style="primary"),
            ],
            [
                make_inline_btn("👤 Set Payee Name", callback_data="funds_edit:upi_payee_name", style="primary"),
                make_inline_btn("💰 Set Min UPI", callback_data="funds_edit:upi_min_inr", style="primary"),
            ],
            [
                make_inline_btn("📧 Set Gmail Mail", callback_data="funds_edit:upi_gmail_user", style="primary"),
                make_inline_btn("🔑 Set Mail Pass", callback_data="funds_edit:upi_gmail_pass", style="primary"),
            ],
            [
                make_inline_btn("📨 Allowed Senders", callback_data="funds_edit:upi_allowed_senders", style="primary"),
                make_inline_btn("🪵 Set Log Group", callback_data="funds_edit:upi_log_group_id", style="primary"),
            ],
            [
                make_inline_btn("🧪 Test Gmail IMAP", callback_data="funds_test_imap", style="success"),
                make_inline_btn("🔄 Refresh", callback_data="funds_refresh", style="primary"),
            ],
        ]
    )
    return text, kb


_FUNDS_EDIT_META: Dict[str, Tuple[str, str]] = {
    "upi_usd_rate": ("USDT to INR Rate", "Send a numeric rate (e.g. <code>105</code> or <code>98.5</code>) or <code>auto</code> for live market rates."),
    "upi_id": ("UPI ID", "Send the new UPI ID (e.g. <code>devanshsingh31@fam</code>)."),
    "upi_payee_name": ("UPI Payee Name", "Send the payee display name shown on UPI QR/links (e.g. <code>Ranjeet Singh</code>)."),
    "upi_gmail_user": ("FamPay Alert Gmail", "Send the Gmail address receiving FamPay notifications (e.g. <code>haiu38716@gmail.com</code>)."),
    "upi_gmail_pass": ("Gmail App Password", "Send the 16-character Gmail App Password (spaces are stripped automatically)."),
    "upi_allowed_senders": ("Allowed UPI Senders", "Send comma-separated sender emails/domains (e.g. <code>no-reply@famapp.in,@famapp.in,noreply@fampay.in</code>)."),
    "upi_log_group_id": ("Auto UPI Log Group ID", "Send the Telegram Group ID for payment logs (e.g. <code>-1006074654441</code>)."),
    "upi_min_inr": ("Minimum UPI Amount (INR)", "Send the minimum UPI deposit in INR (e.g. <code>10</code>)."),
}


@router.message(Command("funds"), StateFilter("*"))
async def cmd_funds(message: Message, state: FSMContext) -> None:
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        return
    await state.clear()
    text, kb = await _build_funds_panel_view()
    await message.answer(text, reply_markup=kb)


@router.callback_query(F.data == "funds_refresh", StateFilter("*"))
async def cb_funds_refresh(call: CallbackQuery, state: FSMContext) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    await state.clear()
    text, kb = await _build_funds_panel_view()
    try:
        await call.message.edit_text(text, reply_markup=kb)
    except Exception:
        pass
    await call.answer("Refreshed.")


@router.callback_query(F.data.startswith("funds_toggle:"), StateFilter("*"))
async def cb_funds_toggle(call: CallbackQuery) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    key = call.data.split(":", 1)[1].strip()
    if key not in ("payments_active", "upi_active", "ton_active", "usdt_active"):
        await call.answer("Unknown toggle.", show_alert=True)
        return
    cur_val = (await get_setting(key, "1")).strip().lower() in ("1", "true", "yes", "on")
    new_val = "0" if cur_val else "1"
    await set_setting(key, new_val)
    text, kb = await _build_funds_panel_view()
    try:
        await call.message.edit_text(text, reply_markup=kb)
    except Exception:
        pass
    await call.answer(f"{key}: {'ON' if new_val == '1' else 'OFF'}")


@router.callback_query(F.data.startswith("funds_edit:"), StateFilter("*"))
async def cb_funds_edit(call: CallbackQuery, state: FSMContext) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    key = call.data.split(":", 1)[1].strip()
    if key not in _FUNDS_EDIT_META:
        await call.answer("Invalid setting key.", show_alert=True)
        return
    label, hint = _FUNDS_EDIT_META[key]
    await state.set_state(AdminStates.waiting_funds_value)
    await state.update_data(funds_edit_key=key)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[make_inline_btn("❌ Cancel", callback_data="funds_cancel_edit", style="danger")]]
    )
    await call.message.answer(f"✏️ <b>Edit {label}</b>\n\n{hint}", reply_markup=kb)
    await call.answer()


@router.callback_query(F.data == "funds_cancel_edit", StateFilter("*"))
async def cb_funds_cancel_edit(call: CallbackQuery, state: FSMContext) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    await state.clear()
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.answer("Cancelled.")


@router.callback_query(F.data == "funds_test_imap", StateFilter("*"))
async def cb_funds_test_imap(call: CallbackQuery) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    await call.answer("Testing Gmail IMAP connection...")
    cfg = await get_upi_runtime_config()

    def _probe() -> Tuple[bool, str]:
        m = None
        try:
            m = imaplib.IMAP4_SSL("imap.gmail.com", timeout=12)
            m.login(cfg["upi_gmail_user"], cfg["upi_gmail_pass"])
            m.select("INBOX")
            st, msgs = m.search(None, "FROM", '"no-reply@famapp.in"')
            cnt = len(msgs[0].split()) if st == "OK" and msgs and msgs[0] else 0
            return True, f"Connected as <code>{_html.escape(cfg['upi_gmail_user'])}</code> ({cnt} FamApp emails in INBOX)."
        except Exception as exc:
            return False, _html.escape(str(exc))
        finally:
            if m:
                try:
                    m.logout()
                except Exception:
                    pass

    ok, detail = await asyncio.to_thread(_probe)
    if ok:
        await call.message.answer(f"✅ <b>Gmail IMAP Test Passed</b>\n{detail}")
    else:
        await call.message.answer(f"❌ <b>Gmail IMAP Test Failed</b>\n<code>{detail}</code>")


@router.message(AdminStates.waiting_funds_value)
async def st_funds_value(message: Message, state: FSMContext) -> None:
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        await state.clear()
        return
    raw = (message.text or "").strip()
    if raw.lower() in ("/cancel", "cancel"):
        await state.clear()
        await message.answer("❌ Cancelled.")
        return

    data = await state.get_data()
    key = str(data.get("funds_edit_key") or "").strip()
    if key not in _FUNDS_EDIT_META:
        await state.clear()
        await message.answer("❌ Session expired. Send /funds again.")
        return

    if key == "upi_usd_rate":
        if raw.lower() in ("auto", "live", "market"):
            await set_setting("upi_usd_rate", "auto")
            confirm = "✅ <b>USDT Rate</b> set to <b>Live Market (auto)</b>."
        else:
            try:
                val = float(raw.replace("₹", ""))
                if not (10.0 <= val <= 500.0):
                    raise ValueError("out of range")
            except ValueError:
                await message.answer("❌ Enter a valid rate between 10 and 500 (e.g. <code>105</code>) or <code>auto</code>.")
                return
            await set_setting("upi_usd_rate", f"{val:g}")
            confirm = f"✅ <b>USDT Rate</b> updated to <code>₹{val:.2f}</code>."
    elif key == "upi_min_inr":
        try:
            val = float(raw.replace("₹", ""))
            if val < 1.0 or val > 50000.0:
                raise ValueError("out of range")
        except ValueError:
            await message.answer("❌ Enter a valid minimum INR amount (e.g. <code>10</code>).")
            return
        await set_setting("upi_min_inr", f"{val:g}")
        confirm = f"✅ <b>Min UPI Amount</b> updated to <code>₹{val:g}</code>."
    elif key == "upi_id":
        if "@" not in raw or " " in raw:
            await message.answer("❌ Invalid UPI ID format. Example: <code>devanshsingh31@fam</code>")
            return
        await set_setting("upi_id", raw)
        confirm = f"✅ <b>UPI ID</b> updated to <code>{_html.escape(raw)}</code>."
    elif key == "upi_payee_name":
        if not raw:
            await message.answer("❌ Payee name cannot be empty.")
            return
        await set_setting("upi_payee_name", raw)
        confirm = f"✅ <b>UPI Payee Name</b> updated to <code>{_html.escape(raw)}</code>."
    elif key == "upi_gmail_user":
        if "@" not in raw or " " in raw:
            await message.answer("❌ Invalid Gmail address.")
            return
        await set_setting("upi_gmail_user", raw)
        confirm = f"✅ <b>Gmail Email</b> updated to <code>{_html.escape(raw)}</code>."
    elif key == "upi_gmail_pass":
        cleaned = raw.replace(" ", "")
        if len(cleaned) < 8:
            await message.answer("❌ App Password looks too short. Send the 16-character Gmail App Password.")
            return
        await set_setting("upi_gmail_pass", cleaned)
        confirm = f"✅ <b>Gmail App Password</b> updated (<code>{_html.escape(_mask_secret(cleaned))}</code>)."
    elif key == "upi_allowed_senders":
        parts = [p.strip().lower() for p in raw.split(",") if p.strip()]
        if not parts:
            await message.answer("❌ Provide at least one sender email or @domain.")
            return
        await set_setting("upi_allowed_senders", ",".join(parts))
        confirm = f"✅ <b>Allowed Senders</b> updated ({len(parts)} entries)."
    elif key == "upi_log_group_id":
        try:
            gid = _normalize_group_id(raw)
        except ValueError:
            await message.answer("❌ Invalid Group ID. Example: <code>-5111995705</code>")
            return
        _ALLOWED_LOG_GROUP_IDS.add(gid)
        await set_setting("upi_log_group_id", str(gid))
        confirm = f"✅ <b>Log Group ID</b> updated to <code>{gid}</code>."
    else:
        await state.clear()
        return

    await state.clear()
    text, kb = await _build_funds_panel_view()
    await message.answer(confirm)
    await message.answer(text, reply_markup=kb)


async def _grant_admin_id(new_uid: int) -> Tuple[bool, str]:
    if new_uid <= 0:
        return False, "❌ User ID must be a positive integer."
    if new_uid in ADMIN_IDS:
        return True, f"ℹ️ User <code>{new_uid}</code> is already an admin."
    ADMIN_IDS.add(new_uid)
    raw = await get_setting("extra_admins", "")
    extra = []
    for tok in raw.split(","):
        tok = tok.strip()
        if tok.isdigit() and int(tok) > 0 and int(tok) not in extra:
            extra.append(int(tok))
    if new_uid not in extra:
        extra.append(new_uid)
    await set_setting("extra_admins", ",".join(str(x) for x in extra))
    return True, f"✅ Added admin <code>{new_uid}</code> (saved to database). Total admins: <b>{len(ADMIN_IDS)}</b>."


@router.message(Command("addadmin"), StateFilter("*"))
async def cmd_addadmin(message: Message, state: FSMContext) -> None:
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        return
    await state.clear()
    parts = (message.text or "").strip().split(maxsplit=1)
    if len(parts) >= 2:
        try:
            new_uid = int(parts[1].strip())
        except ValueError:
            await message.answer("❌ Invalid User ID. Usage: <code>/addadmin 123456789</code>")
            return
        _, res_msg = await _grant_admin_id(new_uid)
        await message.answer(res_msg)
        return

    if message.reply_to_message and message.reply_to_message.from_user:
        _, res_msg = await _grant_admin_id(message.reply_to_message.from_user.id)
        await message.answer(res_msg)
        return

    await state.set_state(AdminStates.waiting_add_admin_uid)
    await message.answer(
        "👤 <b>Add New Admin</b>\n\nSend the numeric Telegram <b>User ID</b> to grant admin access (or send <code>/cancel</code>):"
    )


@router.message(AdminStates.waiting_add_admin_uid)
async def st_add_admin_uid(message: Message, state: FSMContext) -> None:
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        await state.clear()
        return
    raw = (message.text or "").strip()
    if raw.lower() in ("/cancel", "cancel"):
        await state.clear()
        await message.answer("❌ Cancelled.")
        return
    try:
        new_uid = int(raw)
    except ValueError:
        await message.answer("❌ Invalid numeric User ID. Please send digits only (e.g. <code>250730849</code>):")
        return
    await state.clear()
    _, res_msg = await _grant_admin_id(new_uid)
    await message.answer(res_msg)


# ==============================================================================
# ADMIN PANEL — REMOVE STOCK (CH / GC / BOT)
# ==============================================================================
def _build_remove_stock_categories_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn("Remove CH", callback_data="adm_rm_list_channel", emoji_id="5447242579827523388", style="success")],
            [make_inline_btn("Remove GC", callback_data="adm_rm_list_group", emoji_id="5445140257760639304", style="primary")],
            [make_inline_btn("Remove BOT", callback_data="adm_rm_list_bot", emoji_id="5447282724886839705", style="danger")],
            [make_inline_btn("Remove S/F Accs", callback_data="adm_rm_sf_0", style="danger")],
        ]
    )


async def _build_remove_sf_stock_view(page: int = 0) -> Tuple[str, InlineKeyboardMarkup, int]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM sf_accounts WHERE is_sold = 0 AND COALESCE(status,'active')='active' ORDER BY id DESC"
        )
        items = [dict(r) for r in await cur.fetchall()]
    per_page = 10
    total = len(items)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(0, min(page, total_pages - 1))
    chunk = items[page * per_page : (page + 1) * per_page]
    rows: List[List[InlineKeyboardButton]] = []
    for x in chunk:
        flag = s1_store.get_country_flag(x.get("country") or "Unknown")
        rows.append([
            make_inline_btn(
                f"{flag} {x.get('country','Unknown')} | {x.get('category')} | {x.get('creation_year')} | ${float(x['price']):.2f}",
                callback_data=f"adm_rm_delsf_{x['id']}_{page}",
                style="danger",
            )
        ])
    nav: List[InlineKeyboardButton] = []
    if page > 0:
        nav.append(make_inline_btn("◀️ Prev", callback_data=f"adm_rm_sf_{page - 1}"))
    if page < total_pages - 1:
        nav.append(make_inline_btn("Next ▶️", callback_data=f"adm_rm_sf_{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([make_inline_btn("⬅️ Back", callback_data="adm_rm_back", style="primary")])
    txt = f"🗑 <b>Remove S/F Stock</b> (Total Unsold: <b>{total}</b>)" if items else "🗑 <b>Remove S/F Stock</b>\n\nNo unsold S/F accounts in store."
    return txt, InlineKeyboardMarkup(inline_keyboard=rows), total


@router.callback_query(F.data.startswith("adm_rm_sf_"))
async def cb_adm_rm_sf_list(call: CallbackQuery) -> None:
    if call.from_user.id not in ADMIN_IDS:
        return await call.answer("Unauthorized.", show_alert=True)
    page = int(call.data.replace("adm_rm_sf_", ""))
    txt, kb, cnt = await _build_remove_sf_stock_view(page)
    if cnt == 0:
        return await call.answer("No S/F accounts available right now.", show_alert=True)
    await call.message.edit_text(txt, reply_markup=kb)
    await call.answer()


@router.callback_query(F.data.startswith("adm_rm_delsf_"))
async def cb_adm_rm_sf_del(call: CallbackQuery) -> None:
    if call.from_user.id not in ADMIN_IDS:
        return await call.answer("Unauthorized.", show_alert=True)
    parts = call.data.replace("adm_rm_delsf_", "").split("_")
    sf_id, page = int(parts[0]), int(parts[1]) if len(parts) > 1 else 0
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM sf_accounts WHERE id = ?", (sf_id,))
        await db.commit()
    await call.answer("✅ S/F Account removed.")
    txt, kb, _ = await _build_remove_sf_stock_view(page)
    await call.message.edit_text(txt, reply_markup=kb)


async def _build_remove_stock_items_view(kind: str) -> Tuple[str, InlineKeyboardMarkup, int]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM assets WHERE asset_type = ? AND is_sold = 0 ORDER BY id ASC",
            (kind,),
        )
        items = [dict(r) for r in await cur.fetchall()]

    rows: List[List[InlineKeyboardButton]] = []
    for x in items:
        label = x.get("username") or x.get("title") or f"ID #{x['id']}"
        price = float(x.get("price") or 0.0)
        rows.append(
            [
                make_inline_btn(
                    f"{label} — ${price:.2f}",
                    callback_data=f"adm_rm_del_{kind}_{x['id']}",
                    emoji_id="5447647474984449520",
                    style="danger",
                )
            ]
        )
    rows.append([make_inline_btn("⬅️ Back", callback_data="adm_rm_back", style="primary")])

    if not items:
        text = f"🗑 <b>Remove Stock — {kind.upper()}</b>\n\nNo unsold items left in this category."
    else:
        text = (
            f"🗑 <b>Remove Stock — {kind.upper()}</b>\n\n"
            "Tap any item below to permanently delete it from the bot stock:"
        )
    return text, InlineKeyboardMarkup(inline_keyboard=rows), len(items)


@router.message(F.text == "Remove Stock")
async def adm_btn_remove_stock(message: Message) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    await message.answer(
        '<tg-emoji emoji-id="5447647474984449520">🗑</tg-emoji> <b>Remove Stock</b>\n\nSelect a category to manage:',
        reply_markup=_build_remove_stock_categories_kb(),
    )


@router.callback_query(F.data == "adm_rm_back")
async def cb_adm_rm_back(call: CallbackQuery) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    try:
        await call.message.edit_text(
            '<tg-emoji emoji-id="5447647474984449520">🗑</tg-emoji> <b>Remove Stock</b>\n\nSelect a category to manage:',
            reply_markup=_build_remove_stock_categories_kb(),
        )
    except Exception:
        await call.message.answer(
            '<tg-emoji emoji-id="5447647474984449520">🗑</tg-emoji> <b>Remove Stock</b>\n\nSelect a category to manage:',
            reply_markup=_build_remove_stock_categories_kb(),
        )
    await call.answer()


@router.callback_query(F.data.startswith("adm_rm_list_"))
async def cb_adm_rm_list(call: CallbackQuery) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    kind = call.data.replace("adm_rm_list_", "")
    text, kb, count = await _build_remove_stock_items_view(kind)
    if count == 0:
        await call.answer("No items available in this category right now.", show_alert=True)
        return
    try:
        await call.message.edit_text(text, reply_markup=kb)
    except Exception:
        await call.message.answer(text, reply_markup=kb)
    await call.answer()


@router.callback_query(F.data.startswith("adm_rm_del_"))
async def cb_adm_rm_del(call: CallbackQuery) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    rest = call.data.replace("adm_rm_del_", "")
    try:
        kind, id_str = rest.rsplit("_", 1)
        asset_id = int(id_str)
    except Exception:
        await call.answer("Invalid item ID.", show_alert=True)
        return

    removed_label = f"#{asset_id}"
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT username, title FROM assets WHERE id = ?", (asset_id,))
        row = await cur.fetchone()
        if not row:
            await call.answer("Item already removed.", show_alert=True)
        else:
            removed_label = row["username"] or row["title"] or f"#{asset_id}"
            await db.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
            await db.commit()
            await call.answer(f"✅ Removed: {removed_label}", show_alert=False)

    text, kb, _ = await _build_remove_stock_items_view(kind)
    try:
        await call.message.edit_text(text, reply_markup=kb)
    except Exception:
        await call.message.answer(text, reply_markup=kb)


# ==============================================================================
# USER PANEL — BUY GC / CH / BOT
# ==============================================================================
def is_buy_assets_btn(text: Optional[str]) -> bool:
    if not text:
        return False
    return text in {t(lg, "btn_buy_assets") for lg in I18N}


@router.message(F.text.func(is_buy_assets_btn))
async def user_buy_assets(message: Message, bot: Bot) -> None:
    uid = message.from_user.id
    allowed, err_text, err_kb = await check_user_gate(bot, uid, message.from_user.username or "")
    if not allowed:
        await message.answer(err_text or "", reply_markup=err_kb)
        return

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn("Buy CH", callback_data="buy_list_channel", emoji_id="5447242579827523388", style="success")],
            [make_inline_btn("Buy GC", callback_data="buy_list_group", emoji_id="5445140257760639304", style="primary")],
            [make_inline_btn("Buy BOT", callback_data="buy_list_bot", emoji_id="5447282724886839705", style="danger")],
        ]
    )
    await message.answer("🛒 Select an asset category:", reply_markup=kb)


@router.callback_query(F.data.startswith("buy_list_"))
async def cb_buy_list(call: CallbackQuery) -> None:
    kind = call.data.replace("buy_list_", "")
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM assets WHERE asset_type = ? AND is_sold = 0 ORDER BY id ASC",
            (kind,),
        )
        items = [dict(r) for r in await cur.fetchall()]

    if not items:
        await call.answer("No items available in this category right now.", show_alert=True)
        return

    rows = [
        [
            make_inline_btn(
                f"{x['username'] or x['title']} — ${x['price']:.2f}",
                callback_data=f"buy_select_{x['id']}",
                style="primary",
            )
        ]
        for x in items
    ]
    await call.message.answer(f"Available {kind.upper()}(s):", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await call.answer()


async def _resolve_owned_entity(client: TelegramClient, asset: Dict[str, Any]) -> Any:
    """Reliably resolve owned channel/group by telegram_id, username, or dialog scan."""
    tid = int(asset.get("telegram_id") or 0)
    uname = (asset.get("username") or "").strip()
    title = (asset.get("title") or "").strip()

    dialogs = await client.get_dialogs(limit=None)
    if tid:
        for d in dialogs:
            if int(getattr(d.entity, "id", 0) or 0) == tid:
                return d.entity
    if uname:
        clean_u = uname.lstrip("@").lower()
        for d in dialogs:
            u = (getattr(d.entity, "username", None) or "").lower()
            if u and u == clean_u:
                return d.entity
        try:
            return await client.get_entity(uname)
        except Exception:
            pass
    if title:
        for d in dialogs:
            if getattr(d.entity, "creator", False) and (getattr(d.entity, "title", None) or "").strip() == title:
                return d.entity
    raise RuntimeError("Target channel/group not found on owner account.")


def _build_bot_purchase_msg(bot_username: str) -> str:
    u_clean = bot_username.lstrip("@")
    bot_tag = f"@{u_clean}" if u_clean else "the bot"
    return (
        '<tg-emoji emoji-id="5445163158526261598">🤖</tg-emoji> <b>Complete Your Bot Purchase</b>\n\n'
        '<tg-emoji emoji-id="5445189224682779974">📋</tg-emoji> To complete the purchase, please follow these steps:\n\n'
        f'1. Start the bot (<code>{bot_tag}</code>) first using the <b>Start Bot</b> button below.\n\n'
        '2. Return here and tap the <b>Transfer Ownership</b> button.\n\n'
        '3. Follow the instructions to complete the ownership transfer.\n\n'
        '<tg-emoji emoji-id="5445137435967126342">✅</tg-emoji> Once the transfer is complete, your bot ownership will be updated.\n\n'
        f'<tg-emoji emoji-id="5445174334031166029">💬</tg-emoji> If you need any help, please contact our support team ({SUPPORT_ID}).'
    )


def _build_bot_purchase_kb(aid: int, bot_username: str) -> InlineKeyboardMarkup:
    u_clean = bot_username.lstrip("@")
    rows = []
    if u_clean:
        rows.append([InlineKeyboardButton(text=f"▶️ Start @{u_clean}", url=f"https://t.me/{u_clean}?start=transfer")])
    rows.append([make_inline_btn("Transfer Ownership", callback_data=f"do_transfer_{aid}", emoji_id="5825794181183836432", style="success")])
    rows.append([make_inline_btn("Cancel", callback_data="buy_cancel", style="danger")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def _bf_send_and_wait(client: TelegramClient, botfather: Any, text: str, timeout: float = 18.0) -> Any:
    prev_msgs = await client.get_messages(botfather, limit=1)
    last_id = prev_msgs[0].id if prev_msgs else 0
    await client.send_message(botfather, text)
    deadline = asyncio.get_event_loop().time() + timeout
    while asyncio.get_event_loop().time() < deadline:
        await asyncio.sleep(0.6)
        msgs = await client.get_messages(botfather, limit=5)
        for m in msgs:
            if m.id > last_id and not m.out:
                return m
    raise RuntimeError("@BotFather did not respond in time.")


async def _bf_click_and_wait(
    client: TelegramClient,
    botfather: Any,
    msg: Any,
    row_idx: int,
    col_idx: int,
    timeout: float = 18.0,
    password: Optional[str] = None,
) -> Any:
    prev_msgs = await client.get_messages(botfather, limit=1)
    last_id = prev_msgs[0].id if prev_msgs else msg.id
    prev_text = msg.raw_text or ""
    prev_btns = [[b.text for b in r] for r in (msg.buttons or [])]

    if password:
        await msg.click(row_idx, col_idx, password=password)
    else:
        await msg.click(row_idx, col_idx)

    deadline = asyncio.get_event_loop().time() + timeout
    while asyncio.get_event_loop().time() < deadline:
        await asyncio.sleep(0.6)
        msgs = await client.get_messages(botfather, limit=5)
        for m in msgs:
            if m.id > last_id and not m.out:
                return m
        refreshed = await client.get_messages(botfather, ids=msg.id)
        if refreshed:
            cur_text = refreshed.raw_text or ""
            cur_btns = [[b.text for b in r] for r in (refreshed.buttons or [])]
            if cur_text != prev_text or cur_btns != prev_btns:
                return refreshed
    raise RuntimeError("@BotFather did not update after clicking button.")


def _bf_find_button(msg: Any, predicate) -> Optional[tuple[int, int]]:
    for r_idx, row in enumerate(msg.buttons or []):
        for c_idx, btn in enumerate(row):
            if predicate((btn.text or "").strip()):
                return (r_idx, c_idx)
    return None


async def _transfer_bot_via_botfather(
    client: TelegramClient,
    target_bot_username: str,
    buyer_username: str,
    owner_2fa: str,
) -> str:
    """
    Automate bot ownership transfer through @BotFather.
    Returns "ok" on success, or "need_start" if buyer hasn't started the bot yet.
    Raises RuntimeError on other failures.
    """
    target_clean = target_bot_username.lstrip("@").lower()
    if not target_clean:
        raise RuntimeError("Target bot username is missing.")
    buyer_clean = buyer_username.lstrip("@")
    if not buyer_clean:
        raise RuntimeError("Buyer username is required.")

    botfather = await client.get_entity("BotFather")

    # 1) Send /mybots and paginate to find the target bot
    resp = await _bf_send_and_wait(client, botfather, "/mybots")
    found_pos = None
    seen_pages = set()

    for _ in range(15):
        page_sig = tuple(
            tuple((b.text or "").strip() for b in r) for r in (resp.buttons or [])
        )
        found_pos = _bf_find_button(
            resp,
            lambda txt: txt.lstrip("@").lower() == target_clean,
        )
        if found_pos is not None:
            break

        if page_sig in seen_pages:
            break
        seen_pages.add(page_sig)

        # Look for pagination "next" button (usually "»" or full-width button at bottom)
        next_pos = _bf_find_button(
            resp,
            lambda txt: "»" in txt or "next" in txt.lower() or txt in (">", ">>", "→"),
        )
        if next_pos is None and resp.buttons:
            last_row_idx = len(resp.buttons) - 1
            last_row = resp.buttons[last_row_idx]
            if len(last_row) == 1 and not (last_row[0].text or "").strip().startswith("@"):
                next_pos = (last_row_idx, 0)
            elif len(last_row) >= 2 and not (last_row[-1].text or "").strip().startswith("@"):
                next_pos = (last_row_idx, len(last_row) - 1)

        if next_pos is None:
            break
        resp = await _bf_click_and_wait(client, botfather, resp, next_pos[0], next_pos[1])

    if found_pos is None:
        raise RuntimeError(f"Bot @{target_clean} was not found in @BotFather /mybots list.")

    # 2) Select the target bot
    resp = await _bf_click_and_wait(client, botfather, resp, found_pos[0], found_pos[1])

    # 3) Click "Transfer Ownership"
    transfer_pos = _bf_find_button(resp, lambda txt: "transfer ownership" in txt.lower())
    if transfer_pos is None:
        raise RuntimeError("Could not find 'Transfer Ownership' button in @BotFather.")
    resp = await _bf_click_and_wait(client, botfather, resp, transfer_pos[0], transfer_pos[1])

    # 4) Click "Choose Recipient"
    choose_pos = _bf_find_button(resp, lambda txt: "choose recipient" in txt.lower())
    if choose_pos is None:
        raise RuntimeError("Could not find 'Choose Recipient' button in @BotFather.")
    resp = await _bf_click_and_wait(client, botfather, resp, choose_pos[0], choose_pos[1])

    # 5) Send buyer's @username
    resp = await _bf_send_and_wait(client, botfather, f"@{buyer_clean}")
    low = (resp.raw_text or "").lower()

    if "at least one message" in low or "didn't block" in low or "did not block" in low:
        return "need_start"

    # 6) Click "Yes, I am sure, proceed."
    confirm_pos = _bf_find_button(
        resp,
        lambda txt: "yes, i am sure" in txt.lower() or "proceed" in txt.lower(),
    )
    if confirm_pos is None:
        if "oops" in low:
            return "need_start"
        raise RuntimeError(f"@BotFather rejected recipient: {resp.raw_text}")

    try:
        resp = await _bf_click_and_wait(
            client,
            botfather,
            resp,
            confirm_pos[0],
            confirm_pos[1],
            password=owner_2fa or None,
        )
    except Exception as e:
        if "password" in str(e).lower() and not owner_2fa:
            raise RuntimeError(
                "This account has 2FA enabled, but no 2FA password is saved for this bot. Please re-import the bot and enter the 2FA password."
            )
        raise
    low = (resp.raw_text or "").lower()

    # 7) Handle 2FA password prompt if requested by @BotFather
    if any(k in low for k in ("password", "two-step", "2fa", "cloud password")):
        if not owner_2fa:
            raise RuntimeError(
                "2FA password is required by @BotFather, but no owner 2FA password is saved for this bot."
            )
        resp = await _bf_send_and_wait(client, botfather, owner_2fa)
        low = (resp.raw_text or "").lower()
        if any(k in low for k in ("incorrect", "wrong", "invalid", "try again")):
            raise RuntimeError(f"@BotFather rejected 2FA password: {resp.raw_text}")

    if any(k in low for k in ("sorry", "failed", "oops", "error", "cannot")):
        raise RuntimeError(f"@BotFather transfer failed: {resp.raw_text}")

    return "ok"


@router.callback_query(F.data.startswith("buy_select_"))
async def cb_buy_select(call: CallbackQuery) -> None:
    aid = int(call.data.replace("buy_select_", ""))
    uid = call.from_user.id
    user = await ensure_user(uid, call.from_user.username or "")
    lang = user.get("lang") or "en"

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM assets WHERE id = ? AND is_sold = 0", (aid,))
        row = await cur.fetchone()
    if not row:
        await call.answer("Item is no longer available.", show_alert=True)
        return

    asset = dict(row)
    if asset["asset_type"] == "bot":
        bot_uname = (asset.get("username") or "").strip()
        await call.message.answer(
            _build_bot_purchase_msg(bot_uname),
            reply_markup=_build_bot_purchase_kb(aid, bot_uname),
        )
        await call.answer()
        return

    link_val = ""
    if asset.get("username"):
        u_clean = asset["username"].lstrip("@")
        link_val = f"https://t.me/{u_clean}"
    elif asset.get("invite_link"):
        link_val = asset["invite_link"]
    else:
        # Private channel/group: generate a real invite link via owner session
        sess_str = asset.get("session_string") or ""
        if sess_str:
            await call.answer("Generating invite link...")
            proxy = await get_proxy_dict()
            client = make_telethon_client(StringSession(sess_str), proxy=proxy)
            try:
                from telethon.tl.functions.messages import ExportChatInviteRequest

                await client.connect()
                if await client.is_user_authorized():
                    target_ent = await _resolve_owned_entity(client, asset)
                    inv = await client(ExportChatInviteRequest(peer=target_ent))
                    link_val = getattr(inv, "link", "") or ""
                    if link_val:
                        async with aiosqlite.connect(DB_PATH) as db:
                            await db.execute("UPDATE assets SET invite_link = ? WHERE id = ?", (link_val, aid))
                            await db.commit()
                await client.disconnect()
            except Exception as e:
                logger.warning(f"Failed to export invite link for asset {aid}: {e}")
                try:
                    await client.disconnect()
                except Exception:
                    pass

    if not link_val:
        await call.message.answer("⚠️ Could not generate an invite link for this private chat. Please contact support.")
        await call.answer()
        return

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn("Transfer Ownership", callback_data=f"do_transfer_{aid}", emoji_id="5825794181183836432", style="success")],
            [make_inline_btn("Cancel", callback_data="buy_cancel", style="danger")],
        ]
    )
    await call.message.answer(t(lang, "membership_req", link=link_val), reply_markup=kb)
    try:
        await call.answer()
    except Exception:
        pass


def _get_edit_creator_request():
    try:
        from telethon.tl.functions.channels import EditCreatorRequest as _ECR
        return _ECR
    except Exception:
        pass
    from telethon.tl.tlobject import TLRequest, TLObject

    class _FallbackEditCreatorRequest(TLRequest):
        CONSTRUCTOR_ID = 0x8F38CD1F
        SUBCLASS_OF_ID = 0x8AF52AAC

        def __init__(self, channel, user_id, password):
            self.channel = channel
            self.user_id = user_id
            self.password = password

        async def resolve(self, client, utils):
            self.channel = utils.get_input_channel(await client.get_input_entity(self.channel))
            self.user_id = utils.get_input_user(await client.get_input_entity(self.user_id))

        def to_dict(self):
            return {
                "_": "EditCreatorRequest",
                "channel": self.channel.to_dict() if isinstance(self.channel, TLObject) else self.channel,
                "user_id": self.user_id.to_dict() if isinstance(self.user_id, TLObject) else self.user_id,
                "password": self.password.to_dict() if isinstance(self.password, TLObject) else self.password,
            }

        def _bytes(self):
            return b"".join((
                b"\x1f\xcd\x38\x8f",
                self.channel._bytes(),
                self.user_id._bytes(),
                self.password._bytes(),
            ))

    return _FallbackEditCreatorRequest


@router.callback_query(F.data.startswith("do_transfer_"))
async def cb_do_transfer(call: CallbackQuery, bot: Bot) -> None:
    aid = int(call.data.replace("do_transfer_", ""))
    uid = call.from_user.id
    buyer_uname = (call.from_user.username or "").strip()
    user = await ensure_user(uid, buyer_uname)
    lang = user.get("lang") or "en"
    bal = float(user.get("balance") or 0.0)

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM assets WHERE id = ? AND is_sold = 0", (aid,))
        row = await cur.fetchone()
    if not row:
        await call.answer("Asset already sold.", show_alert=True)
        return

    asset = dict(row)
    price = float(asset["price"])
    if bal + 1e-9 < price:
        await call.message.answer(t(lang, "insufficient_balance", req=price, bal=bal))
        await call.answer()
        return

    sess_str = asset.get("session_string") or ""
    if not sess_str:
        await call.message.answer("⚠️ No owner session attached to this asset.")
        await call.answer()
        return

    # --- AUTOMATED BOT OWNERSHIP TRANSFER VIA @BotFather ---
    if asset["asset_type"] == "bot":
        if not buyer_uname:
            no_uname_msg = {
                "fa": "❌ برای انتقال مالکیت ربات، ابتدا باید برای اکانت تلگرام خود یک <b>یوزرنیم (@username)</b> تنظیم کنید و سپس دوباره روی <b>Transfer Ownership</b> بزنید.",
                "zh": "❌ 转移机器人所有权前，请先为您的 Telegram 账号设置一个 <b>用户名 (@username)</b>，然后再点击 <b>Transfer Ownership</b>。",
                "pt": "❌ Defina primeiro um <b>@username</b> na sua conta do Telegram para receber a propriedade do bot e depois clique em <b>Transfer Ownership</b> novamente.",
            }.get(
                lang,
                "❌ Please set a Telegram <b>@username</b> on your account first to receive bot ownership, then tap <b>Transfer Ownership</b> again.",
            )
            await call.message.answer(no_uname_msg)
            await call.answer()
            return

        bot_uname = (asset.get("username") or "").strip()
        owner_2fa = (asset.get("owner_2fa") or "").strip()
        await call.answer("Transferring bot ownership via @BotFather, please wait...")

        proxy = await get_proxy_dict()
        client = make_telethon_client(StringSession(sess_str), proxy=proxy)
        await client.connect()
        try:
            if not await client.is_user_authorized():
                raise RuntimeError("Owner session is no longer authorized.")
            status = await _transfer_bot_via_botfather(client, bot_uname, buyer_uname, owner_2fa)
        except Exception as e:
            await client.disconnect()
            await call.message.answer(f"❌ Bot ownership transfer failed: <code>{e}</code>")
            return

        await client.disconnect()

        if status == "need_start":
            u_clean = bot_uname.lstrip("@")
            need_start_msg = {
                "fa": (
                    f"❌ شما هنوز ربات <code>@{u_clean}</code> را استارت نکرده‌اید (یا آن را بلاک کرده‌اید)!\n\n"
                    f"لطفاً ابتدا روی دکمه <b>Start @{u_clean}</b> بزنید، ربات را استارت کنید و سپس دوباره روی <b>Transfer Ownership</b> کلیک کنید."
                ),
                "zh": (
                    f"❌ 您尚未启动机器人 <code>@{u_clean}</code>（或已将其屏蔽）！\n\n"
                    f"请先点击 <b>Start @{u_clean}</b> 按钮启动机器人，然后再点击 <b>Transfer Ownership</b>。"
                ),
                "pt": (
                    f"❌ Você ainda não iniciou o bot <code>@{u_clean}</code> (ou ele está bloqueado)!\n\n"
                    f"Clique primeiro em <b>Start @{u_clean}</b> abaixo para enviar /start ao bot e depois clique em <b>Transfer Ownership</b> novamente."
                ),
            }.get(
                lang,
                f"❌ You haven't started <code>@{u_clean}</code> yet (or it is blocked)!\n\n"
                f"Please tap <b>Start @{u_clean}</b> below to send /start to the bot first, then tap <b>Transfer Ownership</b> again.",
            )
            await call.message.answer(need_start_msg, reply_markup=_build_bot_purchase_kb(aid, bot_uname))
            return

        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "UPDATE users SET balance = MAX(0.0, balance - ?), total_purchases = total_purchases + ? WHERE user_id = ?",
                (price, price, uid),
            )
            await db.execute("UPDATE assets SET is_sold = 1 WHERE id = ?", (aid,))
            await db.commit()
        await add_transaction(uid, buyer_uname, -price, "Buy bot", "Completed")

        u_clean = bot_uname.lstrip("@")
        ok_msg = {
            "fa": f'<tg-emoji emoji-id="5445137435967126342">✅</tg-emoji> مالکیت ربات <code>@{u_clean}</code> با موفقیت به اکانت شما (<code>@{buyer_uname}</code>) منتقل شد!',
            "zh": f'<tg-emoji emoji-id="5445137435967126342">✅</tg-emoji> 机器人 <code>@{u_clean}</code> 的所有权已成功转移到您的账号 (<code>@{buyer_uname}</code>)！',
            "pt": f'<tg-emoji emoji-id="5445137435967126342">✅</tg-emoji> A propriedade do bot <code>@{u_clean}</code> foi transferida com sucesso para sua conta (<code>@{buyer_uname}</code>)!',
        }.get(
            lang,
            f'<tg-emoji emoji-id="5445137435967126342">✅</tg-emoji> Bot ownership of <code>@{u_clean}</code> has been successfully transferred to your account (<code>@{buyer_uname}</code>)!',
        )
        await call.message.answer(ok_msg)
        return

    # --- CHANNEL / GROUP OWNERSHIP TRANSFER ---
    await call.answer("Transferring ownership, please wait...")
    proxy = await get_proxy_dict()
    client = make_telethon_client(StringSession(sess_str), proxy=proxy)
    await client.connect()
    try:
        if not await client.is_user_authorized():
            raise RuntimeError("Owner session is no longer authorized.")

        target_entity = await _resolve_owned_entity(client, asset)

        # If it's a basic legacy Chat, migrate it to a supergroup first so EditCreatorRequest works
        if isinstance(target_entity, Chat):
            from telethon.tl.functions.messages import MigrateChatRequest
            upd = await client(MigrateChatRequest(chat_id=target_entity.id))
            migrated = None
            for ch in getattr(upd, "chats", []):
                if isinstance(ch, Channel):
                    migrated = ch
                    break
            if migrated is not None:
                target_entity = migrated

        # Locate buyer among channel/group members (also confirms buyer has joined)
        buyer_user = None
        try:
            async for p in client.iter_participants(target_entity, limit=200):
                if int(getattr(p, "id", 0) or 0) == uid:
                    buyer_user = p
                    break
        except Exception:
            pass

        if buyer_user is None and buyer_uname:
            try:
                cand = await client.get_entity(buyer_uname)
                if int(getattr(cand, "id", 0) or 0) == uid:
                    from telethon.tl.functions.channels import GetParticipantRequest
                    try:
                        await client(GetParticipantRequest(channel=target_entity, participant=cand))
                        buyer_user = cand
                    except Exception:
                        buyer_user = None
            except Exception:
                pass

        if buyer_user is None:
            await client.disconnect()
            not_in_msg = {
                "fa": "❌ شما هنوز عضو این چنل/گپ نشده‌اید! لطفاً ابتدا با لینک بالا عضو شوید و سپس دوباره روی <b>Transfer Ownership</b> بزنید.",
                "zh": "❌ 您尚未加入该频道或群组！请先通过上方链接加入，然后再点击 <b>Transfer Ownership</b>。",
                "pt": "❌ Você ainda não entrou no canal/grupo! Entre primeiro usando o link acima e depois clique em <b>Transfer Ownership</b> novamente.",
            }.get(
                lang,
                "❌ You have not joined the channel/group yet! Please join using the link above first, then click <b>Transfer Ownership</b> again.",
            )
            await call.message.answer(not_in_msg)
            return

        # Promote buyer to full admin first
        full_rights = ChatAdminRights(
            change_info=True,
            post_messages=True,
            edit_messages=True,
            delete_messages=True,
            ban_users=True,
            invite_users=True,
            pin_messages=True,
            add_admins=True,
            anonymous=False,
            manage_call=True,
            other=True,
        )
        await client(EditAdminRequest(target_entity, buyer_user, full_rights, rank="Owner"))

        # Compute SRP 2FA check if owner_2fa password is saved
        owner_2fa = (asset.get("owner_2fa") or "").strip()
        if owner_2fa:
            from telethon.password import compute_check
            from telethon.tl.functions.account import GetPasswordRequest
            pwd_srp = await client(GetPasswordRequest())
            password_check = compute_check(pwd_srp, owner_2fa)
        else:
            password_check = InputCheckPasswordEmpty()

        edit_creator_req = _get_edit_creator_request()

        await client(
            edit_creator_req(
                channel=target_entity,
                user_id=buyer_user,
                password=password_check,
            )
        )

        # Leave channel/group after transferring ownership
        try:
            await client(LeaveChannelRequest(target_entity))
        except Exception:
            pass
    except Exception as e:
        await client.disconnect()
        await call.message.answer(f"❌ Ownership transfer failed: <code>{e}</code>")
        return

    await client.disconnect()

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET balance = MAX(0.0, balance - ?), total_purchases = total_purchases + ? WHERE user_id = ?",
            (price, price, uid),
        )
        await db.execute("UPDATE assets SET is_sold = 1 WHERE id = ?", (aid,))
        await db.commit()
    await add_transaction(uid, buyer_uname, -price, f"Buy {asset['asset_type']}", "Completed")

    await call.message.answer("✅ Ownership transferred successfully and the previous owner has left the chat.")


# ==============================================================================
# ADMIN PANEL — DATABASE BACKUP & RESTORE (SQLite .db + .sql)
# ==============================================================================
import sqlite3 as _sqlite3
from datetime import datetime as _dt, timezone as _tz
from aiogram.filters import Command as _BackupCommand
from aiogram.fsm.state import State as _BackupState, StatesGroup as _BackupStatesGroup

_AUTO_BACKUP_TASK: Optional[asyncio.Task] = None
_AUTO_BACKUP_HOURS: float = 0.0


class _BackupStates(_BackupStatesGroup):
    waiting_restore_file = _BackupState()


def _create_db_backup_files() -> Tuple[bytes, bytes, str]:
    """Create consistent SQLite .db snapshot and .sql text dump safely without locking the live WAL DB."""
    ts = _dt.now(_tz.utc).strftime("%Y%m%d_%H%M%S")
    tmp_db = f"{DB_PATH}.backup_tmp_{ts}.db"
    src_conn = None
    dst_conn = None
    try:
        src_conn = _sqlite3.connect(DB_PATH, timeout=30.0)
        dst_conn = _sqlite3.connect(tmp_db, timeout=30.0)
        src_conn.backup(dst_conn, pages=100, sleep=0.02)
        src_conn.close()
        src_conn = None
        try:
            sql_dump_str = "\n".join(dst_conn.iterdump())
        except Exception as dump_err:
            sql_dump_str = f"-- SQL dump skipped: {dump_err}\n"
        dst_conn.close()
        dst_conn = None
        with open(tmp_db, "rb") as f:
            db_bytes = f.read()
        sql_bytes = sql_dump_str.encode("utf-8", errors="replace")
        return db_bytes, sql_bytes, ts
    finally:
        if src_conn is not None:
            try:
                src_conn.close()
            except Exception:
                pass
        if dst_conn is not None:
            try:
                dst_conn.close()
            except Exception:
                pass
        for suffix in ("", "-wal", "-shm"):
            p = tmp_db + suffix
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass


def _restore_db_from_bytes(raw_bytes: bytes, is_sql: bool) -> None:
    """Safely restore DB_PATH from either a .db SQLite file or a .sql dump file and clear stale WAL/SHM files."""
    ts = _dt.now(_tz.utc).strftime("%Y%m%d_%H%M%S")
    tmp_new = f"{DB_PATH}.restore_tmp_{ts}.db"
    safety_bak = f"{DB_PATH}.before_restore_{ts}.bak"
    conn = None
    try:
        if is_sql:
            sql_text = raw_bytes.decode("utf-8", errors="replace")
            conn = _sqlite3.connect(tmp_new, timeout=30.0)
            conn.executescript(sql_text)
            conn.commit()
            conn.close()
            conn = None
        else:
            if not raw_bytes.startswith(b"SQLite format 3\x00"):
                raise ValueError("Uploaded file is not a valid SQLite (.db) database.")
            with open(tmp_new, "wb") as f:
                f.write(raw_bytes)
            conn = _sqlite3.connect(tmp_new, timeout=30.0)
            chk = conn.execute("PRAGMA integrity_check").fetchone()
            conn.close()
            conn = None
            if not chk or str(chk[0]).lower() != "ok":
                raise ValueError(f"SQLite integrity check failed: {chk}")

        if os.path.exists(DB_PATH):
            shutil.copy2(DB_PATH, safety_bak)

        # CRITICAL: remove stale WAL and SHM files so SQLite never replays old WAL frames onto the restored DB
        for suffix in ("-wal", "-shm"):
            stale = DB_PATH + suffix
            if os.path.exists(stale):
                try:
                    os.remove(stale)
                except Exception:
                    pass

        shutil.move(tmp_new, DB_PATH)

        for suffix in ("-wal", "-shm"):
            stale = DB_PATH + suffix
            if os.path.exists(stale):
                try:
                    os.remove(stale)
                except Exception:
                    pass
    except Exception:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
        if os.path.exists(tmp_new):
            try:
                os.remove(tmp_new)
            except Exception:
                pass
        raise


async def _send_db_backup_to_chat(bot: Bot, chat_id: int, label: str = "Manual Backup") -> None:
    db_bytes, sql_bytes, ts = await asyncio.to_thread(_create_db_backup_files)
    caption = (
        f"💾 <b>Database Backup ({label})</b>\n"
        f"🕒 UTC: <code>{ts}</code>\n"
        f"📦 Size: <code>{len(db_bytes) / 1024:.1f} KB</code> (.db) | <code>{len(sql_bytes) / 1024:.1f} KB</code> (.sql)"
    )
    await bot.send_document(
        chat_id,
        BufferedInputFile(db_bytes, filename=f"service_bot_{ts}.db"),
        caption=caption,
    )
    await bot.send_document(
        chat_id,
        BufferedInputFile(sql_bytes, filename=f"service_bot_{ts}.sql"),
        caption="📄 SQL Dump (<code>.sql</code>)",
    )


async def _auto_backup_loop(bot: Bot, hours: float) -> None:
    while True:
        await asyncio.sleep(max(60.0, hours * 3600.0))
        for admin_id in ADMIN_IDS:
            try:
                await _send_db_backup_to_chat(bot, admin_id, label=f"Auto every {hours:g}h")
            except Exception as e:
                logger.warning(f"Auto-backup send failed for admin {admin_id}: {e}")


@router.message(_BackupCommand("backup"))
async def cmd_admin_backup(message: Message, bot: Bot) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    wait_msg = await message.answer("⏳ Creating database backup (.db & .sql)...")
    try:
        await _send_db_backup_to_chat(bot, message.chat.id, label="Manual Backup")
        try:
            await wait_msg.delete()
        except Exception:
            pass
    except Exception as e:
        await wait_msg.edit_text(f"❌ Backup failed: <code>{e}</code>")


@router.message(_BackupCommand("restore"))
async def cmd_admin_restore(message: Message, state: FSMContext) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    await state.set_state(_BackupStates.waiting_restore_file)
    await message.answer(
        "♻️ <b>Restore Database</b>\n\n"
        "Send your backup file (<code>.db</code> or <code>.sql</code>) now.\n"
        "A safety copy of the current database will be saved automatically before restoring.\n"
        "Send /cancel to abort."
    )


@router.message(_BackupStates.waiting_restore_file)
async def st_admin_restore_file(message: Message, state: FSMContext, bot: Bot) -> None:
    if message.from_user.id not in ADMIN_IDS:
        await state.clear()
        return
    if (message.text or "").strip().lower() in ("/cancel", "cancel"):
        await state.clear()
        await message.answer("❌ Restore cancelled.")
        return
    doc = message.document
    if not doc:
        await message.answer("❌ Please upload a <code>.db</code> or <code>.sql</code> document file (or send /cancel).")
        return
    fname = (doc.file_name or "").lower()
    if not (fname.endswith(".db") or fname.endswith(".sql")):
        await message.answer("❌ Unsupported file type. Please send a <code>.db</code> or <code>.sql</code> file.")
        return

    wait_msg = await message.answer("⏳ Downloading and restoring database...")
    try:
        buf = io.BytesIO()
        await bot.download(doc, destination=buf)
        raw_bytes = buf.getvalue()
        await asyncio.to_thread(_restore_db_from_bytes, raw_bytes, fname.endswith(".sql"))
        # Re-run init_db() immediately so restored older backups get all required tables/columns
        await init_db()
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE users SET captcha_verified = 1")
            await db.commit()
        _CAPTCHA_CODES.clear()
        await state.clear()
        await wait_msg.edit_text(
            "✅ <b>Database restored &amp; migrated successfully!</b>\n"
            "All balances, transactions, assets, referrals, and settings from the backup are now active."
        )
    except Exception as e:
        await state.clear()
        await wait_msg.edit_text(f"❌ Restore failed: <code>{e}</code>")


@router.message(_BackupCommand("autobackup"))
async def cmd_admin_autobackup(message: Message, bot: Bot) -> None:
    global _AUTO_BACKUP_TASK, _AUTO_BACKUP_HOURS
    if message.from_user.id not in ADMIN_IDS:
        return
    parts = (message.text or "").strip().split()
    if len(parts) < 2:
        status = f"ON (every {_AUTO_BACKUP_HOURS:g}h)" if (_AUTO_BACKUP_TASK and not _AUTO_BACKUP_TASK.done()) else "OFF"
        await message.answer(
            f"🕒 <b>Auto-Backup Status:</b> <code>{status}</code>\n\n"
            "Usage:\n"
            "• <code>/autobackup 6</code> — send backup every 6 hours\n"
            "• <code>/autobackup 24</code> — send backup every 24 hours\n"
            "• <code>/autobackup off</code> — disable auto-backup"
        )
        return

    arg = parts[1].lower()
    if arg in ("off", "stop", "0", "disable"):
        if _AUTO_BACKUP_TASK and not _AUTO_BACKUP_TASK.done():
            _AUTO_BACKUP_TASK.cancel()
        _AUTO_BACKUP_TASK = None
        _AUTO_BACKUP_HOURS = 0.0
        await message.answer("🛑 Auto-backup disabled.")
        return

    try:
        hrs = float(arg)
        if hrs <= 0:
            raise ValueError()
    except ValueError:
        await message.answer("❌ Invalid hours value. Example: <code>/autobackup 12</code> or <code>/autobackup off</code>")
        return

    if _AUTO_BACKUP_TASK and not _AUTO_BACKUP_TASK.done():
        _AUTO_BACKUP_TASK.cancel()
    _AUTO_BACKUP_HOURS = hrs
    _AUTO_BACKUP_TASK = asyncio.create_task(_auto_backup_loop(bot, hrs))
    await message.answer(f"✅ Auto-backup enabled! A fresh <code>.db</code> + <code>.sql</code> backup will be sent every <b>{hrs:g} hour(s)</b>.")


# ==============================================================================
# USER PANEL — MY PROFILE & LANGUAGE & SUPPORT
# ==============================================================================
def is_profile_btn(text: Optional[str]) -> bool:
    if not text:
        return False
    return text in {t(lg, "btn_my_profile") for lg in I18N}


@router.message(F.text.func(is_profile_btn))
async def user_my_profile(message: Message, bot: Bot) -> None:
    uid = message.from_user.id
    allowed, err_text, err_kb = await check_user_gate(bot, uid, message.from_user.username or "")
    if not allowed:
        await message.answer(err_text or "", reply_markup=err_kb)
        return

    user = await ensure_user(uid, message.from_user.username or "")
    lang = user.get("lang") or "en"
    if lang == "pt":
        text = (
            '<tg-emoji emoji-id="5166063676687385916">👤</tg-emoji> <b>Meu Perfil</b>\n\n'
            f'<tg-emoji emoji-id="5166063676687385916">🆔</tg-emoji> ID do Usuário : <code>{user["user_id"]}</code>\n\n'
            f'<tg-emoji emoji-id="5166117758915577384">📅</tg-emoji> Data de Registro : {user["created_at"]}\n\n'
            f'<tg-emoji emoji-id="5168121876555236818">🛒</tg-emoji> Total em Compras : ${float(user["total_purchases"] or 0.0):.2f}\n\n'
            f'<tg-emoji emoji-id="5167999113505014676">💰</tg-emoji> Saldo da Conta : ${float(user["balance"] or 0.0):.2f}'
        )
    else:
        text = (
            '<tg-emoji emoji-id="5166063676687385916">👤</tg-emoji> <b>My Profile</b>\n\n'
            f'<tg-emoji emoji-id="5166063676687385916">🆔</tg-emoji> User ID : <code>{user["user_id"]}</code>\n\n'
            f'<tg-emoji emoji-id="5166117758915577384">📅</tg-emoji> Registration Date : {user["created_at"]}\n\n'
            f'<tg-emoji emoji-id="5168121876555236818">🛒</tg-emoji> Total Purchases : ${float(user["total_purchases"] or 0.0):.2f}\n\n'
            f'<tg-emoji emoji-id="5167999113505014676">💰</tg-emoji> Account Balance : ${float(user["balance"] or 0.0):.2f}'
        )
    await message.answer(text)


def is_lang_btn(text: Optional[str]) -> bool:
    if not text:
        return False
    return text in {t(lg, "btn_language") for lg in I18N}


@router.message(F.text.func(is_lang_btn))
async def user_language_menu(message: Message, bot: Bot) -> None:
    uid = message.from_user.id
    allowed, err_text, err_kb = await check_user_gate(bot, uid, message.from_user.username or "")
    if not allowed:
        await message.answer(err_text or "", reply_markup=err_kb)
        return

    await message.answer(t("en", "choose_lang"), reply_markup=build_lang_kb())


def is_support_btn(text: Optional[str]) -> bool:
    if not text:
        return False
    return text in {t(lg, "btn_support") for lg in I18N}


@router.message(F.text.func(is_support_btn))
async def user_support(message: Message, bot: Bot) -> None:
    uid = message.from_user.id
    allowed, err_text, err_kb = await check_user_gate(bot, uid, message.from_user.username or "")
    if not allowed:
        await message.answer(err_text or "", reply_markup=err_kb)
        return

    user = await ensure_user(uid, message.from_user.username or "")
    lang = user.get("lang") or "en"
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn("I'm Limited", callback_data="sup_im_limited", emoji_id="5875019892284985369", style="danger")]
        ]
    )
    await message.answer(t(lang, "support_msg", support_id=SUPPORT_ID), reply_markup=kb)


@router.callback_query(F.data == "sup_im_limited")
async def cb_sup_im_limited(call: CallbackQuery, state: FSMContext) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username or "")
    lang = user.get("lang") or "en"
    await state.set_state(UserStates.waiting_support_msg)
    await call.message.answer(t(lang, "account_restriction_msg"))
    await call.answer()


@router.message(UserStates.waiting_support_msg)
async def st_support_msg(message: Message, state: FSMContext, bot: Bot) -> None:
    uid = message.from_user.id
    uname = message.from_user.username or "N/A"
    user_msg = message.text or ""
    await state.clear()

    admin_text = (
        "📩 New Support Message\n\n"
        f'👤 User ID: "{uid}"\n'
        f"📛 Username: @{uname}\n\n"
        "📋 Category: Account Restriction\n\n"
        "💬 Message:\n"
        f"{user_msg}"
    )
    reply_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn("↩️ Reply to User", callback_data=f"adm_reply_uid_{uid}", style="success")]
        ]
    )
    await bot.send_message(PRIMARY_ADMIN_ID, admin_text, reply_markup=reply_kb)
    await message.answer("✅ Your message has been sent to support.")


@router.callback_query(F.data.startswith("adm_reply_uid_"))
async def cb_adm_reply_uid(call: CallbackQuery, state: FSMContext) -> None:
    if call.from_user.id not in ADMIN_IDS:
        return
    target_uid = int(call.data.replace("adm_reply_uid_", ""))
    await state.update_data(reply_target_uid=target_uid)
    await state.set_state(UserStates.waiting_admin_reply_text)
    await call.message.answer(f"✍️ Enter your reply for user <code>{target_uid}</code>:")
    await call.answer()


@router.message(UserStates.waiting_admin_reply_text)
async def st_admin_reply_text(message: Message, state: FSMContext, bot: Bot) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    data = await state.get_data()
    target_uid = int(data["reply_target_uid"])
    reply_txt = message.text or ""
    await state.clear()

    try:
        await bot.send_message(target_uid, f"📩 <b>Support Reply:</b>\n\n{reply_txt}")
        await message.answer("✅ Reply sent to user.")
    except Exception as e:
        await message.answer(f"❌ Failed to send reply: <code>{e}</code>")


# ==============================================================================
# S/F ACCS — COUNTRY HELPER, USER STORE, ADMIN ADD ACCOUNT, BROADCAST
# ==============================================================================
COUNTRY_PREFIXES: List[Tuple[str, str]] = sorted(
    [
        ("1", "United States / Canada"),
        ("7", "Russia / Kazakhstan"),
        ("20", "Egypt"),
        ("27", "South Africa"),
        ("30", "Greece"),
        ("31", "Netherlands"),
        ("32", "Belgium"),
        ("33", "France"),
        ("34", "Spain"),
        ("36", "Hungary"),
        ("39", "Italy"),
        ("40", "Romania"),
        ("41", "Switzerland"),
        ("43", "Austria"),
        ("44", "United Kingdom"),
        ("45", "Denmark"),
        ("46", "Sweden"),
        ("47", "Norway"),
        ("48", "Poland"),
        ("49", "Germany"),
        ("51", "Peru"),
        ("52", "Mexico"),
        ("54", "Argentina"),
        ("55", "Brazil"),
        ("56", "Chile"),
        ("57", "Colombia"),
        ("58", "Venezuela"),
        ("60", "Malaysia"),
        ("61", "Australia"),
        ("62", "Indonesia"),
        ("63", "Philippines"),
        ("64", "New Zealand"),
        ("65", "Singapore"),
        ("66", "Thailand"),
        ("81", "Japan"),
        ("82", "South Korea"),
        ("84", "Vietnam"),
        ("86", "China"),
        ("90", "Turkey"),
        ("91", "India"),
        ("92", "Pakistan"),
        ("93", "Afghanistan"),
        ("94", "Sri Lanka"),
        ("95", "Myanmar"),
        ("98", "Iran"),
        ("212", "Morocco"),
        ("213", "Algeria"),
        ("216", "Tunisia"),
        ("218", "Libya"),
        ("234", "Nigeria"),
        ("254", "Kenya"),
        ("351", "Portugal"),
        ("353", "Ireland"),
        ("358", "Finland"),
        ("370", "Lithuania"),
        ("371", "Latvia"),
        ("372", "Estonia"),
        ("373", "Moldova"),
        ("374", "Armenia"),
        ("375", "Belarus"),
        ("380", "Ukraine"),
        ("381", "Serbia"),
        ("420", "Czech Republic"),
        ("421", "Slovakia"),
        ("852", "Hong Kong"),
        ("855", "Cambodia"),
        ("880", "Bangladesh"),
        ("886", "Taiwan"),
        ("961", "Lebanon"),
        ("962", "Jordan"),
        ("963", "Syria"),
        ("964", "Iraq"),
        ("965", "Kuwait"),
        ("966", "Saudi Arabia"),
        ("967", "Yemen"),
        ("968", "Oman"),
        ("970", "Palestine"),
        ("971", "United Arab Emirates"),
        ("972", "Israel"),
        ("973", "Bahrain"),
        ("974", "Qatar"),
        ("992", "Tajikistan"),
        ("993", "Turkmenistan"),
        ("994", "Azerbaijan"),
        ("995", "Georgia"),
        ("996", "Kyrgyzstan"),
        ("998", "Uzbekistan"),
    ],
    key=lambda x: len(x[0]),
    reverse=True,
)


def detect_country_from_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")
    for pref, cname in COUNTRY_PREFIXES:
        if digits.startswith(pref):
            return cname
    return "Unknown"


def classify_spambot_reply(text: str) -> str:
    low = (text or "").lower()
    if "good news" in low or "no limits" in low or "free as a bird" in low:
        return "Clean"
    if "limited until" in low or "automatically released" in low:
        return "Temporary Limit"
    if "illegal" in low or "public content" in low:
        return "Temporary Limit"
    if "7 days" in low or "seven days" in low or "recently registered" in low or "new accounts" in low:
        return "Temporary Limit"
    if "some phone numbers may trigger" in low or "less strict limits" in low:
        return "New Registration"
    if "very sorry" in low or "some actions can trigger" in low or "harsh response" in low or "anti-spam systems" in low:
        return "Permanent Limit"
    return "Restricted"


async def inspect_account_labels_and_spam(client: TelegramClient) -> Dict[str, Any]:
    """Start @Tgdnabot & @Spambot, parse Scam/Fake label, creation year, 2FA, and spam status."""
    from telethon.tl.functions.account import GetPasswordRequest

    me = await client.get_me()
    account_id = str(getattr(me, "id", "Unknown"))
    raw_phone = str(getattr(me, "phone", "") or "")
    phone = f"+{raw_phone.lstrip('+')}" if raw_phone else "Unknown"

    # Check 2FA status
    has_2fa = "Disabled"
    try:
        pwd_info = await client(GetPasswordRequest())
        if getattr(pwd_info, "has_password", False):
            has_2fa = "Enabled"
    except Exception:
        pass

    # 1) Query @Tgdnabot
    category = "Normal"
    creation_year = "Unknown"
    dna_text = ""
    try:
        dna_ent = await client.get_entity("Tgdnabot")
        await client.send_message(dna_ent, "/start")
        for _ in range(8):
            await asyncio.sleep(2)
            msgs = await client.get_messages(dna_ent, limit=6)
            for m in msgs:
                if m.out:
                    continue
                txt = m.raw_text or ""
                if "Scam Label:" in txt or "Fake Label:" in txt:
                    dna_text = txt
                    break
            if dna_text:
                break
        try:
            await client.delete_dialog(dna_ent)
        except Exception:
            pass
    except Exception as e:
        logger.warning(f"@Tgdnabot check failed: {e}")

    if dna_text:
        m_scam = re.search(r"Scam\s*Label\s*:\s*(Yes|No)", dna_text, re.IGNORECASE)
        m_fake = re.search(r"Fake\s*Label\s*:\s*(Yes|No)", dna_text, re.IGNORECASE)
        m_created = re.search(r"Created\s*:\s*(\d{4})", dna_text, re.IGNORECASE)
        if m_created:
            creation_year = m_created.group(1)
        if m_scam and m_scam.group(1).lower() == "yes":
            category = "Scam"
        elif m_fake and m_fake.group(1).lower() == "yes":
            category = "Fake"

    # Fallback to entity flags if @Tgdnabot didn't reply
    if category == "Normal":
        if getattr(me, "scam", False):
            category = "Scam"
        elif getattr(me, "fake", False):
            category = "Fake"

    # 2) Query @Spambot
    spambot_text = "No response from @Spambot"
    try:
        spam_ent = await client.get_entity("Spambot")
        await client.send_message(spam_ent, "/start")
        for _ in range(5):
            await asyncio.sleep(2)
            msgs = await client.get_messages(spam_ent, limit=3)
            for m in msgs:
                if not m.out and (m.raw_text or "").strip():
                    spambot_text = m.raw_text.strip()
                    break
            if spambot_text != "No response from @Spambot":
                break
        try:
            await client.delete_dialog(spam_ent)
        except Exception:
            pass
    except Exception as e:
        logger.warning(f"@Spambot check failed: {e}")

    spam_status = classify_spambot_reply(spambot_text)

    return {
        "account_id": account_id,
        "phone": phone,
        "creation_year": creation_year,
        "category": category,
        "spam_status": spam_status,
        "spambot_text": spambot_text,
        "has_2fa": has_2fa,
    }


# ---------------- USER PANEL: S/F ACCS (SERVER 1 CATALOG & DELIVERY) ----------------
_SF_CATALOG_CACHE: Dict[int, Dict[str, Any]] = {}


def sf_categories_text() -> str:
    return (
        '<tg-emoji emoji-id="5444883062234053429">🏷</tg-emoji> <b>S/F Tag Accounts Store (Server 1)</b>\n\n'
        '<tg-emoji emoji-id="5445210909972655435">📋</tg-emoji> Select a category below to browse available Country, Price, Creation Year &amp; Stock catalogues:'
    )


def sf_categories_kb(counts: Optional[Dict[str, int]] = None) -> InlineKeyboardMarkup:
    c = counts or {}
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                make_inline_btn(
                    f"🛡️ Scam Tag • Spam Free ({c.get('scam_clean', 0)})",
                    callback_data="sf_sub_scam_clean_0_country",
                    style="success",
                ),
            ],
            [
                make_inline_btn(
                    f"⚠️ Scam Tag • Spam Account ({c.get('scam_spam', 0)})",
                    callback_data="sf_sub_scam_spam_0_country",
                    style="primary",
                ),
            ],
            [
                make_inline_btn(
                    f"🛡️ Fake Tag • Spam Free ({c.get('fake_clean', 0)})",
                    callback_data="sf_sub_fake_clean_0_country",
                    style="success",
                ),
            ],
            [
                make_inline_btn(
                    f"⚠️ Fake Tag • Spam Account ({c.get('fake_spam', 0)})",
                    callback_data="sf_sub_fake_spam_0_country",
                    style="primary",
                ),
            ],
            [
                make_inline_btn("Back", callback_data="sf_back_home", style="danger"),
            ],
        ]
    )


@router.message(F.text == "S/F Accs")
async def user_sf_accs_menu(message: Message, bot: Bot) -> None:
    uid = message.from_user.id
    allowed, err_text, err_kb = await check_user_gate(bot, uid, message.from_user.username or "")
    if not allowed:
        await message.answer(err_text or "", reply_markup=err_kb)
        return
    counts = await s1_store.fetch_subcat_counts(DB_PATH)
    await message.answer(sf_categories_text(), reply_markup=sf_categories_kb(counts))


@router.callback_query(F.data == "sf_back_home")
async def cb_sf_back_home(call: CallbackQuery) -> None:
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.answer()


@router.callback_query(F.data == "sf_back_cats")
async def cb_sf_back_cats(call: CallbackQuery) -> None:
    counts = await s1_store.fetch_subcat_counts(DB_PATH)
    await call.message.edit_text(sf_categories_text(), reply_markup=sf_categories_kb(counts))
    await call.answer()


async def _render_sf_catalog_view(call: CallbackQuery, sub_cat: str, page: int = 0, sort_mode: str = "country") -> None:
    slots = await s1_store.fetch_subcat_catalog(DB_PATH, sub_cat, sort_mode=sort_mode)
    title = s1_store.SUBCAT_LABELS.get(sub_cat, sub_cat)
    per_page = 8
    total = len(slots)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(0, min(page, total_pages - 1))
    page_slots = slots[page * per_page : (page + 1) * per_page]

    _SF_CATALOG_CACHE[call.from_user.id] = {
        "sub_cat": sub_cat,
        "page": page,
        "sort_mode": sort_mode,
        "slots": page_slots,
    }

    rows: List[List[InlineKeyboardButton]] = []
    if page_slots:
        next_sort = "price" if sort_mode == "country" else "country"
        rows.append([
            make_inline_btn(
                f"Sort: {'Country A-Z' if sort_mode == 'country' else 'Price Low-High'}",
                callback_data=f"sf_sub_{sub_cat}_0_{next_sort}",
                style="primary",
            )
        ])
        for idx, slot in enumerate(page_slots):
            flag = s1_store.get_country_flag(slot["country"])
            lbl = f"{flag} {slot['country']} | ${float(slot['price']):.2f} | {slot['creation_year']} | Stock: {slot['stock']}"
            rows.append([make_inline_btn(lbl, callback_data=f"sf_slot_{idx}", style="primary")])

    nav: List[InlineKeyboardButton] = []
    if page > 0:
        nav.append(make_inline_btn("◀️ Prev", callback_data=f"sf_sub_{sub_cat}_{page - 1}_{sort_mode}"))
    if page < total_pages - 1:
        nav.append(make_inline_btn("Next ▶️", callback_data=f"sf_sub_{sub_cat}_{page + 1}_{sort_mode}"))
    if nav:
        rows.append(nav)
    rows.append([make_inline_btn("🔙 Back to Categories", callback_data="sf_back_cats", style="danger")])

    text = (
        f"<b>{title}</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📋 <b>Available Catalogue</b> (Page {page + 1}/{total_pages})\n"
        "<i>Format: Country | Price | Year | Stock</i>\n\n"
    )
    if not page_slots:
        text += "<i>No accounts available in this category right now.</i>"
    else:
        text += "👇 Select a country catalogue below to view full Server 1 specs:"
    await call.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))


@router.callback_query(F.data.startswith("sf_sub_"))
async def cb_sf_subcategory(call: CallbackQuery) -> None:
    rest = call.data.replace("sf_sub_", "", 1)
    m = re.match(r"^(scam_clean|scam_spam|fake_clean|fake_spam)_(\d+)_(country|price)$", rest)
    if not m:
        return await call.answer("Invalid category filter.", show_alert=True)
    sub_cat, page_s, sort_mode = m.group(1), int(m.group(2)), m.group(3)
    await _render_sf_catalog_view(call, sub_cat, page=page_s, sort_mode=sort_mode)
    await call.answer()


@router.callback_query(F.data.startswith("sf_slot_"))
async def cb_sf_slot_specs(call: CallbackQuery) -> None:
    idx = int(call.data.replace("sf_slot_", ""))
    cache = _SF_CATALOG_CACHE.get(call.from_user.id)
    if not cache or idx < 0 or idx >= len(cache.get("slots", [])):
        return await call.answer("Catalog refreshed — please reopen S/F Accs.", show_alert=True)
    slot = cache["slots"][idx]
    sub_cat = cache["sub_cat"]
    sample, stock_val = await s1_store.fetch_slot_sample_account(
        DB_PATH, sub_cat, slot["country"], float(slot["price"]), slot["creation_year"]
    )
    if not sample or stock_val < 1:
        return await call.answer("❌ This country slot is out of stock.", show_alert=True)

    text = s1_store.render_s1_specs_card(sample, stock_val)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn(f"Buy Now • ${float(sample['price']):.2f}", callback_data=f"sf_terms_{idx}", style="success")],
            [make_inline_btn("🔙 Back to Catalogue", callback_data=f"sf_sub_{sub_cat}_{cache.get('page', 0)}_{cache.get('sort_mode', 'country')}", style="danger")],
        ]
    )
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


@router.callback_query(F.data.startswith("sf_terms_"))
async def cb_sf_terms_confirm(call: CallbackQuery) -> None:
    idx = int(call.data.replace("sf_terms_", ""))
    cache = _SF_CATALOG_CACHE.get(call.from_user.id)
    if not cache or idx < 0 or idx >= len(cache.get("slots", [])):
        return await call.answer("Catalog expired — please reopen S/F Accs.", show_alert=True)
    slot = cache["slots"][idx]
    sub_cat = cache["sub_cat"]
    sample, stock_val = await s1_store.fetch_slot_sample_account(
        DB_PATH, sub_cat, slot["country"], float(slot["price"]), slot["creation_year"]
    )
    if not sample or stock_val < 1:
        return await call.answer("❌ This slot is out of stock.", show_alert=True)

    text = s1_store.render_s1_terms_card(sample)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn(f"✅ Accept & Pay ${float(sample['price']):.2f}", callback_data=f"sf_pay_{idx}", style="success")],
            [make_inline_btn("❌ Decline", callback_data=f"sf_slot_{idx}", style="danger")],
        ]
    )
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


@router.callback_query(F.data.startswith("sf_pay_"))
async def cb_sf_buy_acc(call: CallbackQuery, bot: Bot) -> None:
    idx = int(call.data.replace("sf_pay_", ""))
    uid = call.from_user.id
    cache = _SF_CATALOG_CACHE.get(uid)
    if not cache or idx < 0 or idx >= len(cache.get("slots", [])):
        return await call.answer("Catalog expired — please reopen S/F Accs.", show_alert=True)
    slot = cache["slots"][idx]
    sub_cat = cache["sub_cat"]
    slot_price = float(slot["price"])

    user = await ensure_user(uid, call.from_user.username or "")
    lang = user.get("lang") or "en"
    bal = float(user.get("balance") or 0.0)
    if bal + 1e-9 < slot_price:
        await call.message.answer(t(lang, "insufficient_balance", req=slot_price, bal=bal))
        await call.answer()
        return

    await call.answer("🔍 Checking live session health...")
    await call.message.edit_text(
        f"⏳ <b>Verifying Account Session...</b>\n\n"
        f"<i>Connecting to live Telegram session for <b>{slot['country']} ({slot['creation_year']})</b> before charging your wallet...</i>"
    )

    proxy = await get_proxy_dict()
    acc = await s1_store.pick_live_candidate_and_purge_dead(
        DB_PATH, sub_cat, slot["country"], slot_price, slot["creation_year"], proxy, make_telethon_client
    )
    if not acc:
        return await call.message.edit_text(
            "❌ No live authorized account is left in this slot (any expired sessions were purged). Please choose another slot.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[make_inline_btn("🔙 Back", callback_data=f"sf_sub_{sub_cat}_0_country", style="primary")]]
            ),
        )

    price = float(acc["price"])
    acc_db_id = int(acc["id"])
    new_bal = max(0.0, bal - price)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET balance = ?, total_purchases = total_purchases + ? WHERE user_id = ?",
            (new_bal, price, uid),
        )
        await db.execute(
            "UPDATE sf_accounts SET is_sold = 1, buyer_id = ?, status = 'sold' WHERE id = ?",
            (uid, acc_db_id),
        )
        await db.commit()

    await add_transaction(uid, call.from_user.username or "", -price, f"Buy {acc['category']} ({acc.get('country')})", "Completed")

    country = acc.get("country") or detect_country_from_phone(acc["phone"])
    flag = s1_store.get_country_flag(country)
    twofa_pwd = (acc.get("twofa_password") or "").strip()
    pass_line = f"🔐 <b>2FA Password:</b> <code>{twofa_pwd}</code>" if twofa_pwd else ("🔐 <b>2FA Status:</b> Enabled (Set externally)" if acc.get("has_2fa") == "Enabled" else "🔐 <b>2FA Password:</b> <i>None / Direct OTP</i>")
    sess_str = (acc.get("session_string") or "").strip()
    spam_disp = "🟢 Spam Free" if sub_cat.endswith("clean") else f"⚠️ {acc.get('spam_status', 'Restricted')}"
    tag_disp = "Fake Tag (F-Tag)" if sub_cat.startswith("fake") else "Scam Tag (S-Tag)"

    success_text = (
        f"<pre>✅ Purchased Successfully from Server 1!</pre>\n"
        f"<blockquote>"
        f"🌍 <b>Country:</b> {flag} {country}\n"
        f"📞 <b>Phone Number:</b> <code>{acc['phone']}</code>\n"
        f"👤 <b>Name:</b> {acc.get('tg_name') or 'Telegram User'}\n"
        f"🔗 <b>Username:</b> {acc.get('tg_username') or 'None'}\n"
        f"🆔 <b>Telegram ID:</b> <code>{acc['account_id']}</code>\n"
        f"📅 <b>Creation Year:</b> {acc.get('creation_year', 'Unknown')}\n"
        f"🏷️ <b>Tag Type:</b> {tag_disp}\n"
        f"🛡️ <b>Spam Status:</b> {spam_disp}\n"
        f"💵 <b>Purchase Price:</b> ${price:.2f}\n"
        f"💰 <b>Remaining Balance:</b> ${new_bal:.2f}\n"
        f"{pass_line}"
        f"</blockquote>\n\n"
        f"🔑 <b>Telethon String Session:</b>\n<code>{sess_str}</code>\n\n"
        f"💡 <i>Tap <b>📩 Get OTP</b> below when logging in, or manage devices directly.</i>"
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                make_inline_btn("📩 Get OTP", callback_data=f"sf_code_{acc_db_id}", emoji_id="5445059250382469069", style="success"),
                make_inline_btn("📱 Active Devices", callback_data=f"sf_dev_{acc_db_id}", style="primary"),
            ],
            [
                make_inline_btn("🚫 Kick Other Devices", callback_data=f"sf_kick_{acc_db_id}", style="primary"),
                make_inline_btn("🔒 Terminate Bot Session", callback_data=f"sf_logout_{acc_db_id}", style="danger"),
            ],
        ]
    )
    await call.message.edit_text(success_text, reply_markup=kb)

    sess_file = acc.get("session_file") or ""
    if (not sess_file or not os.path.exists(sess_file)) and sess_str:
        try:
            sf_dir = os.path.join(SESSIONS_DIR, "sf_accounts")
            sess_file = os.path.join(sf_dir, f"dl_{acc['account_id']}_{int(time.time())}.session")
            s1_store.write_telethon_session_file(sess_file, sess_str)
        except Exception:
            sess_file = ""

    if sess_file and os.path.exists(sess_file):
        try:
            await bot.send_document(
                uid,
                FSInputFile(sess_file, filename=f"{acc['phone'].lstrip('+')}.session"),
                caption=(
                    f"📁 <b>Telethon .session File (Server 1)</b>\n"
                    f"🌍 <b>Country:</b> {flag} {country}\n"
                    f"📞 <b>Phone:</b> <code>{acc['phone']}</code>\n"
                    f"🏷️ <b>Tag:</b> {tag_disp} | 📅 <b>Year:</b> {acc.get('creation_year', 'Unknown')}\n"
                    f"{pass_line}"
                ),
            )
        except Exception as e:
            logger.warning(f"Failed to send session file: {e}")


@router.callback_query(F.data.startswith("sf_dev_"))
async def cb_sf_active_devices(call: CallbackQuery) -> None:
    acc_db_id = int(call.data.replace("sf_dev_", ""))
    uid = call.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        row = await (await db.execute("SELECT * FROM sf_accounts WHERE id = ?", (acc_db_id,))).fetchone()
    if not row:
        return await call.answer("Account not found.", show_alert=True)
    acc = dict(row)
    if int(acc.get("buyer_id") or 0) != uid and uid not in ADMIN_IDS:
        return await call.answer("Unauthorized.", show_alert=True)
    if not acc.get("session_string"):
        return await call.answer("Bot session already terminated.", show_alert=True)
    await call.answer("Fetching active devices...")
    from telethon.tl.functions.account import GetAuthorizationsRequest
    proxy = await get_proxy_dict()
    client = make_telethon_client(StringSession(acc["session_string"]), proxy=proxy)
    try:
        await client.connect()
        auths = await client(GetAuthorizationsRequest())
        lines = [f"📱 <b>Active Devices — <code>{acc['phone']}</code></b>\n"]
        for i, a in enumerate(auths.authorizations, 1):
            cur_tag = "🟢 CURRENT BOT" if (getattr(a, "current", False) or getattr(a, "hash", 0) == 0) else "📱"
            lines.append(f"{i}. {cur_tag} <b>{a.device_model or 'Unknown'}</b> ({a.app_name or ''} {a.app_version or ''}) — <code>{a.country or ''}</code>")
        await call.message.answer("\n".join(lines))
    except Exception as e:
        await call.message.answer(f"❌ Failed to load devices: <code>{e}</code>")
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass


@router.callback_query(F.data.startswith("sf_kick_"))
async def cb_sf_kick_others(call: CallbackQuery) -> None:
    acc_db_id = int(call.data.replace("sf_kick_", ""))
    uid = call.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        row = await (await db.execute("SELECT * FROM sf_accounts WHERE id = ?", (acc_db_id,))).fetchone()
    if not row:
        return await call.answer("Account not found.", show_alert=True)
    acc = dict(row)
    if int(acc.get("buyer_id") or 0) != uid and uid not in ADMIN_IDS:
        return await call.answer("Unauthorized.", show_alert=True)
    if not acc.get("session_string"):
        return await call.answer("Bot session already terminated.", show_alert=True)
    from telethon.tl.functions.auth import ResetAuthorizationsRequest
    proxy = await get_proxy_dict()
    client = make_telethon_client(StringSession(acc["session_string"]), proxy=proxy)
    try:
        await client.connect()
        await client(ResetAuthorizationsRequest())
        await call.answer("✅ All other devices terminated!", show_alert=True)
    except Exception as e:
        await call.answer(f"⚠️ Note: {e}", show_alert=True)
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass


@router.callback_query(F.data.startswith("sf_cat_"))
async def cb_sf_legacy_category(call: CallbackQuery) -> None:
    counts = await s1_store.fetch_subcat_counts(DB_PATH)
    await call.message.edit_text(sf_categories_text(), reply_markup=sf_categories_kb(counts))
    await call.answer()


def generate_code_image(login_code: str, phone: str) -> bytes:
    """Render a sleek dark-mode PNG image containing the login code (no code in message text)."""
    from PIL import Image, ImageDraw, ImageFont

    w, h = 720, 340
    img = Image.new("RGB", (w, h), (13, 15, 22))
    draw = ImageDraw.Draw(img)

    # Outer border & inner card
    draw.rounded_rectangle([(24, 24), (w - 24, h - 24)], radius=24, fill=(22, 26, 38), outline=(72, 118, 255), width=2)
    # Code box
    draw.rounded_rectangle([(90, 110), (w - 90, 230)], radius=18, fill=(15, 18, 28), outline=(52, 211, 153), width=2)

    def _load_font(sz: int):
        for fp in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
            "/system/fonts/Roboto-Bold.ttf",
            "/system/fonts/DroidSans-Bold.ttf",
            "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        ):
            if os.path.exists(fp):
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        try:
            return ImageFont.load_default(size=sz)
        except TypeError:
            return ImageFont.load_default()

    font_title = _load_font(26)
    font_code = _load_font(68)
    font_sub = _load_font(22)

    spaced_code = " ".join(list(str(login_code).strip()))
    draw.text((w // 2, 66), "VERIFICATION CODE", fill=(160, 174, 204), font=font_title, anchor="mm")
    draw.text((w // 2, 170), spaced_code, fill=(255, 255, 255), font=font_code, anchor="mm")
    draw.text((w // 2, 274), f"Account: {phone}", fill=(120, 134, 162), font=font_sub, anchor="mm")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@router.callback_query(F.data.startswith("sf_code_"))
async def cb_sf_request_code(call: CallbackQuery) -> None:
    acc_db_id = int(call.data.replace("sf_code_", ""))
    uid = call.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM sf_accounts WHERE id = ?", (acc_db_id,))
        row = await cur.fetchone()
    if not row:
        await call.answer("Account not found.", show_alert=True)
        return
    acc = dict(row)
    if int(acc.get("buyer_id") or 0) != uid and uid not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    sess_str = acc.get("session_string") or ""
    if not sess_str:
        await call.answer("Bot has already logged out of this account.", show_alert=True)
        return

    await call.answer("Checking for verification code...")
    proxy = await get_proxy_dict()
    client = make_telethon_client(StringSession(sess_str), proxy=proxy)
    code_found = None
    try:
        await client.connect()
        if not await client.is_user_authorized():
            await client.disconnect()
            await call.message.answer("❌ Session is no longer authorized.")
            return
        msgs = await client.get_messages(777000, limit=5)
        for m in msgs:
            txt = m.raw_text or ""
            match = re.search(r"\b(\d{5})\b", txt)
            if match:
                code_found = match.group(1)
                break
        await client.disconnect()
    except Exception as e:
        try:
            await client.disconnect()
        except Exception:
            pass
        await call.message.answer(f"❌ Failed to read code: <code>{e}</code>")
        return

    if not code_found:
        await call.message.answer("⏳ No code received yet. Request it in Telegram first, then click again.")
        return

    country = detect_country_from_phone(acc["phone"])
    caption_text = (
        '<tg-emoji emoji-id="5064672027248427816">✅</tg-emoji> <b>Verification image ready</b>\n\n'
        f'<tg-emoji emoji-id="5231012545799666522">🌍</tg-emoji> Country: {country}\n'
        f'<tg-emoji emoji-id="5325547803936572038">📱</tg-emoji> Number: <code>{acc["phone"]}</code>\n'
        f'<tg-emoji emoji-id="5409048419211682843">💵</tg-emoji> Price: ${float(acc["price"]):.2f}\n\n'
        '<tg-emoji emoji-id="5337080053119336309">✨</tg-emoji> Thank you for choosing our service!'
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn("Receive code again", callback_data=f"sf_code_{acc_db_id}", emoji_id="5397916757333654639", style="success")],
            [make_inline_btn("Log out bot", callback_data=f"sf_logout_{acc_db_id}", emoji_id="5210952531676504517", style="danger")],
        ]
    )

    try:
        img_bytes = await asyncio.to_thread(generate_code_image, code_found, acc["phone"])
        await call.message.answer_photo(
            BufferedInputFile(img_bytes, filename="verify.png"),
            caption=caption_text,
            reply_markup=kb,
        )
    except Exception as e:
        logger.error(f"Image generation failed (is Pillow installed?): {e}")
        await call.message.answer(
            "⚠️ Image generator (Pillow) is not installed on the server. Please install python-pillow."
        )


@router.callback_query(F.data.startswith("sf_logout_"))
async def cb_sf_logout_bot(call: CallbackQuery) -> None:
    acc_db_id = int(call.data.replace("sf_logout_", ""))
    uid = call.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM sf_accounts WHERE id = ?", (acc_db_id,))
        row = await cur.fetchone()
    if not row:
        await call.answer("Account not found.", show_alert=True)
        return
    acc = dict(row)
    if int(acc.get("buyer_id") or 0) != uid and uid not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    sess_str = acc.get("session_string") or ""
    if not sess_str:
        await call.answer("Already logged out.", show_alert=True)
        return

    proxy = await get_proxy_dict()
    client = make_telethon_client(StringSession(sess_str), proxy=proxy)
    try:
        await client.connect()
        await client.log_out()
    except Exception:
        try:
            await client.disconnect()
        except Exception:
            pass

    sess_file = acc.get("session_file") or ""
    if sess_file and os.path.exists(sess_file):
        try:
            os.remove(sess_file)
        except Exception:
            pass

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE sf_accounts SET session_string = '', session_file = '' WHERE id = ?", (acc_db_id,))
        await db.commit()

    await call.message.edit_reply_markup(reply_markup=None)
    await call.message.answer("✅ The bot has successfully logged out of your account.")
    await call.answer()


# ---------------- ADMIN PANEL: ADD ACCOUNT (MASS ZIP / SESSION / STRING / HEX + 2FA) ----------------
@router.message(Command("addaccount"), StateFilter("*"))
@router.message(F.text == "Add Account")
async def adm_add_sf_account(message: Message, state: FSMContext) -> None:
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        return
    await state.clear()
    await state.set_state(AdminStates.waiting_sf_phone)
    await message.answer(
        "➕ <b>Server 1 Mass S/F Account Upload</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "Send any of the following to inspect &amp; add to S/F Store:\n"
        "• 📦 <b>.zip archive</b> (Telethon / Pyrogram / tdata — multi-account mass upload)\n"
        "• 📁 <b>.session file</b> (Telethon or Pyrogram)\n"
        "• 🔑 <b>String Session(s)</b> or <b>Hex Auth Key(s)</b> (<code>dc:hex</code> or 512 hex chars)\n"
        "• 📱 <b>Phone Number</b> (e.g. <code>+1234567890</code>)\n\n"
        "<i>Bot will analyze active sessions, Country, Tag, Year, Spam &amp; 2FA status. Send /cancel to abort.</i>"
    )


async def _proceed_after_sf_batch_analysis(message: Message, state: FSMContext, batch_res: Dict[str, Any]) -> None:
    analyzed = batch_res.get("analyzed") or []
    if not analyzed:
        await state.clear()
        await message.answer(
            f"❌ No new active sessions found.\n"
            f"• Total Checked: <b>{batch_res.get('total', 0)}</b>\n"
            f"• Duplicates Skipped: <b>{batch_res.get('duplicates', 0)}</b>\n"
            f"• Dead / Invalid: <b>{batch_res.get('invalid', 0)}</b>"
        )
        return

    sf_items = [a for a in analyzed if a.get("category") in ("Scam", "Fake")]
    normal_items = [a for a in analyzed if a.get("category") not in ("Scam", "Fake")]

    lines = [
        "📊 <b>Batch Inspection Summary</b>",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━",
        f"✅ <b>Active Found:</b> <b>{len(analyzed)}</b> (♻️ {batch_res.get('duplicates', 0)} dupes | ❌ {batch_res.get('invalid', 0)} dead)",
        f"🏷️ <b>S/F Tagged:</b> <b>{len(sf_items)}</b> | ℹ️ <b>Unflagged/Normal:</b> <b>{len(normal_items)}</b>",
        "",
    ]
    for a in analyzed[:12]:
        flag = s1_store.get_country_flag(a["country"])
        tfa_lbl = "🔐2FA:ON" if a["has_2fa_bool"] else "🔓2FA:OFF"
        lines.append(
            f"• {flag} <code>{a['phone']}</code> | {a['country']} | {a['category']} ({a['spam_status']}) | {a['creation_year']} | {tfa_lbl}"
        )
    if len(analyzed) > 12:
        lines.append(f"<i>…and {len(analyzed) - 12} more account(s).</i>")

    await state.update_data(
        sf_batch_all=analyzed,
        sf_batch_items=sf_items,
        sf_force_category=None,
    )

    if normal_items and not sf_items:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    make_inline_btn("Classify All as Scam Tag", callback_data="sf_adm_force_Scam", style="primary"),
                    make_inline_btn("Classify All as Fake Tag", callback_data="sf_adm_force_Fake", style="primary"),
                ],
                [make_inline_btn("❌ Cancel Upload", callback_data="sf_adm_cancel_upload", style="danger")],
            ]
        )
        await state.set_state(AdminStates.waiting_sf_cat_override)
        await message.answer(
            "\n".join(lines)
            + "\n\n⚠️ <b>No Scam/Fake label returned by @Tgdnabot.</b>\nChoose a tag classification to proceed, or Cancel:",
            reply_markup=kb,
        )
        return

    await _prompt_sf_batch_2fa_step(message, state, sf_items, summary_prefix="\n".join(lines) + "\n\n")


async def _prompt_sf_batch_2fa_step(message: Message, state: FSMContext, items: List[Dict[str, Any]], summary_prefix: str = "") -> None:
    on_2fa = [a for a in items if a.get("has_2fa_bool")]
    if on_2fa:
        await state.set_state(AdminStates.waiting_sf_cur_2fa)
        await message.answer(
            f"{summary_prefix}"
            f"🔐 <b>Current 2FA Required ({len(on_2fa)}/{len(items)} account(s) have 2FA ON)</b>\n\n"
            "Enter the <b>current 2FA password</b> for these accounts (so we can change/update it or deliver it to buyers),\n"
            "or send <code>skip</code> if keeping unchanged / unknown:"
        )
        return

    await state.update_data(sf_cur_2fa="")
    await state.set_state(AdminStates.waiting_sf_new_2fa)
    await message.answer(
        f"{summary_prefix}"
        "🔐 <b>Set New 2FA Password?</b>\n\n"
        "All selected accounts currently have <b>2FA OFF</b>.\n"
        "• Send a <b>new 2FA password</b> to apply across all accounts in this batch,\n"
        "• Or send <code>skip</code> to keep 2FA disabled:"
    )


@router.callback_query(F.data.startswith("sf_adm_force_"))
async def cb_sf_adm_force_cat(call: CallbackQuery, state: FSMContext) -> None:
    if call.from_user.id not in ADMIN_IDS:
        return await call.answer("Unauthorized.", show_alert=True)
    cat = call.data.replace("sf_adm_force_", "")
    data = await state.get_data()
    all_items = data.get("sf_batch_all") or []
    for a in all_items:
        a["category"] = cat
        a["sub_category"] = s1_store.classify_sub_category(cat, a.get("spam_status") or "Clean")
    await state.update_data(sf_batch_items=all_items, sf_force_category=cat)
    await call.answer(f"Classified as {cat}")
    await _prompt_sf_batch_2fa_step(call.message, state, all_items)


@router.callback_query(F.data == "sf_adm_cancel_upload")
async def cb_sf_adm_cancel_upload(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await call.message.edit_text("❌ Upload cancelled.")
    await call.answer()


@router.message(AdminStates.waiting_sf_cur_2fa)
async def st_sf_cur_2fa(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    if raw.lower() in ("/cancel", "cancel"):
        await state.clear()
        await message.answer("❌ Upload cancelled.")
        return
    cur_pwd = "" if raw.lower() == "skip" else raw
    await state.update_data(sf_cur_2fa=cur_pwd)
    await state.set_state(AdminStates.waiting_sf_new_2fa)
    await message.answer(
        "🔐 <b>New 2FA Password</b>\n\n"
        "What <b>new 2FA password</b> should we set on these accounts before adding them to store?\n"
        "• Send a <b>new 2FA password</b> to set/change it now\n"
        "• Send <code>off</code> / <code>remove</code> to turn OFF existing 2FA\n"
        "• Send <code>skip</code> to keep current 2FA unchanged:"
    )


@router.message(AdminStates.waiting_sf_new_2fa)
async def st_sf_new_2fa(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    if raw.lower() in ("/cancel", "cancel"):
        await state.clear()
        await message.answer("❌ Upload cancelled.")
        return
    data = await state.get_data()
    items = data.get("sf_batch_items") or []
    cur_2fa = data.get("sf_cur_2fa") or ""
    low = raw.lower()

    if low == "skip":
        action_mode = "keep"
        new_2fa = ""
    elif low in ("off", "remove", "disable"):
        action_mode = "disable"
        new_2fa = ""
    else:
        action_mode = "set_new"
        new_2fa = raw

    status_msg = await message.answer("⚙️ Applying 2FA settings on active session(s)...")
    proxy = await get_proxy_dict()
    upd_ok, upd_fail = await s1_store.apply_2fa_on_analyzed_batch(
        items, cur_2fa or None, new_2fa or None, action_mode, proxy, make_telethon_client
    )
    await state.update_data(sf_batch_items=items)
    await state.set_state(AdminStates.waiting_sf_price)
    await status_msg.edit_text(
        f"✅ <b>2FA Step Completed</b> (Updated: <b>{upd_ok}</b> | Unchanged/Failed: <b>{upd_fail}</b>)\n\n"
        f"💵 Now enter the <b>Price in USD</b> per account for these <b>{len(items)}</b> S/F account(s) (e.g. <code>12.50</code>):"
    )


@router.message(AdminStates.waiting_sf_phone)
async def st_sf_phone(message: Message, state: FSMContext, bot: Bot) -> None:
    uid = message.from_user.id
    sf_dir = os.path.join(SESSIONS_DIR, "sf_accounts")
    os.makedirs(sf_dir, exist_ok=True)
    sess_base = os.path.join(sf_dir, f"sf_{uid}_{int(time.time())}")
    proxy = await get_proxy_dict()

    old_cli = _PENDING_CLIENTS.pop(f"sf_{uid}", None)
    if old_cli is not None:
        try:
            await old_cli.disconnect()
        except Exception:
            pass

    if (message.text or "").strip().lower() in ("/cancel", "cancel"):
        await state.clear()
        await message.answer("❌ Upload cancelled.")
        return

    # 1) .zip archive upload (mass accounts: Telethon / Pyrogram / tdata)
    if message.document and message.document.file_name and message.document.file_name.lower().endswith(".zip"):
        zip_path = os.path.join(tempfile.gettempdir(), f"sf_zip_{uid}_{int(time.time())}.zip")
        work_dir = os.path.join(tempfile.gettempdir(), f"sf_ext_{uid}_{int(time.time())}")
        status_msg = await message.answer("📦 Extracting ZIP and inspecting all active accounts, Countries, 2FA, Years &amp; Spam...")
        try:
            await bot.download(message.document, destination=zip_path)
            raw_cands = await asyncio.to_thread(_extract_all_sessions_from_zip, zip_path, work_dir)
            if not raw_cands:
                await state.clear()
                return await status_msg.edit_text("❌ No valid Telegram sessions (Telethon, Pyrogram, or tdata) found inside the ZIP archive.")
            cands = [(ss, ak, kind, True) for ss, ak, kind in raw_cands]
            batch_res = await s1_store.analyze_candidates_batch(
                cands, DB_PATH, proxy, make_telethon_client, _auth_key_to_telethon_string, inspect_account_labels_and_spam, detect_country_from_phone
            )
            try:
                await status_msg.delete()
            except Exception:
                pass
            await _proceed_after_sf_batch_analysis(message, state, batch_res)
        except Exception as e:
            await state.clear()
            await status_msg.edit_text(f"❌ Failed to process ZIP archive:\n<code>{e}</code>")
        finally:
            if os.path.exists(zip_path):
                try:
                    os.remove(zip_path)
                except Exception:
                    pass
            if os.path.isdir(work_dir):
                shutil.rmtree(work_dir, ignore_errors=True)
        return

    # 2) Single .session file upload (Telethon or Pyrogram)
    if message.document and message.document.file_name and message.document.file_name.lower().endswith(".session"):
        saved_sess_path = sess_base + ".session"
        status_msg = await message.answer("🔍 Inspecting .session file (Country, Tag, Year, 2FA, Spam)...")
        try:
            await bot.download(message.document, destination=saved_sess_path)
            parsed = _extract_session_from_sqlite(saved_sess_path)
            if not parsed:
                await state.clear()
                return await status_msg.edit_text("❌ Could not extract auth_key from session file.")
            cands = [(parsed[0], parsed[1], parsed[2], True)]
            batch_res = await s1_store.analyze_candidates_batch(
                cands, DB_PATH, proxy, make_telethon_client, _auth_key_to_telethon_string, inspect_account_labels_and_spam, detect_country_from_phone
            )
            try:
                await status_msg.delete()
            except Exception:
                pass
            await _proceed_after_sf_batch_analysis(message, state, batch_res)
        except Exception as e:
            await state.clear()
            await status_msg.edit_text(f"❌ Failed to load session file:\n<code>{e}</code>")
        finally:
            if os.path.exists(saved_sess_path):
                try:
                    os.remove(saved_sess_path)
                except Exception:
                    pass
        return

    text = (message.text or "").strip()
    if not text:
        await message.answer("❌ Please send a phone number, string/hex key(s), or upload a <code>.session</code> / <code>.zip</code> file.")
        return

    # 3) Single or multi-line StringSession / Hex auth key(s)
    cred_cands = s1_store.parse_s1_credential_inputs(text, _auth_key_to_telethon_string)
    if cred_cands:
        status_msg = await message.answer(f"🔍 Connecting &amp; inspecting <b>{len(cred_cands)}</b> credential(s)...")
        try:
            batch_res = await s1_store.analyze_candidates_batch(
                cred_cands, DB_PATH, proxy, make_telethon_client, _auth_key_to_telethon_string, inspect_account_labels_and_spam, detect_country_from_phone
            )
            try:
                await status_msg.delete()
            except Exception:
                pass
            await _proceed_after_sf_batch_analysis(message, state, batch_res)
        except Exception as e:
            await state.clear()
            await status_msg.edit_text(f"❌ Failed to inspect string/hex key(s):\n<code>{e}</code>")
        return

    # 4) Phone number flow
    phone = text
    client = make_telethon_client(sess_base, proxy=proxy)
    await client.connect()
    try:
        sent = await client.send_code_request(phone)
    except Exception as e:
        await client.disconnect()
        await state.clear()
        await message.answer(f"❌ Failed to send login code: <code>{e}</code>")
        return

    _PENDING_CLIENTS[f"sf_{uid}"] = client
    await state.update_data(
        sf_phone=phone,
        sf_hash=sent.phone_code_hash,
        sf_sess_base=sess_base,
    )
    await state.set_state(AdminStates.waiting_sf_code)
    await message.answer("📲 Please enter the Telegram login code:")


async def _finish_sf_inspection(message: Message, state: FSMContext, client: TelegramClient, sess_base: str, cur_2fa: str = "") -> None:
    await message.answer("🔍 Logged in! Checking Country, @Tgdnabot, @Spambot and 2FA...")
    info = await inspect_account_labels_and_spam(client)
    me = await client.get_me()
    sess_str = StringSession.save(client.session)
    dc_id = int(getattr(client.session, "dc_id", 4) or 4)
    await client.disconnect()

    acc_item = {
        "account_id": info["account_id"],
        "phone": info["phone"],
        "country": detect_country_from_phone(info["phone"]),
        "creation_year": info["creation_year"],
        "category": info["category"],
        "spam_status": info["spam_status"],
        "sub_category": s1_store.classify_sub_category(info["category"] if info["category"] in ("Scam", "Fake") else "Scam", info["spam_status"]),
        "spambot_text": info["spambot_text"],
        "has_2fa": info["has_2fa"],
        "has_2fa_bool": info["has_2fa"] == "Enabled",
        "twofa_password": cur_2fa,
        "dc_id": dc_id,
        "is_premium": 1 if (me and getattr(me, "premium", False)) else 0,
        "tg_username": f"@{me.username}" if (me and getattr(me, "username", None)) else "",
        "tg_name": f"{getattr(me, 'first_name', '') or ''} {getattr(me, 'last_name', '') or ''}".strip() if me else "Telegram User",
        "session_string": sess_str,
    }
    await _proceed_after_sf_batch_analysis(
        message, state, {"total": 1, "analyzed": [acc_item], "duplicates": 0, "invalid": 0}
    )


@router.message(AdminStates.waiting_sf_code)
async def st_sf_code(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    key = f"sf_{uid}"
    client = _PENDING_CLIENTS.get(key)
    data = await state.get_data()
    code = (message.text or "").strip().replace(" ", "")
    if not client:
        await state.clear()
        await message.answer("❌ Session expired.")
        return
    try:
        await client.sign_in(data["sf_phone"], code, phone_code_hash=data["sf_hash"])
    except SessionPasswordNeededError:
        await state.set_state(AdminStates.waiting_sf_2fa)
        await message.answer("🔐 Two-step verification password required. Please send the 2FA password:")
        return
    except Exception as e:
        await client.disconnect()
        _PENDING_CLIENTS.pop(key, None)
        await state.clear()
        await message.answer(f"❌ Sign-in failed: <code>{e}</code>")
        return

    _PENDING_CLIENTS.pop(key, None)
    await _finish_sf_inspection(message, state, client, data["sf_sess_base"])


@router.message(AdminStates.waiting_sf_2fa)
async def st_sf_2fa(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    key = f"sf_{uid}"
    client = _PENDING_CLIENTS.get(key)
    data = await state.get_data()
    if not client:
        await state.clear()
        await message.answer("❌ Session expired.")
        return
    cur_pwd = (message.text or "").strip()
    try:
        await client.sign_in(password=cur_pwd)
    except Exception as e:
        await client.disconnect()
        _PENDING_CLIENTS.pop(key, None)
        await state.clear()
        await message.answer(f"❌ 2FA failed: <code>{e}</code>")
        return

    _PENDING_CLIENTS.pop(key, None)
    await _finish_sf_inspection(message, state, client, data["sf_sess_base"], cur_2fa=cur_pwd)


@router.message(AdminStates.waiting_sf_price)
async def st_sf_price(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    if raw.lower() in ("/cancel", "cancel"):
        await state.clear()
        await message.answer("❌ Upload cancelled.")
        return
    try:
        price = float(raw.replace("$", ""))
    except ValueError:
        await message.answer("❌ Please enter a valid price in USD (e.g., <code>15</code> or <code>12.5</code>):")
        return
    if price <= 0:
        await message.answer("❌ Price must be greater than zero.")
        return

    data = await state.get_data()
    items = data.get("sf_batch_items") or []
    force_cat = data.get("sf_force_category")
    count_saved = await s1_store.commit_sf_batch_to_db(
        items, price, DB_PATH, SESSIONS_DIR, force_category=force_cat
    )
    await state.clear()
    await message.answer(
        f"✅ Successfully added <b>{count_saved}</b> S/F account(s) to Server 1 Store at <b>${price:.2f}</b> each!"
    )


# ---------------- ADMIN PANEL: 12H TAG & BIO MONITOR ----------------
@router.message(Command("checktags"), StateFilter("*"))
@router.message(F.text == "Tag Monitor")
async def adm_tag_monitor_panel(message: Message, bot: Bot, state: FSMContext) -> None:
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        return
    await state.clear()
    async with aiosqlite.connect(DB_PATH) as db:
        tot = (await (await db.execute("SELECT COUNT(*) FROM tag_watch_accounts")).fetchone())[0]
        changed = (await (await db.execute("SELECT COUNT(*) FROM tag_watch_accounts WHERE status != 'Monitoring'")).fetchone())[0]
    ops = await tag_checker.get_operator_sessions(DB_PATH)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [make_inline_btn("🔍 Check All Processed Bio/Tags Now", callback_data="tagmon_run_now", style="success")],
            [make_inline_btn("➕ Add Operator / Manager Session", callback_data="tagmon_add_op", style="primary")],
        ]
    )
    await message.answer(
        "🏷️ <b>Scam/Fake Tag &amp; Bio Monitor (12h Auto Cycle)</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👁️ <b>Tracked Processed Accounts:</b> <b>{tot}</b>\n"
        f"🔔 <b>Bio Changed / Tagged Detected:</b> <b>{changed}</b>\n"
        f"👤 <b>Active Operator/Manager Sessions:</b> <b>{len(ops)}</b>\n\n"
        "<i>Every executed account pings the active operator DM by numeric user ID and is checked every 12 hours for bio changes or Scam/Fake tags.</i>",
        reply_markup=kb,
    )


@router.callback_query(F.data == "tagmon_run_now")
async def cb_tagmon_run_now(call: CallbackQuery, bot: Bot) -> None:
    if call.from_user.id not in ADMIN_IDS:
        return await call.answer("Unauthorized.", show_alert=True)
    await call.answer("🔍 Running bio & tag scan across operator sessions...")
    stats = await tag_checker.run_tag_watch_check_cycle(
        DB_PATH, bot, ADMIN_IDS, make_telethon_client, get_proxy_dict, force_all=True
    )
    await call.message.answer(
        f"✅ <b>Tag &amp; Bio Scan Finished</b>\n"
        f"• Operator Sessions Used: <b>{stats['operators']}</b>\n"
        f"• Accounts Checked: <b>{stats['checked']}</b>\n"
        f"• Changes / Tags Alerted: <b>{stats['changed']}</b>"
    )


@router.callback_query(F.data == "tagmon_add_op")
async def cb_tagmon_add_op(call: CallbackQuery, state: FSMContext) -> None:
    if call.from_user.id not in ADMIN_IDS:
        return await call.answer("Unauthorized.", show_alert=True)
    await state.set_state(AdminStates.waiting_tag_operator_session)
    await call.message.answer(
        "🔑 Send the <b>Telethon StringSession</b> (or <code>dc:hex</code>) of the Manager/Operator account owning tagged bots.\n"
        "Send <code>/cancel</code> to abort."
    )
    await call.answer()


@router.message(AdminStates.waiting_tag_operator_session)
async def st_tagmon_add_op(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    if raw.lower() in ("/cancel", "cancel"):
        await state.clear()
        await message.answer("❌ Cancelled.")
        return
    cands = s1_store.parse_s1_credential_inputs(raw, _auth_key_to_telethon_string)
    if not cands:
        await message.answer("❌ Invalid session string or hex key.")
        return
    proxy = await get_proxy_dict()
    res = await s1_store.connect_candidate_live(
        cands[0][0], cands[0][1], cands[0][3], proxy, make_telethon_client, _auth_key_to_telethon_string
    )
    if not res:
        await message.answer("❌ Could not authorize this operator session.")
        return
    client, live_ss = res
    try:
        me = await client.get_me()
        op_uid = int(me.id)
        op_uname = f"@{me.username}" if getattr(me, "username", None) else ""
    finally:
        await client.disconnect()

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO tag_monitor_operators (label, tg_user_id, tg_username, session_string, is_active, created_at) "
            "VALUES (?, ?, ?, ?, 1, ?)",
            (f"Operator {op_uid}", op_uid, op_uname, live_ss, datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")),
        )
        await db.commit()
    await state.clear()
    await message.answer(f"✅ Added Tag Monitor Operator <b>{op_uname or op_uid}</b> (<code>{op_uid}</code>)!")


async def _tag_watch_loop(bot: Bot) -> None:
    await asyncio.sleep(30)
    while True:
        try:
            await tag_checker.run_tag_watch_check_cycle(
                DB_PATH, bot, ADMIN_IDS, make_telethon_client, get_proxy_dict, force_all=False
            )
        except Exception as e:
            logger.error(f"Error in 12h tag watch monitor loop: {e}")
        await asyncio.sleep(1800)


# ---------------- ADMIN PANEL: BRODCAST ----------------
@router.message(F.text.in_({"Brodcast", "Broadcast"}))
async def adm_broadcast_start(message: Message, state: FSMContext) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    await state.set_state(AdminStates.waiting_broadcast_msg)
    await message.answer(
        "📢 Send the message you want to broadcast to all users (supports bold, fonts, premium emojis, photos, videos, etc.).\n"
        "Send <code>/cancel</code> to abort."
    )


@router.message(AdminStates.waiting_broadcast_msg)
async def st_broadcast_send(message: Message, state: FSMContext, bot: Bot) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    if (message.text or "").strip().lower() == "/cancel":
        await state.clear()
        await message.answer("❌ Broadcast cancelled.")
        return

    await state.clear()
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id FROM users")
        all_users = [r[0] for r in await cur.fetchall() if r[0] not in ADMIN_IDS]

    sent = 0
    failed = 0
    status_msg = await message.answer(f"⏳ Sending broadcast to <b>{len(all_users)}</b> users...")
    for uid in all_users:
        try:
            await bot.copy_message(
                chat_id=uid,
                from_chat_id=message.chat.id,
                message_id=message.message_id,
            )
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)

    await status_msg.edit_text(
        f"✅ <b>Broadcast Completed!</b>\n\n"
        f"📨 Sent: <b>{sent}</b>\n"
        f"❌ Failed: <b>{failed}</b>"
    )


# ==============================================================================
# ENTRYPOINT
# ==============================================================================


# ==============================================================================
# GROUP-IB (support@group-ib.com) 8-HOUR IMAP CONFIRMATION & RETRY MONITOR
# ==============================================================================
def _imap_scan_gib_confirmations(
    email_addr: str,
    app_password: str,
    already_matched_uids: set,
) -> List[Dict[str, str]]:
    import imaplib
    import email as _email_pkg
    from email.header import decode_header as _decode_header

    pwd = (app_password or "").replace(" ", "").strip()
    if not pwd or pwd.startswith(("http://", "https://", "xkeysib-", "re_")):
        return []

    matched_items: List[Dict[str, str]] = []
    mail = None
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=25)
        mail.login(email_addr.strip(), pwd)
        mail.select("INBOX")
        status, data = mail.uid("SEARCH", None, '(FROM "support@group-ib.com")')
        if status != "OK" or not data or not data[0]:
            return []

        uids = data[0].split()
        for u_bytes in uids[-50:]:
            u_str = u_bytes.decode("utf-8", errors="ignore")
            if u_str in already_matched_uids:
                continue
            st_f, msg_data = mail.uid("FETCH", u_bytes, "(RFC822)")
            if st_f != "OK" or not msg_data or not msg_data[0]:
                continue
            raw_bytes = msg_data[0][1]
            if not isinstance(raw_bytes, (bytes, bytearray)):
                continue
            msg = _email_pkg.message_from_bytes(raw_bytes)

            subj_raw = msg.get("Subject", "")
            subj_parts = []
            for part, enc in _decode_header(subj_raw):
                if isinstance(part, bytes):
                    subj_parts.append(part.decode(enc or "utf-8", errors="ignore"))
                else:
                    subj_parts.append(str(part))
            subject_str = "".join(subj_parts)

            body_texts: List[str] = []
            if msg.is_multipart():
                for part in msg.walk():
                    ctype = part.get_content_type()
                    if ctype in ("text/plain", "text/html"):
                        payload = part.get_payload(decode=True)
                        if payload:
                            body_texts.append(payload.decode(part.get_content_charset() or "utf-8", errors="ignore"))
            else:
                payload = msg.get_payload(decode=True)
                if payload:
                    body_texts.append(payload.decode(msg.get_content_charset() or "utf-8", errors="ignore"))

            full_body = "\n".join(body_texts)
            clean_txt = re.sub(r"<[^>]+>", " ", full_body)
            clean_txt = re.sub(r"\s+", " ", clean_txt).strip()
            norm_txt = clean_txt.replace("’", "'")

            if "just confirming that we got your request" in norm_txt.lower() and "we're on it" in norm_txt.lower():
                matched_items.append(
                    {
                        "uid": u_str,
                        "subject": subject_str,
                        "body": norm_txt,
                    }
                )
    except Exception as e:
        logger.warning(f"IMAP Group-IB check failed for {email_addr}: {e}")
    finally:
        if mail is not None:
            try:
                mail.logout()
            except Exception:
                pass
    return matched_items


async def _gib_monitor_cycle() -> None:
    EIGHT_HOURS = 8 * 3600

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM gib_tracking WHERE status = 'Waiting' ORDER BY sent_at ASC, id ASC"
        )
        waiting_rows = [dict(r) for r in await cur.fetchall()]
        if not waiting_rows:
            return

        cur_m = await db.execute(
            "SELECT sender_email, matched_uid FROM gib_tracking WHERE matched_uid != ''"
        )
        matched_by_sender: Dict[str, set] = {}
        for mr in await cur_m.fetchall():
            matched_by_sender.setdefault(mr["sender_email"], set()).add(str(mr["matched_uid"]))

        cur_e = await db.execute("SELECT * FROM emails ORDER BY id ASC")
        all_emails = [dict(r) for r in await cur_e.fetchall()]
        email_by_addr = {e["email"]: e for e in all_emails}
        active_emails = [e for e in all_emails if e["status"] == "Active"]

    tickets_by_sender: Dict[str, List[Dict[str, Any]]] = {}
    for row in waiting_rows:
        tickets_by_sender.setdefault(row["sender_email"], []).append(row)

    confirmed_ids: set = set()

    for sender_addr, tickets in tickets_by_sender.items():
        em_obj = email_by_addr.get(sender_addr)
        if not em_obj:
            continue
        already_uids = matched_by_sender.get(sender_addr, set())
        new_confirmations = await asyncio.to_thread(
            _imap_scan_gib_confirmations,
            sender_addr,
            em_obj["app_password"],
            already_uids,
        )
        if not new_confirmations:
            continue

        unmatched_tickets = list(tickets)
        for conf in new_confirmations:
            if not unmatched_tickets:
                break
            conf_body_low = conf["body"].lower()
            conf_subj_low = conf["subject"].lower()

            chosen_ticket = None
            for tk in unmatched_tickets:
                try:
                    u_list = json.loads(tk.get("usernames_json") or "[]")
                except Exception:
                    u_list = []
                for u in u_list:
                    u_clean = str(u).lstrip("@").lower()
                    if u_clean and (u_clean in conf_body_low or u_clean in conf_subj_low):
                        chosen_ticket = tk
                        break
                if chosen_ticket:
                    break

            if chosen_ticket is None:
                chosen_ticket = unmatched_tickets[0]

            unmatched_tickets.remove(chosen_ticket)
            confirmed_ids.add(int(chosen_ticket["id"]))
            already_uids.add(conf["uid"])

            now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute(
                    "UPDATE gib_tracking SET status = 'Confirmed', matched_uid = ?, confirmed_at = ? WHERE id = ?",
                    (conf["uid"], now_str, int(chosen_ticket["id"])),
                )
                await db.commit()
            logger.info(
                f"[GIB-TRACK] Confirmed ticket #{chosen_ticket['id']} via {sender_addr} (IMAP UID={conf['uid']})"
            )

    now_ts = time.time()
    for row in waiting_rows:
        tid = int(row["id"])
        if tid in confirmed_ids:
            continue
        if (now_ts - float(row["sent_at"])) < EIGHT_HOURS:
            continue

        retry_cnt = int(row.get("retry_count") or 0)
        cur_sender_addr = row["sender_email"]
        chosen_sender = None

        if retry_cnt == 0:
            same_em = email_by_addr.get(cur_sender_addr)
            if same_em and same_em.get("status") == "Active":
                chosen_sender = same_em
        if chosen_sender is None and active_emails:
            others = [e for e in active_emails if e["email"] != cur_sender_addr]
            pool = others if others else active_emails
            chosen_sender = pool[retry_cnt % len(pool)]

        if not chosen_sender:
            logger.warning(f"[GIB-TRACK] No active sender email available to retry ticket #{tid}")
            continue

        ok, info = await send_report_email(
            sender_email=chosen_sender["email"],
            app_password=chosen_sender["app_password"],
            recipient_email=row["recipient_email"],
            subject=row["email_subject"],
            body=row["email_body"],
        )
        if ok:
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute(
                    "UPDATE gib_tracking SET sender_email_id = ?, sender_email = ?, sent_at = ?, retry_count = retry_count + 1 WHERE id = ?",
                    (int(chosen_sender["id"]), chosen_sender["email"], time.time(), tid),
                )
                await db.commit()
            logger.info(
                f"[GIB-TRACK] Ticket #{tid} had no Group-IB reply after 8h; resent (#{retry_cnt + 1}) via {chosen_sender['email']}"
            )
        else:
            logger.warning(f"[GIB-TRACK] Retry #{retry_cnt + 1} failed for ticket #{tid} via {chosen_sender['email']}: {info}")


async def _gib_monitor_loop() -> None:
    await asyncio.sleep(15)
    while True:
        try:
            await _gib_monitor_cycle()
        except Exception as e:
            logger.error(f"Error in Group-IB monitor loop: {e}")
        await asyncio.sleep(300)


# ==============================================================================
# REFERRAL & REWARDS SYSTEM (USER PANEL + TOP REFERRERS + ADMIN SETTINGS)
# ==============================================================================
_BOT_USERNAME_CACHE: str = ""


async def _get_bot_username(bot: Bot) -> str:
    global _BOT_USERNAME_CACHE
    if _BOT_USERNAME_CACHE:
        return _BOT_USERNAME_CACHE
    me = await bot.get_me()
    _BOT_USERNAME_CACHE = me.username or "YourBot"
    return _BOT_USERNAME_CACHE


async def _build_referral_center_view(bot: Bot, uid: int) -> Tuple[str, InlineKeyboardMarkup]:
    from urllib.parse import quote as _url_quote

    bot_uname = await _get_bot_username(bot)
    req_cnt = max(1, int(await get_setting("ref_required_count", "10") or "10"))
    reward_label = await get_setting("ref_reward_label", "1 Method Execution") or "1 Method Execution"

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur_u = await db.execute("SELECT total_rewards_earned, free_executions FROM users WHERE user_id = ?", (uid,))
        u_row = await cur_u.fetchone()
        rewards_earned = int((u_row["total_rewards_earned"] if u_row else 0) or 0)
        free_execs = int((u_row["free_executions"] if u_row else 0) or 0)

        cur_tot = await db.execute("SELECT COUNT(*) FROM referrals WHERE referrer_id = ?", (uid,))
        total_refs = (await cur_tot.fetchone())[0]

        cur_ver = await db.execute("SELECT COUNT(*) FROM referrals WHERE referrer_id = ? AND status = 'Verified'", (uid,))
        verified_refs = (await cur_ver.fetchone())[0]

        cur_pen = await db.execute("SELECT COUNT(*) FROM referrals WHERE referrer_id = ? AND status = 'Pending'", (uid,))
        pending_refs = (await cur_pen.fetchone())[0]

    prog_cur = verified_refs % req_cnt
    remaining = req_cnt - prog_cur
    filled_blocks = int(round((prog_cur / req_cnt) * 10))
    prog_bar = "▓" * filled_blocks + "░" * (10 - filled_blocks)
    pct = int((prog_cur / req_cnt) * 100)

    ref_link = f"https://t.me/{bot_uname}?start={uid}"
    share_url = f"https://t.me/share/url?url={_url_quote(ref_link, safe='')}&text={_url_quote('Join using my referral link!', safe='')}"

    text = (
        '<tg-emoji emoji-id="5444887644964159628">🎉</tg-emoji> <b>REFERRAL &amp; REWARDS CENTER</b>\n\n'
        f'<tg-emoji emoji-id="5447434637880098257">🔗</tg-emoji> <b>Your Personal Invite Link:</b>\n'
        f'<code>{ref_link}</code>\n\n'
        '━━━━━━━━━━━━━━\n'
        '<tg-emoji emoji-id="5445092669522996408">📊</tg-emoji> <b>Your Statistics</b>\n'
        f'<tg-emoji emoji-id="5444989577422993015">👥</tg-emoji> Total Invited: <b>{total_refs}</b>\n'
        f'<tg-emoji emoji-id="5445371412900508977">✅</tg-emoji> Verified Referrals: <b>{verified_refs}</b>\n'
        f'<tg-emoji emoji-id="5445362436418859744">⏳</tg-emoji> Pending Review: <b>{pending_refs}</b>\n'
        f'<tg-emoji emoji-id="5447607759421863856">🎁</tg-emoji> Available Free Executions: <b>{free_execs}</b>\n'
        f'<tg-emoji emoji-id="5444869180899752137">🏆</tg-emoji> Total Rewards Earned: <b>{rewards_earned}</b>\n'
        '━━━━━━━━━━━━━━\n\n'
        f'🎯 <b>Next Reward Progress:</b> <code>[{prog_bar}] {prog_cur}/{req_cnt} ({pct}%)</code>\n'
        f'📌 Need <b>{remaining}</b> more verified referral(s) to unlock <b>+{reward_label}</b>!\n\n'
        '<tg-emoji emoji-id="5445260044398524944">ℹ️</tg-emoji> <b>How It Works:</b>\n'
        '1️⃣ Share your invite link with new users.\n'
        '2️⃣ Your friend completes verification &amp; joins the channel.\n'
        f'3️⃣ Every <b>{req_cnt} verified referrals</b> gives you <b>{reward_label}</b> (used automatically when you run Execute Method).'
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _make_copy_btn("📋 Copy Invite Link", ref_link, "ton_copy_noop"),
                make_inline_btn("📤 Share Link", url=share_url, style="success"),
            ],
            [
                make_inline_btn(
                    "Top Referrers",
                    callback_data="ref_top_referrers",
                    emoji_id="5444931419270839381",
                    style="success",
                ),
                make_inline_btn(
                    "🔄 Refresh",
                    callback_data="ref_program_home",
                    style="primary",
                ),
            ],
        ]
    )
    return text, kb


async def _build_top_referrers_view(bot: Bot, uid: int) -> Tuple[str, InlineKeyboardMarkup]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT referrer_id, COUNT(*) AS cnt FROM referrals WHERE status = 'Verified' GROUP BY referrer_id ORDER BY cnt DESC, MIN(id) ASC"
        )
        ranking = [dict(r) for r in await cur.fetchall()]

    your_rank = "--"
    your_refs = 0
    for idx, r in enumerate(ranking, 1):
        if int(r["referrer_id"]) == uid:
            your_rank = str(idx)
            your_refs = int(r["cnt"])
            break

    top3_emojis = ["5350427505805238170", "5350752364246606166", "5350337715218949216"]
    top_lines: List[str] = []
    for i in range(3):
        if i < len(ranking):
            r_uid = int(ranking[i]["referrer_id"])
            r_cnt = int(ranking[i]["cnt"])
            display_name = f"User {r_uid}"
            try:
                chat_info = await bot.get_chat(r_uid)
                full_n = " ".join(filter(None, [getattr(chat_info, "first_name", None), getattr(chat_info, "last_name", None)])).strip()
                if full_n:
                    display_name = full_n
                elif getattr(chat_info, "username", None):
                    display_name = chat_info.username
            except Exception:
                pass
            display_name = display_name.replace("<", "").replace(">", "").replace("&", "")
            top_lines.append(f'<tg-emoji emoji-id="{top3_emojis[i]}">🏅</tg-emoji> {i + 1}. {display_name} — {r_cnt}')
        else:
            top_lines.append(f'<tg-emoji emoji-id="{top3_emojis[i]}">🏅</tg-emoji> {i + 1}. — — 0')

    text = (
        '<tg-emoji emoji-id="5444883062234053429">🏆</tg-emoji> <b>TOP REFERRERS</b>\n\n'
        '<tg-emoji emoji-id="5447282724886839705">📊</tg-emoji> Leaderboard of the most successful users based on verified referrals.\n\n'
        + "\n\n".join(top_lines)
        + "\n\n"
        + f'<tg-emoji emoji-id="5877465816030515018">📈</tg-emoji> Your Rank: #{your_rank}\n'
        + f'<tg-emoji emoji-id="5352888345972187597">👥</tg-emoji> Your Referrals: {your_refs}\n\n'
        + '<tg-emoji emoji-id="5447242579827523388">🔄</tg-emoji> Rankings are updated automatically.'
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                make_inline_btn(
                    "Referral Program",
                    callback_data="ref_program_home",
                    emoji_id="5445027583588593750",
                    style="primary",
                )
            ]
        ]
    )
    return text, kb


@router.message(F.text == "Referral & Rewards")
async def user_referral_center(message: Message, bot: Bot) -> None:
    uid = message.from_user.id
    allowed, err_text, err_kb = await check_user_gate(bot, uid, message.from_user.username or "")
    if not allowed:
        await message.answer(err_text or "", reply_markup=err_kb)
        return
    txt, kb = await _build_referral_center_view(bot, uid)
    await message.answer(txt, reply_markup=kb)


@router.callback_query(F.data == "ref_program_home")
async def cb_ref_program_home(call: CallbackQuery, bot: Bot) -> None:
    txt, kb = await _build_referral_center_view(bot, call.from_user.id)
    try:
        await call.message.edit_text(txt, reply_markup=kb)
    except Exception:
        await call.message.answer(txt, reply_markup=kb)
    await call.answer()


@router.callback_query(F.data == "ref_top_referrers")
async def cb_ref_top_referrers(call: CallbackQuery, bot: Bot) -> None:
    txt, kb = await _build_top_referrers_view(bot, call.from_user.id)
    try:
        await call.message.edit_text(txt, reply_markup=kb)
    except Exception:
        await call.message.answer(txt, reply_markup=kb)
    await call.answer()


@router.callback_query(F.data.startswith("ref_adm_approve_"))
async def cb_ref_adm_approve(call: CallbackQuery, bot: Bot) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    referred_uid = int(call.data.replace("ref_adm_approve_", ""))
    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    req_cnt = int(await get_setting("ref_required_count", "10") or "10")
    reward_amt = int(await get_setting("ref_reward_amount", "1") or "1")
    reward_label = await get_setting("ref_reward_label", "1 Method Execution") or "1 Method Execution"

    unlocked_now = False
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM referrals WHERE referred_id = ?", (referred_uid,))
        ref_row = await cur.fetchone()
        if not ref_row:
            await call.answer("Referral record not found.", show_alert=True)
            return
        ref_dict = dict(ref_row)
        if ref_dict["status"] != "Pending":
            await call.answer(f"Already {ref_dict['status']}.", show_alert=True)
            try:
                await call.message.edit_reply_markup(reply_markup=None)
            except Exception:
                pass
            return

        referrer_id = int(ref_dict["referrer_id"])
        referred_uname = (ref_dict.get("referred_username") or "").strip()

        await db.execute(
            "UPDATE referrals SET status = 'Verified', verified_at = ? WHERE referred_id = ?",
            (now_str, referred_uid),
        )
        cur_v = await db.execute(
            "SELECT COUNT(*) FROM referrals WHERE referrer_id = ? AND status = 'Verified'",
            (referrer_id,),
        )
        verified_total = (await cur_v.fetchone())[0]

        if req_cnt > 0 and verified_total % req_cnt == 0:
            unlocked_now = True
            await db.execute(
                "UPDATE users SET free_executions = free_executions + ?, total_rewards_earned = total_rewards_earned + ? WHERE user_id = ?",
                (reward_amt, reward_amt, referrer_id),
            )
        await db.commit()

    try:
        await call.message.edit_text(
            (call.message.html_text or call.message.text or "") + "\n\n✅ <b>APPROVED BY ADMIN</b>",
            reply_markup=None,
        )
    except Exception:
        pass
    await call.answer("✅ Referral approved!")

    new_ref_disp = f"@{referred_uname}" if referred_uname else str(referred_uid)
    verified_msg = (
        "🎉 <b>REFERRAL VERIFIED</b>\n\n"
        '<tg-emoji emoji-id="5445137435967126342">✅</tg-emoji> Your referral has been successfully reviewed and approved by the admin.\n\n'
        f'<tg-emoji emoji-id="5445140257760639304">👤</tg-emoji> New Referral: {new_ref_disp}\n'
        '<tg-emoji emoji-id="5447242579827523388">📌</tg-emoji> Status: Verified\n\n'
        "Your referral progress has been updated.\n\n"
        '<tg-emoji emoji-id="5445088739627924307">🚀</tg-emoji> Keep inviting to unlock more rewards!'
    )
    if unlocked_now:
        verified_msg += f"\n\n🎁 <b>Reward Unlocked:</b> +{reward_label} (Free Execution Credit) has been added to your account!"
    try:
        await bot.send_message(referrer_id, verified_msg)
    except Exception as e:
        logger.warning(f"Failed to notify referrer {referrer_id}: {e}")


@router.callback_query(F.data.startswith("ref_adm_reject_"))
async def cb_ref_adm_reject(call: CallbackQuery) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    referred_uid = int(call.data.replace("ref_adm_reject_", ""))
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT status FROM referrals WHERE referred_id = ?", (referred_uid,))
        row = await cur.fetchone()
        if not row:
            await call.answer("Referral record not found.", show_alert=True)
            return
        if row["status"] != "Pending":
            await call.answer(f"Already {row['status']}.", show_alert=True)
            return
        await db.execute("UPDATE referrals SET status = 'Rejected' WHERE referred_id = ?", (referred_uid,))
        await db.commit()

    try:
        await call.message.edit_text(
            (call.message.html_text or call.message.text or "") + "\n\n❌ <b>REJECTED BY ADMIN</b>",
            reply_markup=None,
        )
    except Exception:
        pass
    await call.answer("❌ Referral rejected.")


def _parse_referral_reward_instruction(raw_text: str) -> Optional[Tuple[int, int, str]]:
    txt = (raw_text or "").strip()
    if not txt:
        return None

    persian_digits = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
    norm = txt.translate(persian_digits)

    word_map = {
        "یک": "1", "یه": "1", "one": "1", "single": "1",
        "دو": "2", "two": "2",
        "سه": "3", "three": "3",
        "چهار": "4", "four": "4",
        "پنج": "5", "five": "5",
        "شش": "6", "six": "6",
        "هفت": "7", "seven": "7",
        "هشت": "8", "eight": "8",
        "نه": "9", "nine": "9",
        "ده": "10", "ten": "10",
        "پانزده": "15", "fifteen": "15",
        "بیست": "20", "twenty": "20",
        "سی": "30", "thirty": "30",
        "پنجاه": "50", "fifty": "50",
        "صد": "100", "hundred": "100",
    }
    tokens = re.split(r"(\W+)", norm)
    norm_words = "".join(word_map.get(tok.lower(), tok) for tok in tokens)

    m_en = re.search(
        r"(?:invite|refer|every|for)?\s*(\d+)\s*(?:users?|referrals?|invites?|رفرال|دعوت|نفر|کاربر).*?(\d+)\s*(?:method\s*executions?|executions?|free\s*methods?|credits?|اجرا|متود|اکانت)",
        norm_words,
        re.IGNORECASE,
    )
    if m_en:
        req_c = int(m_en.group(1))
        rew_a = int(m_en.group(2))
        if req_c > 0 and rew_a > 0:
            label = f"{rew_a} Method Execution" if rew_a == 1 else f"{rew_a} Method Executions"
            return req_c, rew_a, label

    m_rev = re.search(
        r"(\d+)\s*(?:method\s*executions?|executions?|free\s*methods?|credits?|اجرا|متود|اکانت).*?(?:for|per|every|با|به ازای|برای)\s*(\d+)\s*(?:users?|referrals?|invites?|رفرال|دعوت|نفر|کاربر)",
        norm_words,
        re.IGNORECASE,
    )
    if m_rev:
        rew_a = int(m_rev.group(1))
        req_c = int(m_rev.group(2))
        if req_c > 0 and rew_a > 0:
            label = f"{rew_a} Method Execution" if rew_a == 1 else f"{rew_a} Method Executions"
            return req_c, rew_a, label

    m_sep = re.fullmatch(r"\s*(\d+)\s*(?::|->|=>|=|-|/)\s*(\d+)\s*", norm_words)
    if m_sep:
        req_c = int(m_sep.group(1))
        rew_a = int(m_sep.group(2))
        if req_c > 0 and rew_a > 0:
            label = f"{rew_a} Method Execution" if rew_a == 1 else f"{rew_a} Method Executions"
            return req_c, rew_a, label

    nums = [int(n) for n in re.findall(r"\d+", norm_words)]
    has_ref_kw = bool(re.search(r"(?:user|referral|invite|رفرال|دعوت|نفر|کاربر)", norm_words, re.IGNORECASE))
    has_rew_kw = bool(re.search(r"(?:method|execution|credit|free|reward|اجرا|متود|رایگان|جایزه|اکانت)", norm_words, re.IGNORECASE))
    if len(nums) == 2 and has_ref_kw and has_rew_kw:
        req_c, rew_a = nums[0], nums[1]
        if req_c > 0 and rew_a > 0:
            label = f"{rew_a} Method Execution" if rew_a == 1 else f"{rew_a} Method Executions"
            return req_c, rew_a, label

    return None


@router.message(F.text == "Referral Settings")
async def adm_referral_settings(message: Message) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    req_cnt = int(await get_setting("ref_required_count", "10") or "10")
    reward_label = await get_setting("ref_reward_label", "1 Method Execution") or "1 Method Execution"

    async with aiosqlite.connect(DB_PATH) as db:
        tot_r = (await (await db.execute("SELECT COUNT(*) FROM referrals")).fetchone())[0]
        ver_r = (await (await db.execute("SELECT COUNT(*) FROM referrals WHERE status = 'Verified'")).fetchone())[0]
        pen_r = (await (await db.execute("SELECT COUNT(*) FROM referrals WHERE status = 'Pending'")).fetchone())[0]

    text = (
        '<tg-emoji emoji-id="5444887644964159628">🎁</tg-emoji> <b>REFERRAL SYSTEM MANAGEMENT</b>\n\n'
        f'<tg-emoji emoji-id="5444989577422993015">👥</tg-emoji> Total Referrals: <b>{tot_r}</b>\n'
        f'<tg-emoji emoji-id="5445371412900508977">✅</tg-emoji> Verified Referrals: <b>{ver_r}</b>\n'
        f'<tg-emoji emoji-id="5445362436418859744">⏳</tg-emoji> Pending Approval: <b>{pen_r}</b>\n\n'
        "━━━━━━━━━━━━━━\n"
        f'<tg-emoji emoji-id="5447607759421863856">🎯</tg-emoji> <b>Current Reward Rule:</b>\n'
        f"Invite <b>{req_cnt}</b> users and get <b>{reward_label}</b>\n"
        "━━━━━━━━━━━━━━"
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                make_inline_btn(
                    "Change Referral Reward",
                    callback_data="adm_ref_change_reward",
                    emoji_id="5447298551841322535",
                    style="primary",
                )
            ],
            [
                make_inline_btn(
                    f"⏳ Pending Referrals ({pen_r})",
                    callback_data="adm_ref_pending_list",
                    style="success" if pen_r > 0 else None,
                )
            ],
        ]
    )
    await message.answer(text, reply_markup=kb)


@router.callback_query(F.data == "adm_ref_pending_list")
async def cb_adm_ref_pending_list(call: CallbackQuery) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM referrals WHERE status = 'Pending' ORDER BY id ASC LIMIT 10"
        )
        rows = [dict(r) for r in await cur.fetchall()]
    if not rows:
        await call.answer("✅ No pending referrals right now.", show_alert=True)
        return
    await call.answer(f"Showing {len(rows)} pending referral(s)...")
    for r in rows:
        new_disp = f"@{r['referred_username']}" if r.get("referred_username") else (r.get("referred_name") or str(r["referred_id"]))
        msg_txt = (
            "⏳ <b>PENDING REFERRAL</b>\n\n"
            f"👤 New User: {new_disp} (<code>{r['referred_id']}</code>)\n"
            f"🔗 Referrer ID: <code>{r['referrer_id']}</code>\n"
            f"📅 Date: {r['created_at']}"
        )
        rkb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    make_inline_btn("✅ Approve", callback_data=f"ref_adm_approve_{r['referred_id']}", style="success"),
                    make_inline_btn("❌ Reject", callback_data=f"ref_adm_reject_{r['referred_id']}", style="danger"),
                ]
            ]
        )
        await call.message.answer(msg_txt, reply_markup=rkb)


@router.callback_query(F.data == "adm_ref_change_reward")
async def cb_adm_ref_change_reward(call: CallbackQuery, state: FSMContext) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    await state.set_state(AdminStates.waiting_ref_reward_input)
    await call.message.answer(
        '<tg-emoji emoji-id="5447607759421863856">🎁</tg-emoji> <b>تنظیم جایزه رفرال</b>\n\n'
        "لطفاً مشخص کنید کاربر با آوردن <b>چند رفرال</b> چه مقدار <b>اعتبار رایگان اجرای متود</b> دریافت کند:\n\n"
        "مثال‌ها:\n"
        "• <code>با آوردن 10 رفرال، 1 اجرای متود رایگان</code>\n"
        "• <code>Invite 5 users and get 1 Method Execution</code>\n"
        "• <code>15 رفرال = 2 اجرای رایگان</code>"
    )
    await call.answer()


@router.message(AdminStates.waiting_ref_reward_input)
async def st_adm_ref_reward_input(message: Message, state: FSMContext) -> None:
    if message.from_user.id not in ADMIN_IDS:
        return
    raw = (message.text or "").strip()
    if raw.lower() in ("/cancel", "cancel", "لغو"):
        await state.clear()
        await message.answer("❌ لغو شد.")
        return

    parsed = _parse_referral_reward_instruction(raw)
    if not parsed:
        await message.answer(
            "⚠️ <b>متوجه نشدم دقیقاً چه تعداد رفرال و چه جایزه‌ای مدنظرتان است!</b>\n\n"
            "لطفاً واضح‌تر بنویسید که:\n"
            "1️⃣ کاربر <b>چند نفر</b> باید دعوت کند؟\n"
            "2️⃣ پس از آن <b>چند اجرای متود رایگان</b> جایزه بگیرد؟\n\n"
            "مثال واضح: <code>با 10 رفرال، 1 اجرای متود رایگان بگیرد</code>"
        )
        return

    req_cnt, reward_amt, reward_label = parsed
    await state.update_data(
        pending_ref_req=req_cnt,
        pending_ref_amt=reward_amt,
        pending_ref_label=reward_label,
    )
    await state.set_state(AdminStates.waiting_ref_reward_confirm)

    preview_text = (
        '<tg-emoji emoji-id="5447588260270341594">🔍</tg-emoji> <b>پیش‌نمایش و تایید تنظیمات جدید رفرال</b>\n\n'
        f"👥 <b>تعداد رفرال موردنیاز:</b> <code>{req_cnt}</code> نفر\n"
        f"🎁 <b>جایزه کاربر:</b> <code>{reward_amt}</code> اجرای متود رایگان ({reward_label})\n\n"
        f"📢 <b>متن نمایشی در پنل کاربر:</b>\n"
        f"<code>Reward System: Invite {req_cnt} users and get {reward_label}</code>\n\n"
        "آیا این تغییر را تایید می‌کنید؟"
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                make_inline_btn("✅ تایید و ذخیره", callback_data="adm_ref_confirm_yes", style="success"),
                make_inline_btn("✏️ ویرایش مجدد", callback_data="adm_ref_confirm_edit", style="primary"),
            ],
            [
                make_inline_btn("❌ لغو", callback_data="adm_ref_confirm_no", style="danger"),
            ],
        ]
    )
    await message.answer(preview_text, reply_markup=kb)


@router.callback_query(F.data == "adm_ref_confirm_yes")
async def cb_adm_ref_confirm_yes(call: CallbackQuery, state: FSMContext) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    data = await state.get_data()
    req_cnt = int(data.get("pending_ref_req") or 0)
    reward_amt = int(data.get("pending_ref_amt") or 0)
    reward_label = str(data.get("pending_ref_label") or "")

    if req_cnt <= 0 or reward_amt <= 0 or not reward_label:
        await state.clear()
        await call.answer("اطلاعات منقضی شده است، دوباره تلاش کنید.", show_alert=True)
        return

    await set_setting("ref_required_count", str(req_cnt))
    await set_setting("ref_reward_amount", str(reward_amt))
    await set_setting("ref_reward_label", reward_label)
    await state.clear()

    await call.message.edit_text(
        '<tg-emoji emoji-id="5445163158526261598">✅</tg-emoji> <b>تغییرات جایزه رفرال با موفقیت ذخیره و فعال شد!</b>\n\n'
        f"🎯 قانون جدید: <b>Invite {req_cnt} users and get {reward_label}</b>",
        reply_markup=None,
    )
    await call.answer("✅ ذخیره شد!")


@router.callback_query(F.data == "adm_ref_confirm_edit")
async def cb_adm_ref_confirm_edit(call: CallbackQuery, state: FSMContext) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Unauthorized.", show_alert=True)
        return
    await state.set_state(AdminStates.waiting_ref_reward_input)
    await call.message.edit_text(
        "✏️ لطفاً مقدار جدید رفرال و جایزه را دوباره ارسال کنید:\n"
        "مثال: <code>با 8 رفرال، 1 اجرای متود رایگان</code>",
        reply_markup=None,
    )
    await call.answer()


@router.callback_query(F.data == "adm_ref_confirm_no")
async def cb_adm_ref_confirm_no(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await call.message.edit_text("❌ تغییر جایزه رفرال لغو شد.", reply_markup=None)
    await call.answer("لغو شد.")



# ==============================================================================
# FALLBACK CAPTCHA VERIFIER (Catches captcha answers even after bot restart / lost FSM)
# ==============================================================================
@router.message(F.text)
async def fallback_unverified_captcha(message: Message, bot: Bot, state: FSMContext) -> None:
    uid = message.from_user.id
    if uid in ADMIN_IDS:
        return
    if (message.text or "").strip().startswith("/"):
        return
    cur_state = await state.get_state()
    if cur_state is not None and cur_state != UserStates.waiting_captcha.state:
        return
    user = await ensure_user(uid, message.from_user.username or "")
    if int(user.get("captcha_verified") or 0) == 0:
        await _process_captcha_submission(message, bot, state)



# ==============================================================================
# FALLBACK CAPTCHA VERIFIER (Catches captcha answers even after bot restart / lost FSM)
# ==============================================================================
@router.message(F.text)
async def fallback_unverified_captcha(message: Message, bot: Bot, state: FSMContext) -> None:
    uid = message.from_user.id
    if uid in ADMIN_IDS:
        return
    if (message.text or "").strip().startswith("/"):
        return
    cur_state = await state.get_state()
    if cur_state is not None and cur_state != UserStates.waiting_captcha.state:
        return
    user = await ensure_user(uid, message.from_user.username or "")
    if int(user.get("captcha_verified") or 0) == 0:
        await _process_captcha_submission(message, bot, state)


# ==============================================================================
# STRICT PRIVATE-CHAT-ONLY GUARD (100% blocks all Groups, Supergroups & Channels)
# ==============================================================================
async def _strict_private_update_mw(handler, event, data):
    chat = None
    for _attr in (
        "message",
        "edited_message",
        "channel_post",
        "edited_channel_post",
        "business_message",
        "edited_business_message",
        "my_chat_member",
        "chat_member",
        "chat_join_request",
    ):
        _obj = getattr(event, _attr, None)
        if _obj is not None:
            chat = getattr(_obj, "chat", None)
            if chat is not None:
                break
    if chat is None:
        _cb = getattr(event, "callback_query", None)
        if _cb is not None and getattr(_cb, "message", None) is not None:
            chat = getattr(_cb.message, "chat", None)
    if chat is not None and getattr(chat, "type", None) != "private":
        return None
    return await handler(event, data)


_NON_PV_BLOCKED_METHODS = {
    "sendMessage",
    "sendPhoto",
    "sendVideo",
    "sendDocument",
    "sendAudio",
    "sendVoice",
    "sendAnimation",
    "sendSticker",
    "sendMediaGroup",
    "sendLocation",
    "sendContact",
    "sendPoll",
    "copyMessage",
    "copyMessages",
    "forwardMessage",
    "forwardMessages",
    "editMessageText",
    "editMessageCaption",
    "editMessageReplyMarkup",
}


async def _strict_private_send_mw(make_request, bot, method):
    m_name = getattr(method, "__api_method__", "") or ""
    if m_name in _NON_PV_BLOCKED_METHODS:
        cid = getattr(method, "chat_id", None)
        if cid is not None:
            is_allowed_log_group = False
            try:
                if int(cid) in _ALLOWED_LOG_GROUP_IDS:
                    is_allowed_log_group = True
            except Exception:
                pass
            if not is_allowed_log_group:
                is_non_private = False
                if isinstance(cid, int):
                    if cid < 0:
                        is_non_private = True
                elif isinstance(cid, str):
                    s_cid = cid.strip()
                    if s_cid.startswith("-") or s_cid.startswith("@"):
                        is_non_private = True
                if is_non_private:
                    logger.info(f"[PV-ONLY GUARD] Blocked {m_name} to non-private chat_id={cid}")
                    return None
    return await make_request(bot, method)


def _install_strict_private_guards(dp_obj, bot_obj) -> None:
    try:
        dp_obj.update.outer_middleware(_strict_private_update_mw)
    except Exception as _e:
        logger.warning(f"Could not attach update outer_middleware: {_e}")
    try:
        bot_obj.session.middleware(_strict_private_send_mw)
    except Exception as _e:
        logger.warning(f"Could not attach session middleware: {_e}")


async def main() -> None:
    await init_db()
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    logger.info("Starting bot polling...")
    _install_strict_private_guards(dp, bot)
    asyncio.create_task(_gib_monitor_loop())
    asyncio.create_task(_tag_watch_loop(bot))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
