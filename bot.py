import os
import random
import urllib.parse
import requests

ADMITAD_CLIENT_ID = os.environ["ADMITAD_CLIENT_ID"].strip()
ADMITAD_BASE64_HEADER = os.environ["ADMITAD_BASE64_HEADER"].strip()
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
MAKE_WEBHOOK_URL = os.environ["MAKE_WEBHOOK_URL"].strip()
DEFAULT_AFFILIATE_LINK = os.environ.get("DEFAULT_AFFILIATE_LINK", "").strip()

HISTORY_FILE = "posted_history.txt"
ADMITAD_API = "https://api." + "admitad.com"
GEMINI_API = "https://generativelanguage." + "googleapis.com"
ALI_BASE = "https://www." + "aliexpress.com"
IMG_BASE = "https://images." + "unsplash.com"
CB_DOMAIN = "hop." + "clickbank.net"

OFFERS = [
    {
        "id": "ali_super_deals",
        "platform": "aliexpress",
        "lang": "ar",
        "title": "عروض SuperDeals اليومية بخصومات تصل إلى 70% على منتجات مختارة",
        "url": f"{ALI_BASE}/gcp/300000512/nn/index.html",
        "image": f"{IMG_BASE}/photo-1607082348824-0a96f2a4b9da?w=1080&q=80&fm=jpg",
        "hashtags": "#عروض_اليوم #AliExpress"
    },
    {
        "id": "ali_smart_watches",
        "platform": "aliexpress",
        "lang": "ar",
        "title": "أحدث الساعات الذكية وسماعات البلوتوث اللاسلكية بأسعار تنافسية وتوصيل سريع",
        "url": f"{ALI_BASE}/w/wholesale-smart-watch.html",
        "image": f"{IMG_BASE}/photo-1523275335684-37898b6baf30?w=1080&q=80&fm=jpg",
        "hashtags": "#تقنية #ساعات_ذكية"
    },
    {
        "id": "ali_phone_accessories",
        "platform": "aliexpress",
        "lang": "ar",
        "title": "إكسسوارات الهواتف الذكية والشواحن السريعة الأكثر طلباً وتقييماً",
        "url": f"{ALI_BASE}/w/wholesale-phone-accessories.html",
        "image": f"{IMG_BASE}/photo-1583863788434-e58a36330cf0?w=1080&q=80&fm=jpg",
        "hashtags": "#هواتف #إكسسوارات"
    },
    {
        "id": "ali_home_gadgets",
        "platform": "aliexpress",
        "lang": "ar",
        "title": "أدوات منزلية ذكية ومبتكرة لتسهيل حياتك اليومية بأقل تكلفة",
        "url": f"{ALI_BASE}/w/wholesale-smart-home-gadgets.html",
        "image": f"{IMG_BASE}/photo-1556911220-bff31c812dba?w=1080&q=80&fm=jpg",
        "hashtags": "#أدوات_منزلية #تسوق_ذكي"
    },
    {
        "id": "ali_car_gadgets",
        "platform": "aliexpress",
        "lang": "ar",
        "title": "إكسسوارات وتقنيات السيارات الحديثة بأسعار مخفضة لفترة محدودة",
        "url": f"{ALI_BASE}/w/wholesale-car-accessories.html",
        "image": f"{IMG_BASE}/photo-1549317661-bd32c8ce0db2?w=1080&q=80&fm=jpg",
        "hashtags": "#سيارات #عروض"
    },
    {
        "id": "ali_gaming_gear",
        "platform": "aliexpress",
        "lang": "ar",
        "title": "مستلزمات الألعاب ولوحات المفاتيح والإضاءة الاحترافية لعشاق الجيمنج",
        "url": f"{ALI_BASE}/w/wholesale-gaming-accessories.html",
        "image": f"{IMG_BASE}/photo-1542751371-adc38448a05e?w=1080&q=80&fm=jpg",
        "hashtags": "#جيمنج #ألعاب"
    },
    {
        "id": "cb_phytomem_one",
        "platform": "clickbank",
        "lang": "en",
        "title": "Phytomem One: 10-in-1 natural neuro-support formula designed for lasting mental clarity, sharp memory, and daily brain focus",
        "url": f"https://65aecj0rkf0mhtflopyfzdtl4i.{CB_DOMAIN}",
        "image": f"{IMG_BASE}/photo-1507413245164-6160d8298b31?w=1080&q=80&fm=jpg",
        "hashtags": "#BrainHealth #MentalClarity #Focus"
    },
    {
        "id": "cb_audifort",
        "platform": "clickbank",
        "lang": "en",
        "title": "Audifort: All-natural botanical drops crafted to support healthy hearing, reduce mental fog, and promote daily ear comfort",
        "url": f"https://3f0e3drhii1ljr5v4ap90p3yfz.{CB_DOMAIN}",
        "image": f"{IMG_BASE}/photo-1518609878373-06d740f60d8b?w=1080&q=80&fm=jpg",
        "hashtags": "#Wellness #HealthyLiving #Mindfulness"
    },
    {
        "id": "cb_smart_water_box",
        "platform": "clickbank",
        "lang": "en",
        "title": "SmartWaterBox: Step-by-step DIY blueprint showing any homeowner how to build a clean, self-sustaining water generator at home",
        "url": f"https://fcf4ckyncm4mkt4qoiun1z0pa2.{CB_DOMAIN}",
        "image": f"{IMG_BASE}/photo-1548839140-29a749e1cf4d?w=1080&q=80&fm=jpg",
        "hashtags": "#CleanWater #DIYProjects #SelfReliance"
    },
    {
        "id": "cb_water_freedom",
        "platform": "clickbank",
        "lang": "en",
        "title": "Water Freedom System: Simple step-by-step digital guide to producing fresh, pure drinking water right from thin air",
        "url": f"https://6d609hylik-dbu9kqjqjhceo9m.{CB_DOMAIN}",
        "image": f"{IMG_BASE}/photo-1502082553048-f009c37129b9?w=1080&q=80&fm=jpg",
        "hashtags": "#OffGrid #Prepper #WaterSecurity"
    },
    {
        "id": "cb_energy_revolution",
        "platform": "clickbank",
        "lang": "en",
        "title": "Energy Revolution System: Practical home power blueprint designed to slash electricity bills and build independent backup energy",
        "url": f"https://8c12el3idc5lp21zqjth6y6u55.{CB_DOMAIN}",
        "image": f"{IMG_BASE}/photo-1509391366360-2e959784a276?w=1080&q=80&fm=jpg",
        "hashtags": "#SaveEnergy #OffGridLiving #GreenEnergy"
    }
]

