"""Pengaturan toko & sistem. Ubah di sini kalau ada yang berganti."""
import os, pathlib
from zoneinfo import ZoneInfo

# Mode laptop: rahasia disimpan di file .env (di GitHub Actions pakai Secrets)
_env = pathlib.Path(__file__).resolve().parent.parent / ".env"
if _env.exists():
    for _l in _env.read_text(encoding="utf-8").splitlines():
        if "=" in _l and not _l.strip().startswith("#"):
            _k, _v = _l.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip().strip('"'))

TZ = ZoneInfo("Asia/Jakarta")


def _env(nama: str, default: str = "") -> str:
    """Ambil pengaturan; spasi/Enter yang ikut tertempel di secret dibuang."""
    return (os.getenv(nama) or default).strip()

TOKO = {
    "wa": "0895-1208-5529",
    "ig": "@annafi_atk_menganti",
    "tiktok": "@annafiatkmenganti",
    "fb": "Annafi Atk Menganti",
}

# Pratinjau dikirim ke Telegram sekian jam sebelum jadwal posting
PREVIEW_JAM = float(_env("PREVIEW_JAM", "2"))
# Jam ramai (WIB) dipakai kalau kolom jam di sheet dikosongkan
JAM_STORY = ["07:00", "12:00", "16:00", "19:00"]  # story katalog disebar sepanjang hari
JAM_FEED = ["19:00"]                               # postingan feed: malam hari
REEL_INGAT_HARI = 2                                # pengingat render reel cerita: H-2
REEL_INGAT_UPLOAD_JAM = 2                          # pengingat upload manual (+caption & sampul): 2 jam sebelum jadwal
JAM_CERITA = ["17:00"]                             # reel cerita bersambung (tiap hari 1 part)
# Pratinjau konten feed (edukasi/promo/...) dikirim malam sebelumnya jam segini, dengan tombol setuju
JAM_PRATINJAU_FEED = _env("JAM_PRATINJAU_FEED", "20:00")
# jam pengingat foto story katalog untuk besok (produk yang belum punya foto)
JAM_CEK_FOTO = _env("JAM_CEK_FOTO", "19:00")
# Kalau jadwal sudah lewat lebih dari ini (misal GitHub sempat mati), jangan diposting, cukup diberi tahu
BATAS_TELAT_JAM = float(_env("BATAS_TELAT_JAM", "3"))

# Caption otomatis kalau kolom caption di sheet kosong
HASHTAG = "#annafiatk #atkmenganti #alattulis #atkmurah #perlengkapansekolah"


def caption_cerita(p) -> str:
    """Caption reel cerita: ajak follow & tunggu part berikutnya (bukan promosi, TANPA menyebut lokasi toko)."""
    hari = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
    b = p.get("berikut")  # waktu tayang part berikutnya (dari jadwal), kalau ada
    if p.get("terakhir"):
        ajak = "Ini part TERAKHIR musim 1 🎉 Terima kasih sudah mengikuti! Follow untuk cerita berikutnya 🔔"
    elif b:
        kapan = "besok" if (b.date() - p["waktu"].date()).days == 1 else hari[b.weekday()]
        ajak = f"Part {p['part'] + 1} tayang {kapan} jam {b:%H.%M}. Follow supaya tidak ketinggalan 🔔"
    else:
        ajak = f"Part {p['part'] + 1} segera tayang. Follow supaya tidak ketinggalan kelanjutannya 🔔"
    return "\n\n".join([
        f"✉️ {p['nama']}",
        "Surat itu datang tanpa nama pengirim... siapa yang menulisnya? 🤔\nTulis tebakanmu di komentar 👇",
        ajak,
        "⚠️ Cerita ini hanya fiktif. Apabila terdapat kesamaan nama tokoh, tempat, atau kejadian, "
        "hal tersebut merupakan unsur ketidaksengajaan.",
        "#misterisurattanpanama #ceritabersambung #ceritamisteri #animasi #ceritaanimasi"])


