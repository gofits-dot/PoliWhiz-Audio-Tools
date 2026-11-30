
import os
import hmac
import hashlib
import subprocess
import uuid
import json
import time
import urllib.request
from urllib.parse import urlencode
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

app = Flask(__name__)
CORS(app, resources={
    r"/api/*": {
        "origins": [
            "http://127.0.0.1:8080",
            "https://poliwhiz.com",
            "https://www.poliwhiz.com"
        ]
    }
})

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"

ALLOWED_EXTENSIONS = {".mp3", ".wav", ".m4a"}
CONVERTER_EXTENSIONS = {".mp3", ".wav", ".m4a", ".flac", ".ogg"}
MAX_CONTENT_LENGTH = 200 * 1024 * 1024  # 200 MB

app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

ADMIN_CHAT_ID = 1710023187

APK_DIR = Path("/data/downloads")
APK_FILENAME = "app-trial-release.apk"


def send_telegram_notification():
    token = os.environ.get("TELEGRAM_BOT_TOKEN")

    if not token:
        app.logger.error("TELEGRAM_BOT_TOKEN is not configured")
        return

    payload = {
        "chat_id": ADMIN_CHAT_ID,
        "text": (
            "📥 Нажатие ссылки PoliWhiz Trial!\n\n"
            "Пользователь перешёл к скачиванию APK.\n"
            "Время события: "
            + datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        ),
    }

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))

        if not result.get("ok"):
            raise RuntimeError("Telegram API rejected the notification")

        app.logger.info("Download click notification sent to administrator")

    except Exception:
        app.logger.exception("Failed to send Telegram notification")


def send_email_notification():
    api_key = os.environ.get("RESEND_API_KEY")

    if not api_key:
        app.logger.warning("RESEND_API_KEY is not configured")
        return

    payload = {
        "from": "PoliWhiz <onboarding@resend.dev>",
        "to": ["gofits@gmail.com"],
        "subject": "PoliWhiz Trial — переход к скачиванию",
        "text": (
            "Кто-то перешёл по ссылке для скачивания PoliWhiz Trial.\n"
            "Время события: "
            + datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        ),
    }

    data = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            response.read()

        app.logger.info("Download email notification sent successfully")

    except Exception:
        app.logger.exception("Failed to send download email notification")


def get_duration(file_path):
    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(file_path),
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )

    duration = float(result.stdout.strip())

    if duration <= 0:
        raise ValueError("Audio duration is invalid")

    return duration


@app.route("/")
def home():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "home.html")


@app.route("/ru")
def home_ru():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "home_ru.html")

@app.route("/download")
def download_page():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "download.html")


@app.route("/download/ru")
def download_page_ru():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "download_ru.html")


@app.route("/full")
def full_version_page():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "full_version.html")


@app.route("/full/ru")
def full_version_page_ru():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "full_version_ru.html")


@app.route("/how_it_works_en.html")
def guide_en():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "how_it_works_en.html")


@app.route("/how_it_works_ru.html")
def guide_ru():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "how_it_works_ru.html")


@app.route("/images/<path:filename>")
def guide_images(filename):
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir / "images", filename)


@app.route("/favicon.ico")
def favicon():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(
        web_dir,
        "favicon.ico",
        mimetype="image/vnd.microsoft.icon"
    )


@app.route("/favicon/<filename>")
def favicon_assets(filename):
    allowed_files = {
        "favicon-16.png",
        "favicon-32.png",
        "favicon-48.png",
        "favicon-96.png",
        "favicon-180.png",
        "favicon-192.png",
        "favicon-512.png",
        "apple-touch-icon.png",
        "android-chrome-192x192.png",
        "android-chrome-512x512.png",
    }

    if filename not in allowed_files:
        return ("Not Found", 404)

    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, filename)


@app.route("/splitter")
def splitter():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "index.html")



@app.route("/studio")
def studio():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "studio.html")


@app.route("/studio/ru")
def studio_ru():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "studio_ru.html")


@app.route("/studio/splitter")
def studio_splitter():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "studio_splitter.html")


@app.route("/studio/ru/splitter")
def studio_splitter_ru():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "studio_splitter_ru.html")