def get_admitad_token():
    auth_header = ADMITAD_BASE64_HEADER
    if not auth_header.startswith("Basic "):
        auth_header = f"Basic {auth_header}"

    res = requests.post(
        f"{ADMITAD_API}/token/",
        headers={"Authorization": auth_header},
        data={
            "grant_type": "client_credentials",
            "client_id": ADMITAD_CLIENT_ID,
            "scope": "deeplink_generator advcampaigns_for_website websites coupons coupons_for_website"
        }
    )
    res.raise_for_status()
    return res.json()["access_token"]

def generate_deeplink(token, target_url):
    headers = {"Authorization": f"Bearer {token}"}
    try:
        sites_res = requests.get(f"{ADMITAD_API}/websites/", headers=headers)
        if sites_res.ok and sites_res.json().get("results"):
            site_id = sites_res.json()["results"][0]["id"]
            camps_res = requests.get(f"{ADMITAD_API}/advcampaigns/website/{site_id}/", headers=headers)
            if camps_res.ok:
                for camp in camps_res.json().get("results", []):
                    if "aliexpress" in camp.get("name", "").lower():
                        camp_id = camp["id"]
                        dl_url = f"{ADMITAD_API}/deeplink/{site_id}/advcampaign/{camp_id}/"
                        dl_res = requests.get(dl_url, headers=headers, params={"ulp": target_url})
                        if dl_res.ok and dl_res.json():
                            item = dl_res.json()[0]
                            return item["link"] if isinstance(item, dict) else str(item)
    except Exception as e:
        print("⚠️ تعذر توليد Deeplink:", e)

    if DEFAULT_AFFILIATE_LINK:
        sep = "&" if "?" in DEFAULT_AFFILIATE_LINK else "?"
        return f"{DEFAULT_AFFILIATE_LINK}{sep}ulp={urllib.parse.quote(target_url, safe='')}"
    return target_url

def call_gemini(prompt):
    models = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]
    for model in models:
        url = f"{GEMINI_API}/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        res = requests.post(
            url,
            headers={"Content-Type": "application/json"},
            json={"contents": [{"parts": [{"text": prompt}]}]}
        )
        if res.ok:
            return res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    return None

def main():
    recent_ids = []
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            recent_ids = [line.strip() for line in f if line.strip()][-6:]

    available_offers = [o for o in OFFERS if o["id"] not in recent_ids]
    if not available_offers:
        available_offers = OFFERS

    chosen = random.choice(available_offers)
    print("🎯 المنصة المختارة:", chosen["platform"], "| العرض:", chosen["id"])

    if chosen["platform"] == "aliexpress":
        token = get_admitad_token()
        affiliate_link = generate_deeplink(token, chosen["url"])
        prompt = f"""
        اكتب تغريدة تسويقية قصيرة وجذابة باللغة العربية (الحد الأقصى 190 حرفاً) للترويج لـ:
        {chosen['title']}
        الشروط:
        - استخدم 2 إيموجي جذابين.
        - لا تكتب أي روابط أو هاشتاجات في ردك (سأضيفها بنفسي).
        - اجعل الأسلوب حماسياً يشجع على الشراء واكتشاف العرض.
        """
        ai_text = call_gemini(prompt)
        if not ai_text:
            ai_text = f"🔥 {chosen['title']}! اكتشف أفضل الصفقات الآن 👇"
        full_tweet = f"{ai_text}\n{chosen['hashtags']}\n\n🛒 رابط العرض:\n{affiliate_link}"
    else:
        affiliate_link = chosen["url"]
        prompt = f"""
        Write a short, high-converting promotional tweet in English (maximum 190 characters) for:
        {chosen['title']}
        Rules:
        - Use 2 engaging emojis.
        - Do NOT include any links or hashtags in your response (I will add them myself).
        - Make the tone persuasive, benefit-driven, and curiosity-sparking without making exaggerated medical guarantees.
        """
        ai_text = call_gemini(prompt)
        if not ai_text:
            ai_text = f"🚀 Discover {chosen['title']}! Check out the full details today 👇"
        full_tweet = f"{ai_text}\n{chosen['hashtags']}\n\n👉 Learn more here:\n{affiliate_link}"

    if len(full_tweet) > 275:
        max_ai_len = 275 - (len(full_tweet) - len(ai_text))
        ai_text = ai_text[:max_ai_len - 3].rsplit(" ", 1)[0] + "..."
        if chosen["platform"] == "aliexpress":
            full_tweet = f"{ai_text}\n{chosen['hashtags']}\n\n🛒 رابط العرض:\n{affiliate_link}"
        else:
            full_tweet = f"{ai_text}\n{chosen['hashtags']}\n\n👉 Learn more here:\n{affiliate_link}"

    image_url = chosen["image"]
    print("📝 التغريدة الجاهزة:\n", full_tweet)
    print("🖼️ رابط الصورة:\n", image_url)

    payload = {
