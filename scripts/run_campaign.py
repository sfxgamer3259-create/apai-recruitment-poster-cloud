#!/usr/bin/env python3
"""
APAI AI CREATIVE RECRUITMENT ENGINE — 24/7 ZERO-PC FREE CLOUD RUNNER

Stages:
  --stage render   : Generates 3 original Bahasa Melayu Gen Z Tawau recruitment concepts via
                     Gemini Free Tier API, scores & filters for strict Coway compliance,
                     picks the highest-scoring concept, and renders an agency-grade 1080x1350
                     JPEG poster via Playwright Headless Chromium over a rotated photorealistic
                     Apai studio photography base.
  --stage publish  : Verifies the committed HTTPS poster URL is reachable, triggers the live
                     Zapier Cloud Workflow (auto-publishes to both COWAY APAI & Coway Tawau
                     Facebook Pages and sends both live post links to Telegram), and sends
                     the poster preview photo to Telegram (@apairecruitbot).
  --render-samples : Local preview helper to render all 3 agency templates for visual QA.
"""

import argparse
import base64
import datetime
import html
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
STUDIO_DIR = ROOT / "studio_bases"
TEMPLATES_DIR = ROOT / "templates"
PUBLISHED_DIR = ROOT / "published"
DATA_DIR = ROOT / "data"
HISTORY_FILE = DATA_DIR / "published_history.json"
LATEST_JOB_FILE = DATA_DIR / "latest_job.json"

MYT = datetime.timezone(datetime.timedelta(hours=8))

FREE_GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-4-hydrogen",
]

# Strictly rotates through 6 photorealistic Apai studio bases x 3 distinct agency templates
ROTATION_POOL = [
    {"base": "office_01.jpg", "template": "office_hologram_ladder.html", "style": "OFFICE_HOLOGRAM_LADDER"},
    {"base": "sky_01.jpg", "template": "sky_hq_notification.html", "style": "SKY_HQ_NOTIFICATION"},
    {"base": "neon_01.jpg", "template": "neon_studio_levelup.html", "style": "NEON_STUDIO_LEVELUP"},
    {"base": "office_02.jpg", "template": "office_hologram_ladder.html", "style": "OFFICE_HOLOGRAM_LADDER"},
    {"base": "sky_02.jpg", "template": "sky_hq_notification.html", "style": "SKY_HQ_NOTIFICATION"},
    {"base": "neon_02.jpg", "template": "neon_studio_levelup.html", "style": "NEON_STUDIO_LEVELUP"},
]

PROHIBITED_PATTERNS = [
    re.compile(r"\b(gaji\s+tetap|pendapatan\s+dijamin|pendapatan\s+tanpa\s+had|unlimited\s+income|komisen\s+pasti|jaminan\s+pendapatan|guaranteed\s+income)\b", re.I),
    re.compile(r"\bRM\s?\d{3,6}\s*(sebulan|seminggu|sehari|pasti|dijamin|minimum)\b", re.I),
    re.compile(r"\b(bonus\s+pasti|elaun\s+tetap\s+RM|kereta\s+percuma|percutian\s+percuma\s+dijamin)\b", re.I),
]

WHATSAPP_NUMBER = os.environ.get("WHATSAPP_CONTACT", "019-344 1947").strip() or "019-344 1947"
AGE_BADGE = os.environ.get("TARGET_AUDIENCE_BADGE", "19–29 TAHUN").strip() or "19–29 TAHUN"