@app.route("/studio/converter")
def studio_converter():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "studio_converter.html")


@app.route("/studio/ru/converter")
def studio_converter_ru():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "studio_converter_ru.html")


@app.route("/studio/noise-reduction")
def studio_noise_reduction():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "studio_noise_reduction.html")


@app.route("/studio/ru/noise-reduction")
def studio_noise_reduction_ru():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "studio_noise_reduction_ru.html")

@app.route("/studio/audio-normalizer")
def studio_audio_normalizer():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "studio_audio_normalizer.html")


@app.route("/studio/ru/audio-normalizer")
def studio_audio_normalizer_ru():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "studio_audio_normalizer_ru.html")


@app.route("/sitemap.xml")
def sitemap():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "sitemap.xml", mimetype="application/xml")


@app.route("/robots.txt")
def robots():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(web_dir, "robots.txt", mimetype="text/plain")


@app.route("/yandex_0210c72dfc5030ec.html")
def yandex_verification():
    web_dir = Path(__file__).resolve().parent.parent / "web"
    return send_from_directory(
        web_dir,
        "yandex_0210c72dfc5030ec.html",
        mimetype="text/html"
    )


@app.route("/get-apk")
def get_apk():
    """Public Trial download. No Telegram account or channel membership required."""
    app.logger.info("Public PoliWhiz Trial APK download requested")
    send_telegram_notification()
    send_email_notification()

    return send_from_directory(
        APK_DIR,
        APK_FILENAME,
        as_attachment=True,
        download_name="PoliWhiz-Trial.apk",
        mimetype="application/vnd.android.package-archive",
    )


