import os
import json
import base64
import random
import requests
from nacl import encoding, public

X_CLIENT_ID = os.environ["X_CLIENT_ID"].strip()
X_CLIENT_SECRET = os.environ["X_CLIENT_SECRET"].strip()
X_REFRESH_TOKEN = os.environ["X_REFRESH_TOKEN"].strip()
GH_PAT = os.environ["GH_PAT"].strip()
ADMITAD_CLIENT_ID = os.environ["ADMITAD_CLIENT_ID"].strip()
ADMITAD_BASE64_HEADER = os.environ["ADMITAD_BASE64_HEADER"].strip()
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
GITHUB_REPOSITORY = os.environ["GITHUB_REPOSITORY"].strip()
DEFAULT_AFFILIATE_LINK = os.environ.get("DEFAULT_AFFILIATE_LINK", "").strip()

HISTORY_FILE = "posted_coupons.txt"

GH_API = "https://api." + "github.com"
X_API = "https://api." + "x.com"
ADMITAD_API = "https://api." + "admitad.com"
GEMINI_API = "https://generativelanguage." + "googleapis.com"


def update_github_secret(secret_name, secret_value):
    headers = {
        "Authorization": f"Bearer {GH_PAT}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    key_url = f"{GH_API}/repos/{GITHUB_REPOSITORY}/actions/secrets/public-key"
    key_res = requests.get(key_url, headers=headers)
    key_res.raise_for_status()
    key_data = key_res.json()

    public_key = public.PublicKey(key_data["key"].encode("utf-8"), encoding.Base64Encoder())
    sealed_box = public.SealedBox(public_key)
    encrypted = sealed_box.encrypt(secret_value.encode("utf-8"))
    encrypted_value = base64.b64encode(encrypted).decode("utf-8")

    put_url = f"{GH_API}/repos/{GITHUB_REPOSITORY}/actions/secrets/{secret_name}"
    put_res = requests.put(
        put_url,
        headers=headers,
        json={"encrypted_value": encrypted_value, "key_id": key_data["key_id"]}
    )
    put_res.raise_for_status()
    print("✅ تم تحديث X_REFRESH_TOKEN بنجاح في GitHub Secrets.")


def get_x_access_token():
    url = f"{X_API}/2/oauth2/token"
    auth_str = f"{X_CLIENT_ID}:{X_CLIENT_SECRET}"
    b64_auth = base64.b64encode(auth_str.encode()).decode()

    headers = {
        "Authorization": f"Basic {b64_auth}",
        "Content-Type": "application/x-www-form-urlencoded"
    }
    data = {
        "refresh_token": X_REFRESH_TOKEN,
        "grant_type": "refresh_token"
    }
    res = requests.post(url, headers=headers, data=data)
    if not res.ok:
        print("X Token Error:", res.status_code, res.text)
        res.raise_for_status()
    tokens = res.json()

    new_refresh = tokens.get("refresh_token")
    if new_refresh:
        update_github_secret("X_REFRESH_TOKEN", new_refresh)

    return tokens["access_token"]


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
    if not token_res.ok:
        print("Admitad Token Error:", token_res.status_code, token_res.text)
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
    models = ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-flash-latest", "gemini-pro"]
    for model in models:
        url = f"{GEMINI_API}/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        res = requests.post(
            url,
            headers={"Content-Type": "application/json"},
            json={"contents": [{"parts": [{"text": prompt}]}]}
        )
        if res.ok:
            print(f"✅ تم التوليد بنجاح عبر نموذج: {model}")
            return res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    
    # خطة بديلة ذكية في حال تعطل مفتاح Gemini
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


def post_to_x(access_token, text):
    res = requests.post(
        f"{X_API}/2/tweets",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        },
        json={"text": text}
    )
    if not res.ok:
        print("X Post Error:", res.status_code, res.text)
        res.raise_for_status()
    print("🚀 تم نشر التغريدة بنجاح على منصة X!")


def main():
    posted_ids = set()
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            posted_ids = set(line.strip() for line in f if line.strip())

    # 1. تجديد مفتاح X
    x_token = get_x_access_token()

    # 2. جلب كوبونات مساحتك الإعلانية من Admitad
    coupons = get_admitad_data()
    available = [c for c in coupons if str(c.get("id")) not in posted_ids and c.get("goto_link")]

    if available:
        chosen = random.choice(available)
        tweet_text = generate_tweet(coupon=chosen)
        print("📝 نص التغريدة (كوبون):\n", tweet_text)
        post_to_x(x_token, tweet_text)
        with open(HISTORY_FILE, "a", encoding="utf-8") as f:
            f.write(f"{chosen['id']}\n")
    elif DEFAULT_AFFILIATE_LINK:
        tweet_text = generate_tweet(coupon=None)
        print("📝 نص التغريدة (عرض افتراضي):\n", tweet_text)
        post_to_x(x_token, tweet_text)
    else:
        print("⚠️ لا توجد كوبونات متاحة ولم يتم إضافة DEFAULT_AFFILIATE_LINK.")


if __name__ == "__main__":
    main()
