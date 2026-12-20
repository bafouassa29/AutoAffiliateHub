import os
import random
import requests

ADMITAD_CLIENT_ID = os.environ["ADMITAD_CLIENT_ID"].strip()
ADMITAD_BASE64_HEADER = os.environ["ADMITAD_BASE64_HEADER"].strip()
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
MAKE_WEBHOOK_URL = os.environ["MAKE_WEBHOOK_URL"].strip()
DEFAULT_AFFILIATE_LINK = os.environ.get("DEFAULT_AFFILIATE_LINK", "").strip()

HISTORY_FILE = "posted_coupons.txt"
ADMITAD_API = "https://api." + "admitad.com"
GEMINI_API = "https://generativelanguage." + "googleapis.com"


def get_admitad_data():
    auth_header = ADMITAD_BASE64_HEADER
    if not auth_header.startswith("Basic "):
        auth_header = f"Basic {auth_header}"

    token_res = requests.post(
        f"{ADMITAD_API}/token/",
        headers={"Authorization": auth_header},
        data={
            "grant_type": "client_credentials",
            "client_id": ADMITAD_CLIENT_ID,
            "scope": "coupons coupons_for_website advcampaigns_for_website websites"
        }
    )
    token_res.raise_for_status()
    admitad_token = token_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {admitad_token}"}

    sites_res = requests.get(f"{ADMITAD_API}/websites/", headers=headers)
    coupons = []
    if sites_res.ok:
        for site in sites_res.json().get("results", []):
            site_id = site.get("id")
            c_res = requests.get(f"{ADMITAD_API}/coupons/website/{site_id}/", headers=headers, params={"limit": 50})
            if c_res.ok:
                coupons.extend(c_res.json().get("results", []))

    return coupons


def call_gemini(prompt):
    models = ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-pro"]
    for model in models:
        url = f"{GEMINI_API}/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        res = requests.post(
            url,
            headers={"Content-Type": "application/json"},
            json={"contents": [{"parts": [{"text": prompt}]}]}
        )
        if res.ok:
            return res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

    fallback_tweets = [
        "🔥 لا تفوت أقوى العروض والتخفيضات الحصرية اليوم! تسوق بذكاء ووفر أكثر عبر الرابط التالي 👇\n#عروض #تخفيضات",
        "✨ صفقات مميزة بأسعار لا تُقاوم لفترة محدودة! اكتشف المنتجات الأكثر طلباً الآن 🛒\n#تسوق #خصومات",
        "⚡ تخفيضات كبرى على تشكيلة واسعة من المنتجات المختارة بعناية! اغتنم الفرصة الآن 👇\n#عروض_اليوم #تسوق_اونلاين"
    ]
    return random.choice(fallback_tweets)


def generate_tweet(coupon=None):
    if coupon:
        campaign = coupon.get("campaign", {}).get("name", "متجر عالمي")
        title = coupon.get("name", "خصم حصري")
        discount = coupon.get("discount", "")
        promocode = coupon.get("promocode", "")
        link = coupon.get("goto_link", "")

        prompt = f"""
        اكتب تغريدة تسويقية قصيرة وجذابة باللغة العربية للترويج لهذا العرض الحصري (الحد الأقصى 210 أحرف):
        - المتجر: {campaign}
        - العرض: {title}
        - الخصم: {discount}
        - الكود: {promocode if promocode else 'خصم مباشر بدون كود'}
        استخدم 2 إيموجي و 2 هاشتاج فقط، ولا تضع أي رابط في ردك. أعطني نص التغريدة مباشرة.
        """
        tweet_body = call_gemini(prompt)
        return f"{tweet_body}\n\n🔗 {link}"
    else:
        angles = [
            "التسوق الذكي واقتناص أقوى التخفيضات اليومية على المنتجات الأكثر طلباً",
            "عروض حصرية وتخفيضات كبرى لفترة محدودة على الإلكترونيات والإكسسوارات",
            "أفضل الصفقات والمنتجات الرائجة بأسعار تنافسية وتوصيل سريع",
            "توفير حقيقي على مشترياتك اليومية مع باقة من العروض المختارة بعناية"
        ]
        chosen_angle = random.choice(angles)
        prompt = f"""
        اكتب تغريدة تسويقية قصيرة ومشوقة باللغة العربية (الحد الأقصى 210 أحرف) حول: {chosen_angle}.
        شجع القارئ على استكشاف العروض المتاحة عبر الرابط أدناه.
        استخدم 2 إيموجي و 2 هاشتاج شائعين فقط، ولا تضع أي رابط في ردك. أعطني نص التغريدة مباشرة.
        """
        tweet_body = call_gemini(prompt)
        return f"{tweet_body}\n\n🔗 {DEFAULT_AFFILIATE_LINK}"


def send_to_make(text):
    res = requests.post(MAKE_WEBHOOK_URL, json={"text": text})
    res.raise_for_status()
    print("🚀 تم إرسال التغريدة بنجاح إلى Make.com للنشر على X!")


def main():
    posted_ids = set()
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            posted_ids = set(line.strip() for line in f if line.strip())

    coupons = get_admitad_data()
    available = [c for c in coupons if str(c.get("id")) not in posted_ids and c.get("goto_link")]

    if available:
        chosen = random.choice(available)
        tweet_text = generate_tweet(coupon=chosen)
        print("📝 نص التغريدة (كوبون):\n", tweet_text)
        send_to_make(tweet_text)
        with open(HISTORY_FILE, "a", encoding="utf-8") as f:
            f.write(f"{chosen['id']}\n")
    elif DEFAULT_AFFILIATE_LINK:
        tweet_text = generate_tweet(coupon=None)
        print("📝 نص التغريدة (عرض افتراضي):\n", tweet_text)
        send_to_make(tweet_text)
    else:
        print("⚠️ لا توجد كوبونات متاحة ولم يتم إضافة DEFAULT_AFFILIATE_LINK.")


if __name__ == "__main__":
    main()