# Curated compliant backup concepts used ONLY if Gemini Free Tier is temporarily unavailable
FALLBACK_CONCEPTS = [
    {
        "headline_line1": "LEVEL UP",
        "headline_line2": "HIDUP KAU!",
        "subheadline": "Bina kerjaya & kemahiran sebenar bersama Team Apai di Tawau.",
        "notif_title": "Tahniah! 🎉",
        "notif_subtitle": "Laluan kerjaya anda bermula:",
        "hud_label": "SKILL & KERJAYA UNLOCKED",
        "benefits": [
            "Peluang Full Time & Part Time",
            "Komisen & Bonus Ikut Prestasi",
            "Latihan & Bimbingan Disediakan",
            "Support Team Solid Tawau",
            "Laluan Team Leader → Manager",
        ],
        "cta_top": "JOM SERTAI",
        "cta_bottom": "TEAM APAI!",
        "score": 92,
        "facebook_caption": (
            "Sampai bila nak tunggu peluang datang sendiri? 🚀\n\n"
            "Jom Level Up diri, kemahiran jualan & laluan kerjaya bersama TEAM APAI | COWAY TAWAU!\n\n"
            "✅ Peluang Full Time & Part Time\n"
            "✅ Komisen & bonus mengikut prestasi\n"
            "✅ Latihan & bimbingan penuh dari kosong\n"
            "✅ Support team anak muda yang solid di Tawau\n"
            "✅ Laluan kerjaya jelas: Agent → Team Leader → Manager\n\n"
            f"🎯 Sasaran Umur: {AGE_BADGE}\n"
            f"📲 WhatsApp Apai Coway sekarang: {WHATSAPP_NUMBER}\n"
            "📍 Coway Tawau, Sabah\n\n"
            "#TeamApai #CowayTawau #GenZPower #RoadToManager #ApaiCoway #TawauSabah"
        ),
    },
    {
        "headline_line1": "TIKET KAU",
        "headline_line2": "DAH SEDIA.",
        "subheadline": "Keluar dari zon selesa — mula langkah pertama kerjaya di Tawau hari ini!",
        "notif_title": "1 Peluang Baru!",
        "notif_subtitle": "Slot bimbingan Team Apai dibuka:",
        "hud_label": "MISI AGENT KE MANAGER",
        "benefits": [
            "Peluang Full Time & Part Time",
            "Latihan & Bimbingan 1-on-1",
            "Support Team Positif Tawau",
            "Komisen & Bonus Ikut Prestasi",
            "Laluan Naik Pangkat Jelas",
        ],
        "cta_top": "JOM SERTAI",
        "cta_bottom": "TEAM APAI!",
        "score": 91,
        "facebook_caption": (
            "Tiket untuk keluar dari zon selesa dah ada depan mata! ✈️🔥\n\n"
            "Kami cari anak muda Tawau (19–29 tahun) yang nak belajar skill bisnes, bina keyakinan diri & kembangkan kerjaya bersama TEAM APAI | COWAY TAWAU.\n\n"
            "✅ Full Time & Part Time tersedia\n"
            "✅ Tiada pengalaman? Latihan & bimbingan penuh disediakan\n"
            "✅ Komisen & bonus berdasarkan prestasi\n"
            "✅ Support team yang aktif & positif\n\n"
            f"📲 WhatsApp Apai Coway sekarang: {WHATSAPP_NUMBER}\n"
            "📍 Coway Tawau, Sabah\n\n"
            "#TeamApai #CowayTawau #GenZPower #RoadToManager #ApaiCoway #TawauSabah"
        ),
    },
    {
        "headline_line1": "UPDATE DIRI",
        "headline_line2": "VERSI 2026.",
        "subheadline": "Tambah skill jualan, networking & hala tuju kerjaya bersama Team Apai!",
        "notif_title": "Update Tersedia! ✨",
        "notif_subtitle": "Naik taraf kerjaya anda sekarang:",
        "hud_label": "UPGRADE SKILL & TEAM",
        "benefits": [
            "Belajar Skill Jualan & Bisnes",
            "Peluang Full Time & Part Time",
            "Bimbingan Mentor Berpengalaman",
            "Komisen & Bonus Ikut Prestasi",
            "Laluan Agent → Team Leader → Manager",
        ],
        "cta_top": "SERTAI",
        "cta_bottom": "TEAM APAI!",
        "score": 90,
        "facebook_caption": (
            "Telefon pun selalu update — bila lagi nak update versi diri sendiri? ⚡📱\n\n"
            "Jom sertai TEAM APAI | COWAY TAWAU dan mula bina pengalaman bisnes, komunikasi & kerjaya sebenar di Sabah.\n\n"
            "✅ Full Time & Part Time\n"
            "✅ Latihan & bimbingan disediakan\n"
            "✅ Support team solid anak muda Tawau\n"
            "✅ Laluan kerjaya Agent → Team Leader → Manager\n\n"
            f"🎯 Sasaran: {AGE_BADGE}\n"
            f"📲 WhatsApp Apai Coway: {WHATSAPP_NUMBER}\n"
            "📍 Coway Tawau, Sabah\n\n"
            "#TeamApai #CowayTawau #GenZPower #RoadToManager #ApaiCoway #TawauSabah"
        ),
    },
]


