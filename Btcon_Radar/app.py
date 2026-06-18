import streamlit as st
import MetaTrader5 as mt5
import pandas as pd
from google import genai
from datetime import datetime
import time

# --- 1. الإعدادات الأساسية ---
GEMINI_API_KEY = "AIzaSyCIFIiRGcrV9imk2FMVkrqezBiAyqnm3ng"
client = genai.Client(api_key=GEMINI_API_KEY)

st.set_page_config(
    page_title="Gold Radar Pro | V2.5",
    page_icon="🟡",
    layout="wide"
)

# --- 2. مهارات الـ CSS (التنسيق البصري) ---
st.markdown("""
    <style>
    /* خلفية التطبيق */
    .stApp {
        background-color: #0b0e11;
        color: #e0e0e0;
    }
    
    /* تنسيق بطاقات السعر (Metrics) */
    [data-testid="stMetric"] {
        background: #161a1e;
        border-radius: 12px;
        padding: 20px;
        border: 1px solid #2b2f36;
        transition: 0.3s;
    }
    [data-testid="stMetric"]:hover {
        border-color: #d4af37;
        transform: translateY(-5px);
    }

    /* كرت القرار النهائي (التوصية) */
    .decision-card {
        padding: 35px;
        border-radius: 20px;
        text-align: center;
        margin: 20px 0;
        border: 2px solid #d4af37;
        background: linear-gradient(145deg, #1e1e1e, #121212);
        box-shadow: 0 10px 30px rgba(212, 175, 55, 0.1);
    }
    
    /* العناوين */
    h1 {
        color: #d4af37 !important;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
    }
    h2, h3 {
        color: #d4af37 !important;
    }

    /* إخفاء شريط الأدوات الافتراضي */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    </style>
    """, unsafe_allow_html=True)

# --- 3. الدوال البرمجية (Logic) ---

def get_live_data():
    """جلب بيانات الذهب اللحظية من MT5"""
    if not mt5.initialize():
        return None
    # فريم 15 دقيقة لتحليل لحظي دقيق
    rates = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 100)
    if rates is None:
        mt5.shutdown()
        return None
    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    return df

def get_ai_analysis(price):
    """استشارة Gemini 2.5 لإعطاء الزبدة"""
    prompt = (
        f"أنت كبير محللي الذهب. السعر الحالي {price}$. "
        "أعطني: 1. قرار نهائي (شراء/بيع/انتظار) 2. الهدف الأول والثاني 3. وقف الخسارة 4. خبر اقتصادي واحد مؤثر. "
        "اجعل الإجابة مختصرة جداً ومنظمة في نقاط."
    )
    try:
        response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        return response.text
    except Exception as e:
        return f"⚠️ عذراً، حدث خطأ في الاتصال بالذكاء الاصطناعي: {e}"

# --- 4. واجهة المستخدم (UI) ---

st.markdown("<h1 style='text-align: center;'>🟡 GOLD RADAR INTELLIGENCE</h1>", unsafe_allow_html=True)
st.markdown(f"<p style='text-align: center; color: #888;'>تحديث تلقائي: {datetime.now().strftime('%H:%M:%S')}</p>", unsafe_allow_html=True)

df = get_live_data()

if df is not None:
    last_price = df['close'].iloc[-1]
    prev_price = df['close'].iloc[-2]
    price_diff = last_price - prev_price

    # الصف الأول: المقاييس الرئيسية
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("السعر الحالي", f"${last_price:,.2f}", f"{price_diff:+.2f}")
    with col2:
        st.metric("أعلى سعر (15m)", f"${df['high'].max():,.2f}")
    with col3:
        st.metric("أدنى سعر (15m)", f"${df['low'].min():,.2f}")

    st.divider()

    # الصف الثاني: كرت القرار الذكي
    st.markdown("### 🧐 تحليل Gemini 2.5 اللحظي")
    with st.spinner("جاري تحليل بيانات السوق والأخبار..."):
        analysis_text = get_ai_analysis(last_price)
        st.markdown(f"""
            <div class='decision-card'>
                <h2 style='margin-bottom: 15px;'>🚀 التوصية اللحظية</h2>
                <div style='font-size: 1.1rem; line-height: 1.6; color: #f0f0f0;'>
                    {analysis_text.replace('\n', '<br>')}
                </div>
            </div>
            """, unsafe_allow_html=True)

    # الصف الثالث: الرسم البياني
    st.markdown("### 📈 حركة السعر الأخيرة (XAUUSD)")
    # استخدام Area Chart لإعطاء مظهر عصري
    st.area_chart(df.set_index('time')['close'], use_container_width=True)

else:
    st.error("❌ فشل الاتصال بـ MetaTrader 5. تأكد أن المنصة مفتوحة وأنك مسجل دخول.")

# --- 5. نظام التحديث اللحظي ---
# تحديث الصفحة كل 60 ثانية لضمان دقة البيانات
time.sleep(4*60*60)
st.rerun()