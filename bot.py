import os
import json
import base64
import random
import requests
from nacl import encoding, public

# 1. قراءة الأسرار من GitHub
X_CLIENT_ID = os.environ["X_CLIENT_ID"].strip()
X_CLIENT_SECRET = os.environ["X_CLIENT_SECRET"].strip()
X_REFRESH_TOKEN = os.environ["X_REFRESH_TOKEN"].strip()
GH_PAT = os.environ["GH_PAT"].strip()
ADMITAD_CLIENT_ID = os.environ["ADMITAD_CLIENT_ID"].strip()
ADMITAD_BASE64_HEADER = os.environ["ADMITAD_BASE64_HEADER"].strip()
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
GITHUB_REPOSITORY = os.environ["GITHUB_REPOSITORY"].strip()

HISTORY_FILE = "posted_coupons.txt"


def update_github_secret(secret_name, secret_value):
    """تحديث قيمة X_REFRESH_TOKEN داخل GitHub Secrets تلقائياً"""
    headers = {
        "Authorization": f"Bearer {GH_PAT}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    key_url = f"https://github.com{GITHUB_REPOSITORY}/actions/secrets/public-key"
    key_res = requests.get(key_url, headers=headers)
    if not key_res.ok:
        print("GitHub Key Error:", key_res.status_code, key_res.text)
        key_res.raise_for_status()
    key_data = key_res.json()

    public_key = public.PublicKey(key_data["key"].encode("utf-8"), encoding.Base64Encoder())
    sealed_box = public.SealedBox(public_key)
    encrypted = sealed_box.encrypt(secret_value.encode("utf-8"))
    encrypted_value = base64.b64encode(encrypted).decode("utf-8")

    put_url = f"https://github.com{GITHUB_REPOSITORY}/actions/secrets/{secret_name}"
    put_res = requests.put(
        put_url,
        headers=headers,
        json={"encrypted_value": encrypted_value, "key_id": key_data["key_id"]}
    )
    if not put_res.ok:
        print("GitHub Put Secret Error:", put_res.status_code, put_res.text)
        put_res.raise_for_status()
    print("✅ تم تحديث X_REFRESH_TOKEN بنجاح في GitHub Secrets.")


def get_x_access_token():
    """تجديد مفتاح الدخول لـ X وحفظ التوكن الجديد"""
    url = "https://x.com"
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


def get_admitad_coupons():
    """الاتصال بـ Admitad API وجلب الكوبونات المتاحة"""
    auth_header = ADMITAD_BASE64_HEADER
    if not auth_header.startswith("Basic "):
        auth_header = f"Basic {auth_header}"

    token_res = requests.post(
        "https://admitad.com",
        headers={"Authorization": auth_header},
        data={
            "grant_type": "client_credentials",
            "client_id": ADMITAD_CLIENT_ID,
            "scope": "coupons coupons_for_website advcampaigns_for_website"
        }
    )
    if not token_res.ok:
        print("Admitad Token Error:", token_res.status_code, token_res.text)
        token_res.raise_for_status()
    admitad_token = token_res.json()["access_token"]

    coupons_res = requests.get(
        "https://admitad.com",
        headers={"Authorization": f"Bearer {admitad_token}"},
        params={"limit": 50}
    )
    if not coupons_res.ok:
        print("Admitad Coupons Error:", coupons_res.status_code, coupons_res.text)
        coupons_res.raise_for_status()
    return coupons_res.json().get("results", [])


def generate_tweet_with_gemini(coupon):
    """صياغة تغريدة تسويقية احترافية باستخدام Gemini API"""
    campaign = coupon.get("campaign", {}).get("name", "متجر عالمي")
    title = coupon.get("name", "خصم حصري")
    discount = coupon.get("discount", "")
    promocode = coupon.get("promocode", "")
    link = coupon.get("goto_link", "")

    prompt = f"""
    اكتب تغريدة تسويقية قصيرة وجذابة باللغة العربية للترويج لهذا العرض الحصري (يجب ألا يتجاوز النص 210 أحرف لترك مساحة للرابط):
    - المتجر: {campaign}
    - العرض: {title}
    - قيمة الخصم: {discount}
    - كود الخصم (إن وجد): {promocode if promocode else 'بدون كود - خصم مباشر'}
    
    الشروط:
    - استخدم 2 إيموجي مناسبين فقط.
    - أضف 2 هاشتاج شائعين ومناسبين.
    - لا تضع أي رابط في ردك (سأضيف الرابط بنفسي في النهاية).
    - أعطني نص التغريدة مباشرة دون أي مقدمات.
    """

    url = f"https://googleapis.com{GEMINI_API_KEY}"
    res = requests.post(
        url,
        headers={"Content-Type": "application/json"},
        json={"contents": [{"parts": [{"text": prompt}]}]}
    )
    if not res.ok:
        print("Gemini Error:", res.status_code, res.text)
        res.raise_for_status()
    tweet_body = res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    return f"{tweet_body}\n\n🔗 {link}"


def post_to_x(access_token, text):
    """نشر التغريدة على منصة X"""
    res = requests.post(
        "https://x.com",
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

    # 1. تجديد مفتاح X أولاً لضمان عدم ضياع التوكن
    x_token = get_x_access_token()

    # 2. جلب الكوبونات من Admitad
    coupons = get_admitad_coupons()
    available = [c for c in coupons if str(c.get("id")) not in posted_ids and c.get("goto_link")]

    if not available:
        print("⚠️ لا توجد كوبونات جديدة غير منشورة حالياً.")
        return

    # 3. اختيار عرض عشوائي وتوليد التغريدة ونشرها
    chosen = random.choice(available)
    tweet_text = generate_tweet_with_gemini(chosen)
    print("📝 نص التغريدة:\n", tweet_text)

    post_to_x(x_token, tweet_text)

    # 4. حفظ رقم الكوبون في السجل
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(f"{chosen['id']}\n")


if __name__ == "__main__":
    main()