def load_history() -> List[Dict[str, Any]]:
    if not HISTORY_FILE.exists():
        return []
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_history(records: List[Dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def has_prohibited_claims(concept: Dict[str, Any]) -> bool:
    parts = [
        str(concept.get("headline_line1", "")),
        str(concept.get("headline_line2", "")),
        str(concept.get("subheadline", "")),
        str(concept.get("facebook_caption", "")),
        " ".join(concept.get("benefits", [])),
    ]
    blob = " ".join(parts)
    return any(p.search(blob) for p in PROHIBITED_PATTERNS)


def pick_next_rotation(history: List[Dict[str, Any]]) -> Dict[str, str]:
    used_bases = [h.get("studio_base") for h in history if h.get("studio_base")]
    if not used_bases:
        # Yesterday used office + sky, so start fresh on neon or cycle cleanly
        idx = len(history) % len(ROTATION_POOL)
        return ROTATION_POOL[idx]
    last_base = used_bases[-1]
    for i, item in enumerate(ROTATION_POOL):
        if item["base"] == last_base:
            return ROTATION_POOL[(i + 1) % len(ROTATION_POOL)]
    return ROTATION_POOL[len(history) % len(ROTATION_POOL)]


def extract_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    text = (raw_text or "").strip()
    if not text:
        return None
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if fence:
        text = fence.group(1)
    try:
        return json.loads(text)
    except Exception:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except Exception:
                return None
    return None


def generate_concept_with_gemini(
    api_key: str,
    style_name: str,
    history: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    recent_headlines = [h.get("headline", "") for h in history[-20:] if h.get("headline")]
    avoid_block = "\n".join(f"- {hl}" for hl in recent_headlines) or "- Tiada lagi"

    system_prompt = (
        "Anda ialah Pengarah Kreatif Komersial & Ketua Juri untuk APAI COWAY (TEAM APAI | COWAY TAWAU, Tawau, Sabah, Malaysia).\n"
        "Misi: Cipta 3 konsep poster rekrutmen Bahasa Melayu Malaysia yang BERBEZA, moden, segar dan berimpak tinggi untuk Gen Z Tawau (19–29 tahun), "
        "nilai setiap satu pada rubrik 100 markah (Hook 20, Relevan Gen Z 20, Keunikan 20, Emosi 15, Arah Visual 15, Potensi Penukaran 10), "
        "dan pilih 1 konsep pemenang dengan skor tertinggi.\n\n"
        "SYARAT PEMATUHAN KETAT (WAJIB):\n"
        "- JANGAN sesekali menyebut 'gaji tetap', 'pendapatan dijamin', 'pendapatan tanpa had', 'komisen pasti', atau sebarang angka RM.\n"
        "- Gunakan frasa selamat: Full Time & Part Time, Komisen & Bonus Ikut Prestasi, Latihan & Bimbingan Disediakan, Support Team Solid Tawau, Laluan Agent -> Team Leader -> Manager.\n\n"
        "FORMAT JSON SAHAJA (tiada teks luar JSON):\n"
        '{\n'
        '  "winner": {\n'
        '    "headline_line1": "2-3 perkataan pendek maks 16 aksara",\n'
        '    "headline_line2": "2-3 perkataan pendek maks 16 aksara",\n'
        '    "subheadline": "1 ayat tajam maks 78 aksara",\n'
        '    "notif_title": "maks 20 aksara (cth: Tahniah! 🎉 atau 1 Notifikasi Baru!)",\n'
        '    "notif_subtitle": "maks 38 aksara",\n'
        '    "hud_label": "maks 26 aksara huruf besar",\n'
        '    "benefits": [\n'
        '      "Poin 1 maks 30 aksara",\n'
        '      "Poin 2 maks 30 aksara",\n'
        '      "Poin 3 maks 30 aksara",\n'
        '      "Poin 4 maks 30 aksara",\n'
        '      "Poin 5 maks 30 aksara"\n'
        '    ],\n'
        '    "cta_top": "JOM SERTAI",\n'
        '    "cta_bottom": "TEAM APAI!",\n'
        '    "score": 95,\n'
        '    "facebook_caption": "Kapsyen Facebook BM Gen Z lengkap dengan 019-344 1947, 19-29 Tahun, Coway Tawau dan hashtag #TeamApai #CowayTawau #GenZPower #RoadToManager #ApaiCoway"\n'
        '  }\n'
        '}'
    )

    user_prompt = (
        f"Gaya poster hari ini: {style_name}\n"
        f"Nombor WhatsApp rasmi: {WHATSAPP_NUMBER}\n"
        f"Sasaran rasmi: {AGE_BADGE}\n\n"
        "ELAKKAN MENGULANG TAJUK TERDAHULU INI:\n"
        f"{avoid_block}\n\n"
        "Pulangkan JSON tepat mengikut format."
    )

    for model in FREE_GEMINI_MODELS:
        try:
            resp = requests.post(
                "https://generativelanguage.googleapis.com/v1/interactions",
                headers={
                    "x-goog-api-key": api_key,
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "system_instruction": system_prompt,
                    "input": user_prompt,
                    "generation_config": {
                        "temperature": 0.85,
                        "thinking_level": "minimal",
                    },
                    "response_format": {
                        "type": "text",
                        "mime_type": "application/json",
                    },
                },
                timeout=35,
            )
            if resp.status_code != 200:
                print(f"[WARN] Gemini {model} returned HTTP {resp.status_code}")
                continue
            body = resp.json()
            text_out = ""
            for step in body.get("steps", []):
                if step.get("type") == "model_output":
                    for block in step.get("content", []):
                        if block.get("type") == "text" and block.get("text"):
                            text_out += block["text"] + "\n"
            if not text_out:
                for item in body.get("outputs", []):
                    if item.get("type") == "text" and item.get("text"):
                        text_out += item["text"] + "\n"
            parsed = extract_json_object(text_out)
            if not parsed or not isinstance(parsed.get("winner"), dict):
                continue
            winner = parsed["winner"]
            if has_prohibited_claims(winner):
                print(f"[WARN] Model {model} produced prohibited claim; skipping.")
                continue
            benefits = winner.get("benefits") or []
            if not isinstance(benefits, list) or len(benefits) < 3:
                benefits = FALLBACK_CONCEPTS[0]["benefits"]
            while len(benefits) < 5:
                benefits.append(FALLBACK_CONCEPTS[0]["benefits"][len(benefits) % 5])
            winner["benefits"] = [str(b).strip()[:36] for b in benefits[:5]]
            winner["headline_line1"] = str(winner.get("headline_line1", "NAIK LEVEL")).strip()[:20]
            winner["headline_line2"] = str(winner.get("headline_line2", "HIDUP KAU!")).strip()[:20]
            winner["subheadline"] = str(winner.get("subheadline", "")).strip()[:88]
            winner["notif_title"] = str(winner.get("notif_title", "Tahniah! 🎉")).strip()[:24]
            winner["notif_subtitle"] = str(winner.get("notif_subtitle", "Peluang untuk masa depan anda ✨")).strip()[:44]
            winner["hud_label"] = str(winner.get("hud_label", "SKILL & KERJAYA UNLOCKED")).strip().upper()[:28]
            winner["cta_top"] = str(winner.get("cta_top", "JOM SERTAI")).strip().upper()[:14]
            winner["cta_bottom"] = str(winner.get("cta_bottom", "TEAM APAI!")).strip().upper()[:14]
            winner["score"] = min(100, max(70, int(winner.get("score", 92))))
            winner["model"] = model
            return winner
        except Exception as exc:
            print(f"[WARN] Gemini {model} exception: {exc}")
            continue

    return None


def pick_fallback_concept(history: List[Dict[str, Any]]) -> Dict[str, Any]:
    used = {str(h.get("headline", "")).upper() for h in history}
    for c in FALLBACK_CONCEPTS:
        full = f"{c['headline_line1']} {c['headline_line2']}".upper()
        if full not in used:
            copy = dict(c)
            copy["model"] = "fallback_curated"
            return copy
    copy = dict(FALLBACK_CONCEPTS[len(history) % len(FALLBACK_CONCEPTS)])
    copy["model"] = "fallback_curated"
    return copy


def encode_image_data_uri(img_path: Path) -> str:
    raw = img_path.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    mime = "image/png" if img_path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64}"


def render_poster_html(
    template_name: str,
    base_image_name: str,
    concept: Dict[str, Any],
    output_jpg: Path,
) -> Path:
    tpl_path = TEMPLATES_DIR / template_name
    base_path = STUDIO_DIR / base_image_name
    if not tpl_path.exists():
        raise FileNotFoundError(f"Template missing: {tpl_path}")
    if not base_path.exists():
        raise FileNotFoundError(f"Studio base missing: {base_path}")

    benefits = concept.get("benefits") or FALLBACK_CONCEPTS[0]["benefits"]
    short_b = [b[:40] for b in benefits]

    replacements = {
        "{{BASE_IMAGE_DATA_URI}}": encode_image_data_uri(base_path),
        "{{HEADLINE_LINE1}}": html.escape(concept.get("headline_line1", "NAIK LEVEL")),
        "{{HEADLINE_LINE2}}": html.escape(concept.get("headline_line2", "HIDUP KAU.")),
        "{{SUBHEADLINE}}": html.escape(concept.get("subheadline", "")),
        "{{NOTIF_TITLE}}": html.escape(concept.get("notif_title", "Tahniah! 🎉")),
        "{{NOTIF_SUBTITLE}}": html.escape(concept.get("notif_subtitle", "Laluan kerjaya anda bermula:")),
        "{{HUD_LABEL}}": html.escape(concept.get("hud_label", "SKILL & KERJAYA UNLOCKED")),
        "{{BENEFIT_1}}": html.escape(short_b[0] if len(short_b) > 0 else "Full Time & Part Time"),
        "{{BENEFIT_2}}": html.escape(short_b[1] if len(short_b) > 1 else "Latihan & Bimbingan"),
        "{{BENEFIT_3}}": html.escape(short_b[2] if len(short_b) > 2 else "Support Team Solid"),
        "{{PERK_1}}": html.escape(benefits[0] if len(benefits) > 0 else "Peluang Full Time & Part Time"),
        "{{PERK_2}}": html.escape(benefits[1] if len(benefits) > 1 else "Komisen & Bonus Ikut Prestasi"),
        "{{PERK_3}}": html.escape(benefits[2] if len(benefits) > 2 else "Latihan & Bimbingan Disediakan"),
        "{{PERK_4}}": html.escape(benefits[3] if len(benefits) > 3 else "Support Team Solid Tawau"),
        "{{PERK_5}}": html.escape(benefits[4] if len(benefits) > 4 else "Laluan Team Leader → Manager"),
        "{{CTA_TOP}}": html.escape(concept.get("cta_top", "JOM SERTAI")),
        "{{CTA_BOTTOM}}": html.escape(concept.get("cta_bottom", "TEAM APAI!")),
        "{{AGE_BADGE}}": html.escape(AGE_BADGE),
        "{{WHATSAPP}}": html.escape(WHATSAPP_NUMBER),
    }

    rendered_html = tpl_path.read_text(encoding="utf-8")
    for key, val in replacements.items():
        rendered_html = rendered_html.replace(key, val)

    output_jpg.parent.mkdir(parents=True, exist_ok=True)
    tmp_png = output_jpg.with_suffix(".tmp.png")
    tmp_html = output_jpg.with_suffix(".tmp.html")
    tmp_html.write_text(rendered_html, encoding="utf-8")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
            page.goto(tmp_html.as_uri(), wait_until="networkidle", timeout=30000)
            page.evaluate("() => document.fonts.ready")
            page.wait_for_timeout(450)
            page.screenshot(path=str(tmp_png), full_page=False, type="png")
            browser.close()

        img = Image.open(tmp_png).convert("RGB")
        if img.size != (1080, 1350):
            img = img.resize((1080, 1350), Image.Resampling.LANCZOS)
        # Keep under 850 KB so Facebook Page Photo never re-compresses/pixelates
        quality = 91
        img.save(output_jpg, "JPEG", quality=quality, optimize=True)
        while output_jpg.stat().st_size > 850_000 and quality > 74:
            quality -= 4
            img.save(output_jpg, "JPEG", quality=quality, optimize=True)
    finally:
        if tmp_png.exists():
            tmp_png.unlink()
        if tmp_html.exists():
            tmp_html.unlink()

    print(f"[OK] Rendered {output_jpg.name} ({img.size}, {output_jpg.stat().st_size // 1024} KB)")
    return output_jpg


def wait_for_public_image_url(url: str, attempts: int = 8, delay_sec: int = 4) -> bool:
    for i in range(1, attempts + 1):
        try:
            resp = requests.head(url, timeout=15, allow_redirects=True)
            if resp.status_code == 200:
                print(f"[OK] Public image URL live (HTTP 200 on check {i}): {url}")
                return True
            print(f"[WAIT] URL returned HTTP {resp.status_code} (attempt {i}/{attempts})")
        except Exception as exc:
            print(f"[WAIT] URL check error ({i}/{attempts}): {exc}")
        time.sleep(delay_sec)
    return False


def send_telegram_photo_preview(bot_token: str, chat_id: str, poster_path: Path, headline: str, slot_myt: str) -> None:
    if not bot_token or not chat_id or not poster_path.exists():
        return
    try:
        caption = (
            f"🎨 <b>POSTER HARIAN 24/7 SIAP DIJANA</b>\n"
            f"<b>Tajuk:</b> {html.escape(headline)}\n"
            f"<b>Slot:</b> {html.escape(slot_myt)}\n"
            f"<i>Sedang diterbitkan secara automatik ke COWAY APAI &amp; Coway Tawau... pautan hantaran Facebook akan menyusul sebentar lagi!</i>"
        )
        with poster_path.open("rb") as fh:
            resp = requests.post(
                f"https://api.telegram.org/bot{bot_token}/sendPhoto",
                data={"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"},
                files={"photo": (poster_path.name, fh, "image/jpeg")},
                timeout=30,
            )
        print(f"[INFO] Telegram photo preview HTTP {resp.status_code}")
    except Exception as exc:
        print(f"[WARN] Telegram photo preview skipped: {exc}")


def stage_render(dry_run: bool = False) -> None:
    now_myt = datetime.datetime.now(MYT)
    date_str = now_myt.strftime("%Y-%m-%d")
    time_code = now_myt.strftime("%H%M")
    slot_myt = now_myt.strftime("%d/%m/%Y %H:%M MYT")
    job_id = f"CLOUD_{now_myt.strftime('%Y%m%d_%H%M%S')}"

    history = load_history()
    slot_cfg = pick_next_rotation(history)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

    concept = generate_concept_with_gemini(api_key, slot_cfg["style"], history) if api_key else None
    if not concept:
        concept = pick_fallback_concept(history)

    headline = f"{concept['headline_line1']} {concept['headline_line2']}".strip()
    out_name = f"APAI_{now_myt.strftime('%Y%m%d')}_{time_code}.jpg"
    out_path = PUBLISHED_DIR / out_name
    render_poster_html(slot_cfg["template"], slot_cfg["base"], concept, out_path)

    repo_slug = os.environ.get("GITHUB_REPOSITORY", "sfxgamer3259-create/apai-recruitment-poster-cloud").strip()
    branch = os.environ.get("GITHUB_REF_NAME", "main").strip() or "main"
    public_url = f"https://raw.githubusercontent.com/{repo_slug}/{branch}/published/{out_name}"

    record = {
        "job_id": job_id,
        "date_myt": date_str,
        "slot_myt": slot_myt,
        "style_variant": slot_cfg["style"],
        "studio_base": slot_cfg["base"],
        "template": slot_cfg["template"],
        "headline": headline,
        "subheadline": concept.get("subheadline", ""),
        "score": concept.get("score", 92),
        "model": concept.get("model", "gemini-3.5-flash-lite"),
        "poster_file": f"published/{out_name}",
        "image_url": public_url,
        "caption": concept.get("facebook_caption", ""),
        "dry_run": dry_run,
    }

    if not dry_run:
        history.append(record)
        save_history(history)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LATEST_JOB_FILE.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[OK] Stage render complete: {job_id} | {headline} | {slot_cfg['style']} ({slot_cfg['base']})")


def stage_publish(dry_run_override: bool = False) -> None:
    if not LATEST_JOB_FILE.exists():
        raise FileNotFoundError("data/latest_job.json missing; run --stage render first.")
    job = json.loads(LATEST_JOB_FILE.read_text(encoding="utf-8"))
    dry_run = dry_run_override or bool(job.get("dry_run"))

    webhook_url = os.environ.get("ZAPIER_WEBHOOK_URL", "").strip()
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    poster_path = ROOT / job["poster_file"]

    if not dry_run:
        send_telegram_photo_preview(bot_token, chat_id, poster_path, job["headline"], job["slot_myt"])
        if not wait_for_public_image_url(job["image_url"]):
            raise RuntimeError(f"Public poster URL did not become reachable: {job['image_url']}")

    if not webhook_url:
        raise RuntimeError("ZAPIER_WEBHOOK_URL secret is not configured.")

    payload = {
        "job_id": job["job_id"],
        "image_url": job["image_url"],
        "headline": job["headline"],
        "caption": job["caption"],
        "slot_myt": job["slot_myt"],
        "telegram_bot_token": bot_token,
        "telegram_chat_id": chat_id,
        "dry_run": dry_run,
    }
    resp = requests.post(webhook_url, json=payload, timeout=30)
    print(f"[OK] Zapier Webhook HTTP {resp.status_code}: {resp.text[:300]}")
    if resp.status_code < 200 or resp.status_code >= 300:
        raise RuntimeError(f"Zapier webhook failed with HTTP {resp.status_code}")


def render_samples() -> None:
    samples_dir = ROOT / "samples"
    samples_dir.mkdir(parents=True, exist_ok=True)
    for idx in range(3):
        slot = ROTATION_POOL[idx]
        concept = FALLBACK_CONCEPTS[idx]
        out = samples_dir / f"sample_{idx + 1}_{slot['style'].lower()}.jpg"
        render_poster_html(slot["template"], slot["base"], concept, out)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["render", "publish"], default="render")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--render-samples", action="store_true")
    args = parser.parse_args()

    if args.render_samples:
        render_samples()
        return
    if args.stage == "render":
        stage_render(dry_run=args.dry_run)
    elif args.stage == "publish":
        stage_publish(dry_run_override=args.dry_run)


if __name__ == "__main__":
    main()