@app.route("/get-apk-telegram")
def get_apk_telegram():
    """Optional legacy download flow: signed link plus Telegram channel check."""
    user_id = request.args.get("user_id", "")
    expires_raw = request.args.get("expires", "")
    signature = request.args.get("signature", "")
    secret = os.environ.get("DOWNLOAD_SECRET")

    if not secret or not user_id.isdigit() or not expires_raw.isdigit() or not signature:
        return ("Ссылка недействительна или устарела. Получи новую ссылку через Telegram-бота.", 403)

    expires = int(expires_raw)
    now = int(time.time())
    if expires < now or expires > now + 600:
        return ("Ссылка недействительна или устарела. Получи новую ссылку через Telegram-бота.", 403)

    payload = f"{user_id}:{expires}"
    expected_signature = hmac.new(
        secret.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(signature, expected_signature):
        return ("Ссылка недействительна или устарела. Получи новую ссылку через Telegram-бота.", 403)

    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        app.logger.error("TELEGRAM_BOT_TOKEN is not configured")
        return ("Сервис проверки подписки временно недоступен.", 503)

    membership_url = (
        f"https://api.telegram.org/bot{token}/getChatMember?"
        + urlencode({"chat_id": "@poliwhis", "user_id": user_id})
    )

    try:
        with urllib.request.urlopen(membership_url, timeout=10) as response:
            membership = json.loads(response.read().decode("utf-8"))

        if not membership.get("ok"):
            raise RuntimeError("Telegram membership check failed")

        member = membership.get("result", {})
        status = member.get("status")
        subscribed = status in {"creator", "administrator", "member"}
        if status == "restricted":
            subscribed = bool(member.get("is_member", False))

        if not subscribed:
            return ("Для скачивания необходимо подписаться на канал @poliwhis и запросить новую ссылку в боте.", 403)

    except Exception:
        app.logger.exception("Could not verify Telegram channel membership")
        return ("Не удалось проверить подписку. Попробуй получить новую ссылку позже.", 503)

    app.logger.info("Telegram-authorized APK download for user_id=%s", user_id)
    send_telegram_notification()
    send_email_notification()

    return send_from_directory(
        APK_DIR,
        APK_FILENAME,
        as_attachment=True,
        download_name="PoliWhiz-Trial.apk",
        mimetype="application/vnd.android.package-archive",
    )


@app.route("/api/split", methods=["POST"])
def split_audio():
    if "audio" not in request.files:
        return jsonify({"error": "No audio file provided"}), 400

    audio = request.files["audio"]

    if not audio.filename:
        return jsonify({"error": "No file selected"}), 400

    original_name = secure_filename(audio.filename)
    extension = Path(original_name).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({"error": "Supported formats: MP3, WAV, M4A"}), 400

    try:
        parts_count = int(request.form.get("parts", "2"))
    except ValueError:
        return jsonify({"error": "Parts must be a number"}), 400

    if not 2 <= parts_count <= 10:
        return jsonify({"error": "Choose between 2 and 10 parts"}), 400

    operation_id = uuid.uuid4().hex
    operation_upload_dir = UPLOAD_DIR / operation_id
    operation_output_dir = OUTPUT_DIR / operation_id

    operation_upload_dir.mkdir(parents=True, exist_ok=True)
    operation_output_dir.mkdir(parents=True, exist_ok=True)

    input_path = operation_upload_dir / f"source{extension}"

    try:
        request_start = time.perf_counter()

        save_start = time.perf_counter()
        audio.save(input_path)
        save_time = time.perf_counter() - save_start

        duration_start = time.perf_counter()
        duration = get_duration(input_path)
        duration_time = time.perf_counter() - duration_start
        segment_duration = duration / parts_count

        output_extension = extension
        ffmpeg_start = time.perf_counter()

        for index in range(parts_count):
            start_time = index * segment_duration
            output_path = operation_output_dir / (
                f"part_{index + 1}{output_extension}"
            )

            command = [
                "ffmpeg",
                "-hide_banner",
                "-loglevel", "error",
                "-y",
                "-i", str(input_path),
                "-ss", str(start_time),
                "-t", str(segment_duration),
                "-vn",
            ]

            if extension == ".mp3":
                command += ["-c:a", "copy"]
            elif extension == ".wav":
                command += ["-c:a", "pcm_s16le"]
            else:
                command += ["-c:a", "aac", "-b:a", "192k"]

            command.append(str(output_path))

            subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=True,
                timeout=600,
            )

        ffmpeg_time = time.perf_counter() - ffmpeg_start
        total_time = time.perf_counter() - request_start

        app.logger.warning(
            "SPLITTER TIMING | save: %.3fs | ffprobe: %.3fs | "
            "ffmpeg: %.3fs | total: %.3fs | parts: %d",
            save_time, duration_time, ffmpeg_time, total_time, parts_count,
        )

        parts = [
            {
                "name": f"part_{index + 1}{output_extension}",
                "download_url": f"/api/download/{operation_id}/part_{index + 1}{output_extension}",
            }
            for index in range(parts_count)
        ]

        return jsonify({
            "operation_id": operation_id,
            "original_duration": duration,
            "parts_count": parts_count,
            "parts": parts,
        })

    except subprocess.TimeoutExpired:
        return jsonify({"error": "Audio processing timed out"}), 504

    except (subprocess.CalledProcessError, ValueError) as error:
        app.logger.warning("Audio processing failed: %s", error)
        return jsonify({"error": "Could not process this audio file"}), 400

    finally:
        if input_path.exists():
            input_path.unlink()

        try:
            operation_upload_dir.rmdir()
        except OSError:
            pass


@app.route("/api/download/<operation_id>/<filename>")
def download_part(operation_id, filename):
    if not operation_id.isalnum():
        return jsonify({"error": "Invalid operation ID"}), 400

    if filename not in {
        f"part_{index}{extension}"
        for index in range(1, 11)
        for extension in ALLOWED_EXTENSIONS
    }:
        return jsonify({"error": "Invalid filename"}), 400

    directory = OUTPUT_DIR / operation_id

    if not (directory / filename).is_file():
        return jsonify({"error": "File not found"}), 404

    return send_from_directory(directory, filename, as_attachment=True)



CONVERTER_CODECS = {
    ".mp3": ["-c:a", "libmp3lame", "-q:a", "2"],
    ".wav": ["-c:a", "pcm_s16le"],
    ".m4a": ["-c:a", "aac", "-b:a", "192k"],
    ".flac": ["-c:a", "flac"],
    ".ogg": ["-c:a", "libvorbis", "-q:a", "5"],
}