def caption_otomatis(p) -> str:
    if p.get("jenis") == "cerita":
        return caption_cerita(p)
    kat = "".join(ch for ch in p.get("kategori", "").lower() if ch.isalnum())
    tag = HASHTAG if MODE_PROMO else HASHTAG.replace(" #atkmurah", "")  # tanpa kesan promo saat mode promo mati
    tag += f" #{kat}" if kat else ""
    bagian = [p["nama"] + (f"\n{p['detail']}" if p.get("detail") else "")]
    if p.get("poin"):
        bagian.append("\n".join(f"✅ {x}" for x in p["poin"]))
    if p.get("harga"):
        bagian.append("\n".join(f"• {h['label']}: {rupiah(h['nilai'])}" for h in p["harga"]))
    bagian.append(f"Pesan langsung via WhatsApp {TOKO['wa']} 📲\n📍 {TOKO['fb']}")
    bagian.append(tag)
    return "\n\n".join(bagian)


def rupiah(n: int) -> str:
    return "Rp" + f"{int(n):,}".replace(",", ".")


# Rahasia (diisi di GitHub → Settings → Secrets and variables → Actions)
SHEET_CSV_URL = _env("SHEET_CSV_URL", "")
TELEGRAM_BOT_TOKEN = _env("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = _env("TELEGRAM_CHAT_ID", "")
META_PAGE_ID = _env("META_PAGE_ID", "")
META_PAGE_TOKEN = _env("META_PAGE_TOKEN", "")
META_IG_USER_ID = _env("META_IG_USER_ID", "")
GRAPH_VERSION = _env("GRAPH_VERSION", "v25.0")
META_USER_TOKEN = _env("META_USER_TOKEN", "")  # token pengguna jangka panjang (60 hari) dari Meta Developer


def _turunkan_meta():
    """Kalau hanya META_USER_TOKEN yang diisi: ambil ID Halaman, token Halaman & ID Instagram bisnis otomatis."""
    global META_PAGE_ID, META_PAGE_TOKEN, META_IG_USER_ID
    if META_PAGE_TOKEN or not META_USER_TOKEN:
        return
    try:
        import requests
        g = f"https://graph.facebook.com/{GRAPH_VERSION}"
        hal = requests.get(f"{g}/me/accounts", timeout=30, params={
            "fields": "id,name,access_token,instagram_business_account{id,username}",
            "access_token": META_USER_TOKEN}).json().get("data", [])
        pilih = next((h for h in hal if h.get("instagram_business_account")), hal[0] if hal else None)
        if not pilih:
            print("Meta: token tidak punya akses ke Halaman mana pun")
            return
        META_PAGE_ID = META_PAGE_ID or pilih["id"]
        META_PAGE_TOKEN = pilih.get("access_token", "")
        META_IG_USER_ID = META_IG_USER_ID or (pilih.get("instagram_business_account") or {}).get("id", "")
    except Exception as e:  # jangan hentikan bot hanya karena Meta tidak bisa dihubungi
        print("Meta: gagal mengambil akun:", e)


_turunkan_meta()
SERPER_API_KEY = _env("SERPER_API_KEY", "")
# Make.com (posting feed IG+FB tanpa akun developer Meta)
MAKE_WEBHOOK_URL = _env("MAKE_WEBHOOK_URL", "")
GEMINI_API_KEY = _env("GEMINI_API_KEY", "")  # sutradara AI & suara cerita
KATALOG_AKTIF = _env("KATALOG_AKTIF", "0") == "1"  # 0 = story katalog dimatikan
META_REEL = _env("META_REEL", "0") == "1"  # 1 = reel cerita diposting otomatis lewat Meta API
MAKE_REEL = _env("MAKE_REEL", "0") == "1"  # 1 = skenario Make sudah punya rute Reel; 0 = reel dikirim ke Telegram untuk diunggah manual
MAKE_KUNCI = _env("MAKE_KUNCI", "")  # kode rahasia, dicek oleh filter di skenario Make  # opsional, cadangan pencarian gambar

# URL publik folder posters/ (mode GitHub). Kosong = mode laptop: gambar di-host lewat foto Facebook
PUBLIC_BASE_URL = _env("PUBLIC_BASE_URL", "")

CAROUSEL = _env("CAROUSEL", "1") == "1"  # 1 = feed edukasi/info/momen jadi carousel beberapa slide bertema
MODE_PROMO = _env("MODE_PROMO", "0") == "1"  # 0 = feed tanpa harga, baris berjenis promo tidak diproses
DRY_RUN = _env("DRY_RUN", "") == "1"  # 1 = tidak benar-benar kirim/posting
