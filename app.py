import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime

# ============ إعدادات الصفحة ============
st.set_page_config(
    page_title="لوحة البورصة المصرية - توصيات ذكية",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .byline {display:flex;justify-content:center;align-items:center;gap:10px;padding:8px 12px;margin-bottom:10px;background:linear-gradient(135deg,#e8eeff,#ffffff);border:1px solid #e5e7eb;border-radius:12px;}
    .byline .author {font-weight:800;font-size:14px;background:linear-gradient(90deg,#1d4ed8,#0a9f5c);-webkit-background-clip:text;background-clip:text;color:transparent;}
    .live-dot {display:inline-block;width:8px;height:8px;border-radius:50%;background:#0a9f5c;animation:pulse 1.6s infinite;}
    @keyframes pulse {0%{box-shadow:0 0 0 0 rgba(10,159,92,0.6);}70%{box-shadow:0 0 0 8px rgba(10,159,92,0);}100%{box-shadow:0 0 0 0 rgba(10,159,92,0);}}
    .up{color:#0a9f5c;} .dn{color:#d92d3a;} .nu{color:#6b7280;}
    .pick-card{background:linear-gradient(135deg,#f0fdf4,#ffffff);border:2px solid #0a9f5c;border-radius:16px;padding:18px;margin:10px 0;}
    .pick-card.bear{background:linear-gradient(135deg,#fef2f2,#ffffff);border-color:#d92d3a;}
    .pick-card h2{margin:0 0 6px 0;font-size:20px;}
    .rec-badge{display:inline-block;padding:6px 14px;border-radius:20px;font-weight:800;font-size:14px;margin-right:6px;}
    .rec-strong-buy{background:#0a9f5c;color:#fff;}
    .rec-buy{background:#22c55e;color:#fff;}
    .rec-hold{background:#9ca3af;color:#fff;}
    .rec-sell{background:#f97316;color:#fff;}
    .rec-strong-sell{background:#d92d3a;color:#fff;}
    .targets{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px;margin-top:12px;}
    .target-box{background:#f9fafb;border:1px solid #e5e7eb;border-radius:10px;padding:10px;text-align:center;}
    .target-box b{display:block;font-size:11px;color:#6b7280;margin-bottom:4px;}
    .target-box .val{font-size:16px;font-weight:700;}
    .conf-bar{height:8px;background:#e5e7eb;border-radius:4px;overflow:hidden;margin-top:4px;}
    .conf-bar i{display:block;height:100%;background:linear-gradient(90deg,#3b82f6,#0a9f5c);}
</style>
""", unsafe_allow_html=True)

# ============ شريط by daniel atef ============
st.markdown("""
<div class="byline">
    <span class="author">✍️ by daniel atef</span>
    <span style="color:#e5e7eb;">·</span>
    <span style="font-size:12px;color:#6b7280;">
        <span class="live-dot"></span> تحديث تلقائي كل 30 ثانية · توصيات ذكية لحظية
    </span>
</div>
""", unsafe_allow_html=True)

st.title("🧠 لوحة البورصة المصرية - توصيات ذكية")
st.caption("بيانات حقيقية من Yahoo Finance (بتأخير ~15 دقيقة) · التحليل بـ 7 مؤشرات فنية متقدمة")

# ============ قائمة الأسهم ============
EGX_TICKERS = {
    "COMI.CA": ("البنك التجاري الدولي", "بنوك"),
    "HRHO.CA": ("إي إف جي هيرمس", "خدمات مالية"),
    "TMGH.CA": ("طلعت مصطفى", "عقارات"),
    "SWDY.CA": ("السويدي إلكتريك", "صناعة"),
    "EAST.CA": ("الشرقية للدخان", "سلع استهلاكية"),
    "ETEL.CA": ("المصرية للاتصالات", "اتصالات"),
    "ABUK.CA": ("أبوقير للأسمدة", "كيماويات"),
    "ORWE.CA": ("النساجون الشرقيون", "غزل ونسيج"),
    "FWRY.CA": ("فوري", "تكنولوجيا"),
    "ESRS.CA": ("حديد عز", "صناعة"),
    "PHDC.CA": ("بالم هيلز", "عقارات"),
    "JUFO.CA": ("جهينة", "أغذية"),
    "AMOC.CA": ("أميك للبترول", "طاقة"),
    "MFPC.CA": ("موبكو", "كيماويات"),
    "SKPC.CA": ("سيدي كرير للبتروكيماويات", "كيماويات"),
    "ORAS.CA": ("أوراسكوم للإنشاء", "مقاولات"),
    "EKHO.CA": ("القابضة المصرية الكويتية", "استثمار"),
    "CLHO.CA": ("كليوباترا للمستشفيات", "رعاية صحية"),
    "ADIB.CA": ("مصرف أبوظبي الإسلامي", "بنوك"),
    "QNBE.CA": ("بنك قطر الوطني", "بنوك"),
    "HELI.CA": ("مصر الجديدة للإسكان", "عقارات"),
    "EFIH.CA": ("إي فاينانس", "تكنولوجيا"),
    "CCAP.CA": ("القلعة", "استثمار"),
    "OCDI.CA": ("سوديك", "عقارات"),
}

# ============ دوال المؤشرات الفنية ============
def compute_rsi(series, period=14):
    delta = series.diff()
    gain = delta.where(delta > 0, 0).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def compute_macd(series, fast=12, slow=26, signal=9):
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd = ema_fast - ema_slow
    sig = macd.ewm(span=signal, adjust=False).mean()
    return macd, sig

def compute_bollinger(series, period=20):
    ma = series.rolling(period).mean()
    std = series.rolling(period).std()
    return ma + 2*std, ma, ma - 2*std

def compute_stochastic(high, low, close, period=14):
    ll = low.rolling(period).min()
    hh = high.rolling(period).max()
    k = 100 * (close - ll) / (hh - ll)
    return k, k.rolling(3).mean()

def compute_atr(high, low, close, period=14):
    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low - close.shift()).abs()
    ], axis=1).max(axis=1)
    return tr.rolling(period).mean()

# ============ محرك التحليل والتوصيات ============
def analyze_stock(hist):
    if hist is None or len(hist) < 50:
        return None
    try:
        close = hist["Close"]
        high = hist["High"]
        low = hist["Low"]
        volume = hist["Volume"]
        price = float(close.iloc[-1])

        rsi = float(compute_rsi(close).iloc[-1])
        macd, macd_sig = compute_macd(close)
        macd_h = float(macd.iloc[-1]) - float(macd_sig.iloc[-1])
        macd_v = float(macd.iloc[-1])

        bb_up, bb_mid, bb_lo = compute_bollinger(close)
        bb_range = float(bb_up.iloc[-1]) - float(bb_lo.iloc[-1])
        bb_pos = (price - float(bb_lo.iloc[-1])) / bb_range if bb_range > 0 else 0.5

        k, d = compute_stochastic(high, low, close)
        stoch_k, stoch_d = float(k.iloc[-1]), float(d.iloc[-1])

        atr = float(compute_atr(high, low, close).iloc[-1])
        avg_vol = float(volume.rolling(20).mean().iloc[-1])
        vol_ratio = float(volume.iloc[-1]) / avg_vol if avg_vol > 0 else 1

        ma5 = float(close.rolling(5).mean().iloc[-1])
        ma20 = float(close.rolling(20).mean().iloc[-1])
        ma50 = float(close.rolling(50).mean().iloc[-1])

        score, total, reasons = 0, 0, []

        # RSI (وزن 2)
        total += 2
        if rsi < 30: score += 2; reasons.append(f"RSI {rsi:.0f} تشبع بيعي")
        elif rsi < 40: score += 1; reasons.append(f"RSI {rsi:.0f} منخفض")
        elif rsi > 70: score -= 2; reasons.append(f"RSI {rsi:.0f} تشبع شرائي")
        elif rsi > 60: score -= 1; reasons.append(f"RSI {rsi:.0f} مرتفع")

        # MACD (وزن 2)
        total += 2
        if macd_h > 0 and macd_v > 0: score += 2; reasons.append("MACD صاعد قوي")
        elif macd_h > 0: score += 1; reasons.append("MACD تقاطع صاعد")
        elif macd_h < 0 and macd_v < 0: score -= 2; reasons.append("MACD هابط قوي")
        elif macd_h < 0: score -= 1; reasons.append("MACD تقاطع هابط")

        # Bollinger (وزن 2)
        total += 2
        if bb_pos < 0.1: score += 2; reasons.append("قريب من حد بولينجر السفلي")
        elif bb_pos < 0.25: score += 1; reasons.append("بولينجر منخفض")
        elif bb_pos > 0.9: score -= 2; reasons.append("قريب من حد بولينجر العلوي")
        elif bb_pos > 0.75: score -= 1; reasons.append("بولينجر مرتفع")

        # Stochastic (وزن 1.5)
        total += 1.5
        if stoch_k < 20 and stoch_d < 20: score += 1.5; reasons.append("Stochastic تشبع بيعي")
        elif stoch_k < 30: score += 0.75; reasons.append("Stochastic منخفض")
        elif stoch_k > 80 and stoch_d > 80: score -= 1.5; reasons.append("Stochastic تشبع شرائي")
        elif stoch_k > 70: score -= 0.75; reasons.append("Stochastic مرتفع")

        # متوسطات (وزن 2)
        total += 2
        if ma5 > ma20 > ma50: score += 2; reasons.append("ترتيب متوسطات صاعد")
        elif ma5 > ma20: score += 1; reasons.append("متوسط 5 فوق 20")
        elif ma5 < ma20 < ma50: score -= 2; reasons.append("ترتيب متوسطات هابط")
        elif ma5 < ma20: score -= 1; reasons.append("متوسط 5 تحت 20")

        # حجم (وزن 1)
        total += 1
        day_ch = (price - float(close.iloc[-2])) / float(close.iloc[-2]) * 100
        if vol_ratio > 1.5 and day_ch > 0: score += 1; reasons.append(f"حجم قوي {vol_ratio:.1f}x مع صعود")
        elif vol_ratio > 1.5 and day_ch < 0: score -= 1; reasons.append(f"حجم قوي {vol_ratio:.1f}x مع هبوط")

        # التصنيف
        n = score / total
        confidence = min(abs(n) * 200, 100)  # 0-100
        # كل ما الإشارات متفقة أكتر، الثقة أعلى
        agree = sum(1 for r in reasons if any(x in r for x in ["تشبع","صاعد","قوي","فوق","سفلي"]))

        if n >= 0.4: rec, rt = "شراء قوي 🚀", "strong_buy"
        elif n >= 0.15: rec, rt = "شراء 🟢", "buy"
        elif n <= -0.4: rec, rt = "بيع قوي 📉", "strong_sell"
        elif n <= -0.15: rec, rt = "بيع 🔴", "sell"
        else: rec, rt = "احتفاظ ⏸️", "hold"

        # أهداف على أساس ATR
        if rt in ("buy", "strong_buy"):
            entry, sl = price, price - 1.5*atr
            t1, t2 = price + 2*atr, price + 4*atr
            rr = (t1-entry)/(entry-sl) if entry-sl > 0 else 0
        elif rt in ("sell", "strong_sell"):
            entry, sl = price, price + 1.5*atr
            t1, t2 = price - 2*atr, price - 4*atr
            rr = (entry-t1)/(sl-entry) if sl-entry > 0 else 0
        else:
            entry, sl = price, price - 2*atr
            t1, t2 = price + 2*atr, price - 2*atr
            rr = 0

        # توقع خطي 5 أيام
        y = close.iloc[-10:].values
        slope, _ = np.polyfit(np.arange(len(y)), y, 1)
        fc = float(price + slope * 5)
        fc_pct = (fc/price - 1) * 100

        return {
            "الإشارة": rec, "نوع": rt, "درجة": round(n*100, 1),
            "ثقة": round(confidence, 0),
            "الأسباب": " · ".join(reasons),
            "دخول": round(entry, 2), "هدف 1": round(t1, 2), "هدف 2": round(t2, 2),
            "وقف خسارة": round(sl, 2), "مخاطرة/مكافأة": round(rr, 2),
            "RSI": round(rsi, 1), "MACD": round(macd_h, 3),
            "Stoch": round(stoch_k, 1), "بولينجر%": round(bb_pos*100, 0),
            "حجم/متوسط": round(vol_ratio, 2),
            "توقع 5 أيام": round(fc, 2), "توقع%": round(fc_pct, 2),
        }
    except Exception:
        return None

# ============ جلب البيانات ============
@st.cache_data(ttl=180)
def fetch_data(tickers):
    rows = []
    for ticker, (name, sector) in tickers.items():
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period="3mo")
            if hist.empty or len(hist) < 50:
                continue
            info = stock.fast_info
            p = info.get("last_price"); pc = info.get("previous_close")
            if not p or not pc: continue
            ch = p - pc; chp = ch/pc*100
            vol = info.get("last_volume") or 0
            a = analyze_stock(hist)
            if not a: continue
            rows.append({
                "الرمز": ticker.replace(".CA",""), "اسم السهم": name, "القطاع": sector,
                "السعر": round(float(p),2), "التغير": round(float(ch),2), "النسبة %": round(float(chp),2),
                "الحجم": int(vol), "القيمة": int(vol*p),
                **a
            })
        except Exception:
            continue
    return pd.DataFrame(rows)

# ============ التحكم في التحديث ============
try:
    from streamlit_autorefresh import st_autorefresh
    st_autorefresh(interval=30_000, key="auto")
except ImportError:
    pass

col_r1, col_r2 = st.columns([3,1])
with col_r2:
    if st.button("🔄 تحديث فوري", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

with st.spinner("جاري تحليل السوق وتوليد التوصيات..."):
    df = fetch_data(EGX_TICKERS)

if df.empty:
    st.error("تعذر جلب البيانات. جرب التحديث أو تحقق من الاتصال.")
    st.stop()

now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
st.caption(f"⏱️ آخر تحليل: **{now_str}** · البيانات من Yahoo Finance (تأخير ~15 دقيقة)")

# ============ توصية اللحظة (Top Pick) ============
buys = df[df["نوع"].isin(["strong_buy","buy"])].sort_values("ثقة", ascending=False)
sells = df[df["نوع"].isin(["strong_sell","sell"])].sort_values("ثقة", ascending=False)

if not buys.empty:
    top = buys.iloc[0]
    badge = "rec-strong-buy" if top["نوع"]=="strong_buy" else "rec-buy"
    st.markdown(f"""
    <div class="pick-card">
        <h2>🎯 توصية اللحظة · {top['اسم السهم']} ({top['الرمز']})</h2>
        <div>
            <span class="rec-badge {badge}">{top['الإشارة']}</span>
            <span style="color:#6b7280;font-size:13px;">القطاع: {top['القطاع']} · السعر: <b>{top['السعر']:.2f} EGP</b></span>
        </div>
        <div style="margin-top:8px;font-size:13px;color:#374151;"><b>الأسباب:</b> {top['الأسباب']}</div>
        <div class="conf-bar"><i style="width:{top['ثقة']}%;"></i></div>
        <div style="font-size:12px;color:#6b7280;margin-top:4px;">الثقة: <b>{top['ثقة']:.0f}%</b> · درجة الإشارة: {top['درجة']:+.0f}</div>
        <div class="targets">
            <div class="target-box"><b>دخول</b><div class="val">{top['دخول']:.2f}</div></div>
            <div class="target-box"><b>هدف 1</b><div class="val up">{top['هدف 1']:.2f}</div></div>
            <div class="target-box"><b>هدف 2</b><div class="val up">{top['هدف 2']:.2f}</div></div>
            <div class="target-box"><b>وقف خسارة</b><div class="val dn">{top['وقف خسارة']:.2f}</div></div>
            <div class="target-box"><b>مخاطرة/مكافأة</b><div class="val">{top['مخاطرة/مكافأة']:.2f}x</div></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ============ ملخص السوق ============
st.subheader("📊 ملخص السوق")
g = df[df["النسبة %"]>0]; l = df[df["النسبة %"]<0]; nu = df[df["النسبة %"]==0]
c1,c2,c3,c4 = st.columns(4)
c1.metric("صاعدة", len(g)); c2.metric("هابطة", len(l))
c3.metric("محايدة", len(nu)); c4.metric("متوسط التغير", f"{df['النسبة %'].mean():.2f}%")

# ============ التوصيات ============
st.subheader("🎯 التوصيات المصنفة")
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🚀 شراء قوي", "🟢 شراء", "🔴 بيع", "📉 بيع قوي", "📋 كل الأسهم"
])

COLS = ["الرمز","اسم السهم","السعر","النسبة %","الإشارة","ثقة","درجة","دخول","هدف 1","هدف 2","وقف خسارة","مخاطرة/مكافأة","الأسباب"]

def show_tab(data, sort_by="ثقة"):
    if data.empty:
        st.info("لا توجد أسهم في هذه الفئة حاليًا.")
        return
    data = data.sort_values(sort_by, ascending=False)
    st.dataframe(
        data[COLS],
        column_config={
            "السعر": st.column_config.NumberColumn(format="%.2f"),
            "النسبة %": st.column_config.NumberColumn(format="%+.2f%%"),
            "ثقة": st.column_config.ProgressColumn(format="%d%%", min_value=0, max_value=100),
            "درجة": st.column_config.NumberColumn(format="%+.0f"),
            "دخول": st.column_config.NumberColumn(format="%.2f"),
            "هدف 1": st.column_config.NumberColumn(format="%.2f"),
            "هدف 2": st.column_config.NumberColumn(format="%.2f"),
            "وقف خسارة": st.column_config.NumberColumn(format="%.2f"),
            "مخاطرة/مكافأة": st.column_config.NumberColumn(format="%.2fx"),
        },
        hide_index=True, use_container_width=True, height=420
    )

with tab1: show_tab(df[df["نوع"]=="strong_buy"])
with tab2: show_tab(df[df["نوع"]=="buy"])
with tab3: show_tab(df[df["نوع"]=="sell"])
with tab4: show_tab(df[df["نوع"]=="strong_sell"])
with tab5:
    search = st.text_input("🔍 ابحث:", "")
    d5 = df
    if search:
        d5 = df[df["اسم السهم"].str.contains(search, case=False, na=False) | df["الرمز"].str.contains(search, case=False, na=False)]
    show_tab(d5)

# ============ تفاصيل سهم ============
st.divider()
st.subheader("🔎 تفاصيل سهم كامل")
sel = st.selectbox("اختار سهم:", ["—"]+df["الرمز"].tolist(),
    format_func=lambda x: x if x=="—" else f"{x} — {df[df['الرمز']==x]['اسم السهم'].values[0]}")

if sel != "—":
    r = df[df["الرمز"]==sel].iloc[0]
    a,b,c,d = st.columns(4)
    a.metric("السعر", f"{r['السعر']:.2f} EGP", f"{r['النسبة %']:+.2f}%")
    b.metric("الإشارة", r["الإشارة"])
    c.metric("الثقة", f"{r['ثقة']:.0f}%")
    d.metric("مخاطرة/مكافأة", f"{r['مخاطرة/مكافأة']:.2f}x")
    st.info(f"**الأسباب:** {r['الأسباب']}")
    st.markdown(f"""
    | المؤشر | القيمة | المؤشر | القيمة |
    |---|---|---|---|
    | RSI | {r['RSI']} | MACD Histogram | {r['MACD']} |
    | Stochastic | {r['Stoch']} | موقع بولينجر | {r['بولينجر%']}% |
    | حجم/متوسط | {r['حجم/متوسط']}x | توقع 5 أيام | {r['توقع 5 أيام']:.2f} ({r['توقع%']:+.2f}%) |
    """)

st.divider()
st.caption("⚠️ **إخلاء مسؤولية:** التوصيات آلية مبنية على 7 مؤشرات فنية على بيانات حقيقية، وليست نصيحة استثمارية. القرار النهائي مسؤوليتك وحدك.")