@app.route("/api/convert", methods=["POST"])
def convert_audio():
    if "audio" not in request.files:
        return jsonify({"error": "No audio file provided"}), 400

    audio = request.files["audio"]
    if not audio.filename:
        return jsonify({"error": "No file selected"}), 400

    original_name = secure_filename(audio.filename)
    input_extension = Path(original_name).suffix.lower()

    if input_extension not in CONVERTER_EXTENSIONS:
        return jsonify({
            "error": "Supported input formats: MP3, WAV, M4A, FLAC, OGG"
        }), 400

    target_extension = request.form.get("target_format", "").lower().strip()
    if not target_extension.startswith("."):
        target_extension = "." + target_extension

    if target_extension not in CONVERTER_EXTENSIONS:
        return jsonify({
            "error": "Choose MP3, WAV, M4A, FLAC or OGG as the output format"
        }), 400

    if input_extension == target_extension:
        return jsonify({
            "error": "The source and target formats are identical"
        }), 400

    operation_id = uuid.uuid4().hex
    operation_upload_dir = UPLOAD_DIR / operation_id
    operation_output_dir = OUTPUT_DIR / operation_id
    operation_upload_dir.mkdir(parents=True, exist_ok=True)
    operation_output_dir.mkdir(parents=True, exist_ok=True)

    input_path = operation_upload_dir / f"source{input_extension}"
    output_filename = f"converted{target_extension}"
    output_path = operation_output_dir / output_filename
    conversion_succeeded = False

    try:
        request_start = time.perf_counter()
        audio.save(input_path)

        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(input_path),
            "-vn",
        ]
        command += CONVERTER_CODECS[target_extension]
        command.append(str(output_path))

        subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
            timeout=600,
        )

        conversion_succeeded = True

        total_time = time.perf_counter() - request_start
        app.logger.warning(
            "CONVERTER TIMING | input: %s | output: %s | total: %.3fs",
            input_extension, target_extension, total_time,
        )

        return jsonify({
            "operation_id": operation_id,
            "output_format": target_extension.lstrip("."),
            "filename": output_filename,
            "download_url": (
                f"/api/convert-download/{operation_id}/{output_filename}"
            ),
        })

    except subprocess.TimeoutExpired:
        return jsonify({"error": "Audio conversion timed out"}), 504

    except subprocess.CalledProcessError as error:
        app.logger.warning(
            "Audio conversion failed: %s",
            error.stderr[-2000:] if error.stderr else "Unknown FFmpeg error",
        )
        return jsonify({"error": "Could not convert this audio file"}), 400

    finally:
        if input_path.exists():
            input_path.unlink()

        try:
            operation_upload_dir.rmdir()
        except OSError:
            pass

        if not conversion_succeeded:
            try:
                shutil.rmtree(operation_output_dir)
            except OSError:
                pass


@app.route("/api/convert-download/<operation_id>/<filename>")
def download_converted_audio(operation_id, filename):
    if not operation_id.isalnum():
        return jsonify({"error": "Invalid operation ID"}), 400

    if filename not in {
        f"converted{extension}" for extension in CONVERTER_EXTENSIONS
    }:
        return jsonify({"error": "Invalid filename"}), 400

    directory = OUTPUT_DIR / operation_id

    if not (directory / filename).is_file():
        return jsonify({"error": "File not found"}), 404

    return send_from_directory(directory, filename, as_attachment=True)


@app.route("/api/noise-reduction", methods=["POST"])
def reduce_audio_noise():
    if "audio" not in request.files:
        return jsonify({"error": "No audio file provided"}), 400

    audio = request.files["audio"]
    if not audio.filename:
        return jsonify({"error": "No file selected"}), 400

    original_name = secure_filename(audio.filename)
    input_extension = Path(original_name).suffix.lower()

    if input_extension not in CONVERTER_EXTENSIONS:
        return jsonify({
            "error": "Supported input formats: MP3, WAV, M4A, FLAC, OGG"
        }), 400

    levels = {
        "light": 6,
        "soft": 9,
        "medium": 12,
        "strong": 18,
        "maximum": 24,
    }

    level = request.form.get("level", "medium").lower().strip()
    if level not in levels:
        return jsonify({"error": "Choose a valid noise reduction level"}), 400

    operation_id = uuid.uuid4().hex
    operation_upload_dir = UPLOAD_DIR / operation_id
    operation_output_dir = OUTPUT_DIR / operation_id
    operation_upload_dir.mkdir(parents=True, exist_ok=True)
    operation_output_dir.mkdir(parents=True, exist_ok=True)

    input_path = operation_upload_dir / f"source{input_extension}"
    output_filename = f"denoised{input_extension}"
    output_path = operation_output_dir / output_filename
    processing_succeeded = False

    try:
        request_start = time.perf_counter()
        audio.save(input_path)

        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(input_path),
            "-map", "0:a:0",
            "-vn",
            "-af",
            (
                f"afftdn=nr={levels[level]}:"
                "nf=-50:tn=0:ad=0.5:gs=0:rf=-38"
            ),
        ]
        command += CONVERTER_CODECS[input_extension]
        command.append(str(output_path))

        subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
            timeout=600,
        )

        processing_succeeded = True

        total_time = time.perf_counter() - request_start
        app.logger.warning(
            "NOISE REDUCTION TIMING | input: %s | level: %s | total: %.3fs",
            input_extension, level, total_time,
        )

        return jsonify({
            "operation_id": operation_id,
            "level": level,
            "filename": output_filename,
            "download_url": (
                f"/api/noise-reduction-download/{operation_id}/{output_filename}"
            ),
        })

    except subprocess.TimeoutExpired:
        return jsonify({"error": "Noise reduction timed out"}), 504

    except subprocess.CalledProcessError as error:
        stderr = error.stderr or "Unknown FFmpeg error"
        app.logger.warning("Noise reduction failed: %s", stderr[-2000:])

        if "No such filter" in stderr and "afftdn" in stderr:
            return jsonify({
                "error": "Noise reduction is not available on this server"
            }), 503

        return jsonify({"error": "Could not process this audio file"}), 400

    finally:
        if input_path.exists():
            input_path.unlink()

        try:
            operation_upload_dir.rmdir()
        except OSError:
            pass

        if not processing_succeeded:
            if output_path.exists():
                output_path.unlink()

            try:
                operation_output_dir.rmdir()
            except OSError:
                pass


@app.route("/api/noise-reduction-download/<operation_id>/<filename>")
def download_noise_reduced_audio(operation_id, filename):
    if not operation_id.isalnum():
        return jsonify({"error": "Invalid operation ID"}), 400

    if filename not in {
        f"denoised{extension}" for extension in CONVERTER_EXTENSIONS
    }:
        return jsonify({"error": "Invalid filename"}), 400

    directory = OUTPUT_DIR / operation_id

    if not (directory / filename).is_file():
        return jsonify({"error": "File not found"}), 404

    return send_from_directory(directory, filename, as_attachment=True)


def parse_loudnorm_measurements(stderr):
    decoder = json.JSONDecoder()

    for position, character in enumerate(stderr):
        if character != "{":
            continue

        try:
            data, _ = decoder.raw_decode(stderr, position)
        except json.JSONDecodeError:
            continue

        required = (
            "input_i",
            "input_lra",
            "input_tp",
            "input_thresh",
            "target_offset",
        )

        if not all(key in data for key in required):
            continue

        try:
            values = {
                "measured_I": float(data["input_i"]),
                "measured_LRA": float(data["input_lra"]),
                "measured_TP": float(data["input_tp"]),
                "measured_thresh": float(data["input_thresh"]),
                "offset": float(data["target_offset"]),
            }
        except (TypeError, ValueError):
            continue

        import math
        if all(math.isfinite(value) for value in values.values()):
            return values

    raise ValueError("Could not measure loudness. The audio may be silent or invalid.")


@app.route("/api/audio-normalizer", methods=["POST"])
def normalize_audio():
    if "audio" not in request.files:
        return jsonify({"error": "No audio file provided"}), 400

    audio = request.files["audio"]
    if not audio.filename:
        return jsonify({"error": "No file selected"}), 400

    original_name = secure_filename(audio.filename)
    input_extension = Path(original_name).suffix.lower()

    if input_extension not in CONVERTER_EXTENSIONS:
        return jsonify({
            "error": "Supported input formats: MP3, WAV, M4A, FLAC, OGG"
        }), 400

    mode = request.form.get("mode", "standard").lower().strip()
    if mode not in {"standard", "dynamic"}:
        return jsonify({"error": "Choose a valid normalization mode"}), 400

    operation_id = uuid.uuid4().hex
    operation_upload_dir = UPLOAD_DIR / operation_id
    operation_output_dir = OUTPUT_DIR / operation_id
    operation_upload_dir.mkdir(parents=True, exist_ok=True)
    operation_output_dir.mkdir(parents=True, exist_ok=True)

    input_path = operation_upload_dir / f"source{input_extension}"
    output_filename = f"normalized{input_extension}"
    output_path = operation_output_dir / output_filename
    processing_succeeded = False

    try:
        request_start = time.perf_counter()
        audio.save(input_path)

        if mode == "standard":
            measurement_command = [
                "ffmpeg", "-hide_banner", "-y",
                "-i", str(input_path),
                "-map", "0:a:0",
                "-vn", "-sn", "-dn",
                "-af",
                "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
                "-f", "null", "-",
            ]

            measurement = subprocess.run(
                measurement_command,
                capture_output=True,
                text=True,
                check=True,
                timeout=600,
            )

            values = parse_loudnorm_measurements(measurement.stderr)

            measured_filter = (
                "loudnorm=I=-16:TP=-1.5:LRA=11:"
                f"measured_I={values['measured_I']:.6f}:"
                f"measured_LRA={values['measured_LRA']:.6f}:"
                f"measured_TP={values['measured_TP']:.6f}:"
                f"measured_thresh={values['measured_thresh']:.6f}:"
                f"offset={values['offset']:.6f}:"
                "linear=true:print_format=summary"
            )

        else:
            measured_filter = (
                "dynaudnorm=framelen=500:"
                "gausssize=31:"
                "peak=0.95:"
                "maxgain=5:"
                "targetrms=0:"
                "coupling=true:"
                "correctdc=true"
            )

        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(input_path),
            "-map", "0:a:0",
            "-vn", "-sn", "-dn",
            "-af", measured_filter,
        ]
        command += CONVERTER_CODECS[input_extension]
        command.append(str(output_path))

        subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
            timeout=600,
        )

        processing_succeeded = True

        total_time = time.perf_counter() - request_start
        app.logger.warning(
            "AUDIO NORMALIZER TIMING | input: %s | mode: %s | total: %.3fs",
            input_extension, mode, total_time,
        )

        return jsonify({
            "operation_id": operation_id,
            "mode": mode,
            "filename": output_filename,
            "download_url": (
                f"/api/audio-normalizer-download/{operation_id}/{output_filename}"
            ),
        })

    except subprocess.TimeoutExpired:
        return jsonify({"error": "Audio normalization timed out"}), 504

    except subprocess.CalledProcessError as error:
        stderr = error.stderr or "Unknown FFmpeg error"
        app.logger.warning("Audio normalization failed: %s", stderr[-2000:])
        return jsonify({"error": "Could not normalize this audio file"}), 400

    except ValueError as error:
        app.logger.warning("Audio normalization measurement failed: %s", error)
        return jsonify({"error": str(error)}), 400

    finally:
        if input_path.exists():
            input_path.unlink()

        try:
            operation_upload_dir.rmdir()
        except OSError:
            pass

        if not processing_succeeded:
            if output_path.exists():
                output_path.unlink()

            try:
                operation_output_dir.rmdir()
            except OSError:
                pass


@app.route("/api/audio-normalizer-download/<operation_id>/<filename>")
def download_normalized_audio(operation_id, filename):
    if not operation_id.isalnum():
        return jsonify({"error": "Invalid operation ID"}), 400

    if filename not in {
        f"normalized{extension}" for extension in CONVERTER_EXTENSIONS
    }:
        return jsonify({"error": "Invalid filename"}), 400

    directory = OUTPUT_DIR / operation_id

    if not (directory / filename).is_file():
        return jsonify({"error": "File not found"}), 404

    return send_from_directory(directory, filename, as_attachment=True)


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify({"error": "File is too large. Maximum size is 200 MB."}), 413


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8080)),
        debug=False
    )
