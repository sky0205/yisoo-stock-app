import html
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import FinanceDataReader as fdr
import pandas as pd
import requests
import streamlit as st
import yfinance as yf
import os

st.set_page_config(page_title="이수할아버지의 냉정 진단기 최종본", layout="wide")

# --- 🔒 자물쇠(비밀번호) 보안 장치 ---
def check_password():
    correct_pw = str(st.secrets.get("APP_PASSWORD", "1111"))

    def password_entered():
        if st.session_state["password"] == correct_pw:
            st.session_state["password_correct"] = True
            del st.session_state["password"]
        else:
            st.session_state["password_correct"] = False

    if "password_correct" not in st.session_state:
        st.subheader("🔒 이수할아버지의 냉정 진단기 - 보안 접속")
        st.text_input("비밀번호를 입력하시구먼요:", type="password", on_change=password_entered, key="password")
        return False
    elif not st.session_state["password_correct"]:
        st.subheader("🔒 이수할아버지의 냉정 진단기 - 보안 접속")
        st.text_input("비밀번호를 입력하시구먼요:", type="password", on_change=password_entered, key="password")
        st.error("😕 비밀번호가 틀렸사옵니다. 다시 확인하시구먼요!")
        return False
    else:
        return True

if not check_password():
    st.stop()

# --- [보급로 최적화 캐싱 장치] ---
@st.cache_data(ttl=300)
def fetch_global_market():
    tickers = {"n": "^IXIC", "s": "^GSPC", "d": "^DJI", "t": "^TNX", "u": "USDKRW=X"}
    results = {}
    for k, tk in tickers.items():
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{tk}?interval=1d&range=1d"
            res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=3)
            meta = res.json()["chart"]["result"][0]["meta"]
            results[f"{k}_last"] = float(meta["regularMarketPrice"])
            results[f"{k}_prev"] = float(meta["chartPreviousClose"])
        except Exception:
            results[f"{k}_last"], results[f"{k}_prev"] = 0.0, 0.0
    return results

# --- [종목명 해독 통합 함수] ---
def get_stock_name(symbol, is_kr):
    if is_kr:
        clean_sym = str(symbol).strip().zfill(6)
        core_vault = {
            "005930": "삼성전자", "000660": "SK하이닉스", "033100": "제룡전기",
            "257720": "실리콘투", "058610": "에스피지", "010140": "삼성중공업",
            "068270": "셀트리온", "272210": "한화시스템", "101490": "에스앤에스텍",
            "051600": "한전KPS", "064350": "현대로템", "032300": "솔리드", "050890": "솔리드"
        }
        if clean_sym in core_vault:
            return core_vault[clean_sym]
        
        if not os.path.exists("krx_list.csv"):
            return f"국내종목 ({clean_sym})"
            
        try:
            try:
                with open("krx_list.csv", "r", encoding="utf-8") as f:
                    lines = f.readlines()
            except UnicodeDecodeError:
                with open("krx_list.csv", "r", encoding="cp949", errors="ignore") as f:
                    lines = f.readlines()
            
            for line in lines:
                parts = line.strip().split(',')
                if len(parts) >= 2:
                    c1 = parts[0].strip().replace('"', '')
                    c2 = parts[1].strip().replace('"', '')
                    if c1.zfill(6) == clean_sym: return c2
                    elif c2.zfill(6) == clean_sym: return c1
        except Exception:
            pass
        return f"국내종목 ({clean_sym})"
    else:
        us_vault = {
            "TSLA": "테슬라", "NVDA": "엔비디아", "AAPL": "애플", "MSFT": "마이크로소프트",
            "AMZN": "아마존", "GOOGL": "알파벳A", "META": "메타", "IONQ": "아이온큐",
            "CPNG": "쿠팡", "NFLX": "넷플릭스", "SKHY": "SK하이닉스", "INTC": "인텔",
            "BE": "블룸에너지", "RKLB": "로켓랩", "AVGO": "브로드컴", "LRCX": "램리서치",
        }
        tk = symbol.upper()
        if tk in us_vault: 
            return f"{us_vault[tk]} ({tk})"
        try:
            info_dict = yf.Ticker(tk).info
            kor_name = info_dict.get("longName", info_dict.get("shortName", tk))
            return f"{kor_name} ({tk})"
        except Exception:
            return tk

# 1. 스타일 및 화면 구성
st.markdown(
    """
    <style>
    .stApp { background-color: #ECEFF1; } 
    * { font-weight: bold !important; font-family: 'Nanum Gothic', sans-serif; color: #263238; }
    .vol-box { background-color: #E3F2FD; padding: 25px; border-radius: 15px; border: 4px solid #1E88E5; margin-bottom: 20px; }
    .vol-sub-text { font-size: 20px !important; color: #1565C0 !important; line-height: 1.6; background-color: #FFFFFF; padding: 12px; border-radius: 8px; border-left: 6px solid #1E88E5; }
    .signal-box { padding: 25px; border-radius: 15px; text-align: center; margin-bottom: 20px; box-shadow: 2px 2px 10px rgba(0,0,0,0.1); }
    .signal-box * { color: #FFFFFF !important; }
    .signal-text { font-size: 44px !important; font-weight: 900 !important; color: #FFFFFF !important; }
    .signal-subtext { font-size: 22px !important; color: #FFFFFF !important; line-height: 1.6; margin-top: 10px; }
    .trend-card { background-color: #FFFFFF; padding: 30px; border-radius: 20px; border: 5px solid #D32F2F; margin: 20px 0; }
    .trend-title { font-size: 32px !important; color: #D32F2F !important; border-bottom: 3px solid #FFEBEE; padding-bottom: 12px; margin-bottom: 20px; }
    .price-card { background-color: #FFFFFF; padding: 15px; border-radius: 12px; border: 2.5px solid #CFD8DC; text-align: center; box-shadow: 1px 1px 6px rgba(0,0,0,0.05); min-height: 175px; display: flex; flex-direction: column; justify-content: center; }
    .ind-box { background-color: #FFFFFF; padding: 22px; border-radius: 15px; border: 2.5px solid #90A4AE; min-height: 300px; margin-bottom: 18px; box-shadow: 2px 2px 8px rgba(0,0,0,0.05); }
    .ind-title { font-size: 24px !important; color: #1976D2 !important; border-bottom: 2px solid #EEEEEE; padding-bottom: 10px; margin-bottom: 15px; }
    .ind-diag { font-size: 19px !important; color: #333333 !important; line-height: 1.8; background-color: #FDFDFD; padding: 12px; border-radius: 10px; border-left: 8px solid #D32F2F; }
    .final-msg { color: #D32F2F !important; font-size: 24px !important; font-weight: 900 !important; line-height: 1.5 !important; }
    div[data-testid="stMetricDelta"],
    div[data-testid="stMetricDelta"] > div,
    div[data-testid="stMetricDelta"] * {
        background-color: transparent !important;
    }
    div.stButton > button {
        background: linear-gradient(90deg, #1A237E 0%, #283593 100%) !important;
        color: #FFFFFF !important;
        font-size: 16px !important;
        font-weight: bold !important;
        padding: 10px 15px !important;
        height: 46px !important;
        border-radius: 8px !important;
        border: 2px solid #FFEB3B !important;
        width: 100% !important;
        box-shadow: 0 3px 6px rgba(26, 35, 126, 0.3) !important;
        cursor: pointer !important;
        margin-top: 0px !important;
        transition: all 0.2s ease !important;
    }
    div.stButton > button:hover {
        background: linear-gradient(90deg, #283593 100%, #3F51B5 100%) !important;
        color: #FFEB3B !important;
        border-color: #FFFFFF !important;
    }
    div.stButton > button * {
        color: #FFFFFF !important;
        font-size: 16px !important;
    }
    div[data-testid="stTextInput"]:has(input[aria-label*="종목번호"]) > div,
    div[data-testid="stTextInput"]:has(input[aria-label*="종목번호"]) [data-baseweb="input"],
    input[aria-label*="종목번호"] {
        background-color: #D32F2F !important;
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        font-size: 26px !important;
        font-weight: 900 !important;
        border-radius: 8px !important;
    }
    div[data-testid="stExpander"],
    div[data-testid="stExpander"] details,
    div[data-testid="stExpander"] summary,
    div[data-testid="stExpander"] [data-testid="stExpanderDetails"] {
        background-color: #FFFFFF !important;
        color: #111827 !important;
    }
    div[data-testid="stExpander"] summary span,
    div[data-testid="stExpander"] summary p,
    div[data-testid="stExpander"] summary div,
    div[data-testid="stExpander"] summary svg {
        background-color: transparent !important;
        color: #111827 !important;
        fill: #111827 !important;
        -webkit-text-fill-color: #111827 !important;
        font-weight: 800 !important;
    }
    div[data-testid="stAlert"],
    div[data-testid="stAlert"] > div,
    div[data-baseweb="notification"] {
        background-color: #E3F2FD !important;
        color: #0D47A1 !important;
        border: 2px solid #1976D2 !important;
    }
    div[data-testid="stAlert"] p,
    div[data-testid="stAlert"] span,
    div[data-testid="stAlert"] div,
    div[data-baseweb="notification"] p,
    div[data-baseweb="notification"] span,
    div[data-baseweb="notification"] div {
        background-color: transparent !important;
        color: #0D47A1 !important;
        -webkit-text-fill-color: #0D47A1 !important;
        font-weight: 700 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

def display_global_risk():
    st.markdown("### 🌍 글로벌 5대 지수 및 환율·국채 종합 전황")
    try:
        data = fetch_global_market()
        n_chg = (data["n_last"] / data["n_prev"] - 1) * 100
        s_chg = (data["s_last"] / data["s_prev"] - 1) * 100
        d_chg = (data["d_last"] / data["d_prev"] - 1) * 100
        tnx_val, tnx_chg = data["t_last"], (data["t_last"] / data["t_prev"] - 1) * 100
        u_val, u_chg = data["u_last"], (data["u_last"] / data["u_prev"] - 1) * 100

        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("나스닥 (NASDAQ)", f"{data['n_last']:,.2f}", f"{n_chg:+.2f}%")
        c2.metric("S&P 500 (SPX)", f"{data['s_last']:,.2f}", f"{s_chg:+.2f}%")
        c3.metric("다우존스 (DJI)", f"{data['d_last']:,.2f}", f"{d_chg:+.2f}%")
        c4.metric("미 국채 10년 (TNX)", f"{tnx_val:.3f}%", f"{tnx_chg:+.2f}%")
        c5.metric("원/달러 환율", f"{u_val:,.2f}원", f"{u_chg:+.2f}%")

        avg_us_chg = (n_chg + s_chg + d_chg) / 3
        pos_cnt = sum([n_chg > 0, s_chg > 0, d_chg > 0])
        neg_cnt = sum([n_chg < 0, s_chg < 0, d_chg < 0])

        if pos_cnt == 3: market_mood = "미 3대 지수 동반 훈풍 속 안도 랠리!" if avg_us_chg >= 1.0 else "미 3대 지수 일제히 상승 마감!"
        elif neg_cnt == 3: market_mood = "미 3대 지수 동반 급락으로 투심 냉각!" if avg_us_chg <= -1.0 else "미 3대 지수 일제히 하락 (전면 약세 국면)!"
        else: market_mood = "미 3대 지수 혼조세 속 숨고르기 진행!"

        macro_alerts = []
        if tnx_val >= 5.0: 
            macro_alerts.append(f"🚨 [초고금리 발작] 국채 금리 {tnx_val:.3f}%! 5% 재돌파 초위험 구간!")
        elif tnx_val >= 4.5:
            if tnx_chg < 0:
                macro_alerts.append(f"⛅ [고금리 진정] 국채 금리 {tnx_val:.3f}%. 4.5% 이상 고금리나 전일 대비 하락하며 한숨 돌림")
            else:
                macro_alerts.append(f"⚠️ [고금리 경계] 국채 금리 {tnx_val:.3f}%. 4.5% 이상 유지되며 상방 압력 지속!")
        elif tnx_val <= 3.8: 
            macro_alerts.append(f"🌱 [금리 안정] 국채 금리 {tnx_val:.3f}% 안정권 진입")

        if u_val >= 1450: macro_alerts.append(f"🚨 [환율 격랑] 원/달러 {u_val:,.2f}원! 초위험 고환율 비상!")
        elif u_val >= 1400: macro_alerts.append(f"⚠️ [환율 경계] 원/달러 {u_val:,.2f}원 1,400원대 고착화 압박!")
        elif u_val >= 1380: macro_alerts.append(f"⚡ [환율 분기점] 원/달러 {u_val:,.2f}원! 외인 눈치보기")
        elif u_val <= 1330: macro_alerts.append(f"💵 [환율 우호] 원/달러 {u_val:,.2f}원 하향 안정세")

        if u_chg > 0.3: macro_alerts.append(f"📈 오늘 환율 {u_chg:+.2f}% 치솟는 중!")
        elif u_chg < -0.3: macro_alerts.append(f"📉 오늘 환율 {u_chg:+.2f}% 진정세")

        if tnx_val >= 5.0 and u_val >= 1400: 
            strategy = "초고금리와 고환율 동반 발작으로 외인 수급 이탈 우려가 큽니다. 추격매수를 멈추고 철저히 관망하시게."
        elif tnx_val >= 5.0:
            strategy = f"환율({u_val:,.2f}원)은 안정권이나 미 국채 금리({tnx_val:.3f}%) 초고금리 발작으로 기술주 하방 압력이 큽니다. 추격매수를 멈추고 철저히 관망하시게."
        elif u_val >= 1400:
            strategy = f"고환율({u_val:,.2f}원) 압박으로 외인 수급 이탈 우려가 큽니다. 추격매수를 멈추고 보수적으로 관망하시게."
        elif tnx_val >= 4.5 or u_val >= 1380: 
            if tnx_chg < 0:
                strategy = "매크로 고점(금리 4.5%↑)이나 단기 하락 진정세가 나타나고 있소. 5일선 지지 확인 후 선별적으로 타진하시게."
            else:
                strategy = "매크로 상단 저항(고금리 4.5%↑)이 여전히 강하니 방어선 위주로 보수적 대응하시게."
        elif avg_us_chg > 0.5 and tnx_val < 4.2 and u_val < 1350: 
            strategy = "매크로 환경이 우호적이니 거래량 실린 정석 눌림목 주도주 위주로 적극 공략하시게."
        else: 
            strategy = "장 초반 뇌동매매를 삼가고 지표 동조와 5일선 안착 여부를 확인하며 기민하게 대응하시게."

        macro_text = " | ".join(macro_alerts) if macro_alerts else "매크로 특이 동향 없음"
        st.markdown(
            f"<div style='background-color: #FFFFFF; padding: 20px; border-radius: 12px; border: 2.5px solid #CFD8DC; color: #263238; margin-bottom: 20px;'>"
            f"<div style='font-size: 20px; margin-bottom: 10px;'><b>🧐 이수 할배의 글로벌 판독:</b> <span style='color: #D32F2F; font-weight: bold;'>{market_mood}</span></div>"
            f"<div style='font-size: 18px; line-height: 1.8;'>• {macro_text}<br>• 💡 <b>[대응 전략]</b> {strategy}</div>"
            f"</div>",
            unsafe_allow_html=True
        )
    except Exception:
        st.error("⚠️ 글로벌 데이터 호출 불가")

st.title("🧐 이수할아버지의 냉정 진단기")
display_global_risk()

# 국장 43종목 정제 리스트
CLEAN_WATCHLIST_41 = [
    ("반도체·소부장", "005930", "삼성전자"),
    ("반도체·소부장", "000660", "SK하이닉스"),
    ("반도체·소부장", "042700", "한미반도체"),
    ("반도체·소부장", "030520", "원익IPS"),
    ("반도체·소부장", "039030", "이오테크닉스"),
    ("반도체·소부장", "005290", "동진쎄미켐"),
    ("반도체·소부장", "101490", "에스앤에스텍"),
    ("반도체·소부장", "441800", "에이직랜드"),
    ("바이오·헬스케어", "196170", "알테오젠"),
    ("바이오·헬스케어", "207940", "삼성바이오로직스"),
    ("바이오·헬스케어", "068270", "셀트리온"),
    ("바이오·헬스케어", "141080", "리가켐바이오"),
    ("바이오·헬스케어", "000100", "유한양행"),
    ("전력·에너지·원전", "010120", "LS ELECTRIC"),
    ("전력·에너지·원전", "298040", "효성중공업"),
    ("전력·에너지·원전", "034020", "두산에너빌리티"),
    ("전력·에너지·원전", "033100", "제룡전기"),
    ("방산·조선·중공업", "012450", "한화에어로스페이스"),
    ("방산·조선·중공업", "272210", "한화시스템"),
    ("방산·조선·중공업", "047810", "한국항공우주"),
    ("방산·조선·중공업", "079550", "LIG넥스원"),
    ("방산·조선·중공업", "064350", "현대로템"),
    ("방산·조선·중공업", "042660", "한화오션"),
    ("방산·조선·중공업", "329180", "HD현대중공업"),
    ("2차전지", "006400", "삼성SDI"),
    ("2차전지", "051910", "LG화학"),
    ("2차전지", "003670", "포스코퓨처엠"),
    ("2차전지", "247540", "에코프로비엠"),
    ("자동차·로봇", "005380", "현대차"),
    ("자동차·로봇", "000270", "기아"),
    ("자동차·로봇", "012330", "현대모비스"),
    ("자동차·로봇", "058610", "에스피지"),
    ("자동차·로봇", "277810", "레인보우로보틱스"),
    ("뷰티·식품·금융", "161890", "한국콜마"),
    ("뷰티·식품·금융", "192820", "코스맥스"),
    ("뷰티·식품·금융", "078520", "에이이블씨엔씨"),
    ("뷰티·식품·금융", "257720", "실리콘투"),
    ("뷰티·식품·금융", "003230", "삼양식품"),
    ("뷰티·식품·금융", "105560", "KB금융"),
    ("뷰티·식품·금융", "055550", "신한지주"),
    ("보안", "053800", "안랩"),
    ("보안", "263860", "지니언스"),
    ("보안", "456010", "아이씨티케이"),
]
US_WATCHLIST_19 = [
    ("AI·빅테크", "NVDA", "엔비디아"),
    ("AI·빅테크", "GOOGL", "알파벳"),
    ("AI·빅테크", "META", "메타"),
    ("AI·빅테크", "AVGO", "브로드컴"),
    ("AI·빅테크", "NFLX", "넷플릭스"),
    ("AI·빅테크", "MSFT", "마이크로소프트"),
    ("반도체·양자·우주", "LRCX", "램리서치"),
    ("반도체·양자·우주", "INTC", "인텔"),
    ("반도체·양자·우주", "IONQ", "아이온큐"),
    ("반도체·양자·우주", "RKLB", "로켓 랩"),
    ("반도체·양자·우주", "MU", "마이크론"),
    ("반도체·양자·우주", "AMD", "AMD"),
    ("소비재·플랫폼", "COST", "코스트코"),
    ("소비재·플랫폼", "WMT", "월마트"),
    ("소비재·플랫폼", "SBUX", "스타벅스"),
    ("소비재·플랫폼", "NKE", "나이키"),
    ("바이오·헬스케어", "LLY", "일라이 릴리"),
    ("바이오·헬스케어", "UNH", "유나이티드헬스"),
    ("바이오·헬스케어", "AMGN", "암젠"),
]

# ==============================================================================
# ★ [단일 심장] 스캐너 & 하단 정밀진단기 100% 공통 데이터·지표·신호등 판독 엔진
# ==============================================================================
def _to_price_safe(value):
    if value is None:
        return 0.0
    text_value = str(value).strip().replace(",", "").replace("원", "")
    if text_value in ("", "-", "--", "None", "null"):
        return 0.0
    try:
        number = float(text_value)
        return number if pd.notna(number) and number > 0 else 0.0
    except (TypeError, ValueError):
        return 0.0

def _evaluate_signal_engine(
    symbol: str,
    manual_open: float = 0.0,
    manual_prev_price_str: str = "",
    manual_pre_price_str: str = "",
    user_avg_price: float = 0.0,
    user_last_1st_price: float = 0.0,
    manual_ask: float = 0.0,
    manual_bid: float = 0.0,
    lookback_days_fetch: int = 500,
):
    """상단 일괄 스캐너와 하단 본체 정밀진단기가 100% 동일한 잣대로 신호등을 산출하는 공통 엔진"""
    is_kr = symbol.isdigit()
    kst_tz = ZoneInfo("Asia/Seoul")
    ny_tz = ZoneInfo("America/New_York")
    now_local = datetime.now(kst_tz) if is_kr else datetime.now(ny_tz)

    try:
        start_date = datetime.now() - timedelta(days=lookback_days_fetch)
    except Exception:
        start_date = datetime.now(ZoneInfo("UTC")) - timedelta(days=lookback_days_fetch)
    start_dt_str = start_date.strftime("%Y-%m-%d")

    df = pd.DataFrame()
    auto_p, v_curr = 0.0, 0.0
    us_prev_p = None
    real_kr_open, real_kr_high, real_kr_low = 0.0, 0.0, 0.0
    _naver_quote_values = {"auto_p": 0.0, "v_curr": 0.0, "open": 0.0, "high": 0.0, "low": 0.0, "prev_p": 0.0}

    if is_kr:
        currency, fmt_p = "원", ",.0f"
        clean_symbol = symbol.zfill(6)
        try:
            df = fdr.DataReader(clean_symbol, start=start_dt_str)
        except Exception:
            pass

        if df is None or df.empty:
            try:
                df = yf.Ticker(f"{clean_symbol}.KS").history(start=start_dt_str)
                if df is None or df.empty:
                    df = yf.Ticker(f"{clean_symbol}.KQ").history(start=start_dt_str)
            except Exception:
                df = pd.DataFrame()

        def _apply_naver_quote(quote):
            _krx_close = _to_price_safe(quote.get("closePrice", quote.get("nv")))
            _krx_open = _to_price_safe(quote.get("openPrice", quote.get("ov")))
            _krx_high = _to_price_safe(quote.get("highPrice", quote.get("hv")))
            _krx_low = _to_price_safe(quote.get("lowPrice", quote.get("lv")))
            _volume = _to_price_safe(quote.get("accumulatedTradingVolume", quote.get("aq")))

            _prev_close = _to_price_safe(quote.get("previousClosePrice", quote.get("basePrice", quote.get("sv"))))
            if _prev_close <= 0 and _krx_close > 0:
                _raw_cmp = str(quote.get("compareToPreviousClosePrice", quote.get("cv", ""))).replace(",", "").replace("원", "").strip()
                _risefall = quote.get("compareToPreviousPrice", {})
                if not isinstance(_risefall, dict):
                    _risefall = {}
                _rf_code = str(_risefall.get("code", quote.get("rf", ""))).strip()
                _rf_name = str(_risefall.get("name", "")).upper()
                try:
                    _cmp_signed = float(_raw_cmp) if _raw_cmp not in ("", "-", "None", "null") else 0.0
                except ValueError:
                    _cmp_signed = 0.0
                _cmp_abs = abs(_cmp_signed)
                if _cmp_abs > 0:
                    if _cmp_signed < 0 or _rf_code in ["4", "5"] or "DOWN" in _rf_name or "FALL" in _rf_name or "하락" in _rf_name or "하한" in _rf_name:
                        _prev_close = _krx_close + _cmp_abs
                    elif _rf_code in ["1", "2"] or "UP" in _rf_name or "RISE" in _rf_name or "상승" in _rf_name or "상한" in _rf_name or _cmp_signed > 0:
                        _prev_close = _krx_close - _cmp_abs
                elif _rf_code == "3" or "FLAT" in _rf_name or "보합" in _rf_name:
                    _prev_close = _krx_close

            _price, _open, _high, _low = _krx_close, _krx_open, _krx_high, _krx_low

            _over_info = quote.get("overMarketPriceInfo")
            if isinstance(_over_info, dict):
                _over_p = _to_price_safe(_over_info.get("overPrice", _over_info.get("closePrice")))
                _over_open = _to_price_safe(_over_info.get("openPrice"))
                _over_high = _to_price_safe(_over_info.get("highPrice"))
                _over_low = _to_price_safe(_over_info.get("lowPrice"))
                _over_vol = _to_price_safe(_over_info.get("accumulatedTradingVolume"))

                if _prev_close <= 0 and _over_p > 0:
                    _over_cmp_raw = str(_over_info.get("compareToPreviousClosePrice", "")).replace(",", "").strip()
                    _over_rf = _over_info.get("compareToPreviousPrice", {})
                    _over_rf_code = str(_over_rf.get("code", "")).strip() if isinstance(_over_rf, dict) else ""
                    try:
                        _over_cmp_val = abs(float(_over_cmp_raw))
                    except ValueError:
                        _over_cmp_val = 0.0
                    if _over_cmp_val > 0:
                        if "-" in _over_cmp_raw or _over_rf_code in ["4", "5"]:
                            _prev_close = _over_p + _over_cmp_val
                        else:
                            _prev_close = _over_p - _over_cmp_val

                if _over_open > 0:
                    _open = _over_open
                is_after_kr_regular = (now_local.hour > 15) or (now_local.hour == 15 and now_local.minute >= 30)
                if _over_p > 0 and (_krx_open <= 0 or is_after_kr_regular):
                    _price = _over_p
                if _over_high > 0:
                    _high = max(_high, _over_high) if _high > 0 else _over_high
                if _over_low > 0:
                    _low = min(_low, _over_low) if _low > 0 else _over_low
                if _over_vol > 0:
                    _volume = _over_vol if _krx_open <= 0 else (_volume + _over_vol)

            if _price <= 0:
                return False
            if _open <= 0:
                _open = _price
            _high = max(_high, _open, _price) if _high > 0 else max(_open, _price)
            _low = min(_low, _open, _price) if _low > 0 else min(_open, _price)

            _naver_quote_values["auto_p"] = _price
            _naver_quote_values["open"] = _open
            _naver_quote_values["high"] = _high
            _naver_quote_values["low"] = _low
            if _prev_close > 0:
                _naver_quote_values["prev_p"] = _prev_close
            if _volume > 0:
                _naver_quote_values["v_curr"] = _volume
            return True

        kr_fetched = False
        try:
            res = requests.get(
                f"https://polling.finance.naver.com/api/realtime/domestic/stock/{clean_symbol}",
                headers={"User-Agent": "Mozilla/5.0", "Referer": "https://finance.naver.com/", "Accept": "application/json, text/plain, */*"},
                timeout=4,
            )
            if res.ok:
                quotes = res.json().get("datas", [])
                if quotes and isinstance(quotes[0], dict):
                    kr_fetched = _apply_naver_quote(quotes[0])
        except Exception:
            pass

        if not kr_fetched:
            try:
                res = requests.get(
                    f"https://m.stock.naver.com/api/stock/{clean_symbol}/basic",
                    headers={"User-Agent": "Mozilla/5.0", "Referer": "https://m.stock.naver.com/"},
                    timeout=4,
                )
                if res.ok and isinstance(res.json(), dict):
                    kr_fetched = _apply_naver_quote(res.json())
            except Exception:
                pass

        auto_p = _naver_quote_values["auto_p"]
        v_curr = _naver_quote_values["v_curr"]
        real_kr_open = _naver_quote_values["open"]
        real_kr_high = _naver_quote_values["high"]
        real_kr_low = _naver_quote_values["low"]

        if not kr_fetched and df is not None and not df.empty:
            auto_p = _to_price_safe(df["Close"].iloc[-1])
            v_curr = _to_price_safe(df["Volume"].iloc[-1])

        if df is not None and not df.empty and kr_fetched:
            _avg_v = float(df["Volume"].iloc[-6:-1].mean()) if len(df) >= 6 else float(df["Volume"].mean())
            if _avg_v > 0 and v_curr > _avg_v * 50:
                v_curr = float(df["Volume"].iloc[-1])
    else:
        currency, fmt_p = "$", ",.2f"
        tk_upper = symbol.upper()
        ticker = yf.Ticker(tk_upper)
        try:
            df = ticker.history(start=start_dt_str)
        except Exception:
            df = ticker.history(period="1y")

        try:
            fast_inf = ticker.fast_info
            auto_p = getattr(fast_inf, "last_price", 0.0)
            v_curr = getattr(fast_inf, "last_volume", 0.0)
            us_prev_p = getattr(fast_inf, "previous_close", None)
        except Exception:
            auto_p, v_curr, us_prev_p = 0.0, 0.0, None

        if auto_p == 0.0 or pd.isna(auto_p):
            try:
                inf_dict = ticker.info
                auto_p = inf_dict.get("regularMarketPrice", inf_dict.get("currentPrice", 0.0))
                if (auto_p == 0.0 or pd.isna(auto_p)) and df is not None and not df.empty:
                    auto_p = float(df["Close"].iloc[-1])
            except Exception:
                if df is not None and not df.empty:
                    auto_p = float(df["Close"].iloc[-1])

        if (v_curr == 0.0 or pd.isna(v_curr)) and df is not None and not df.empty:
            v_curr = float(df["Volume"].iloc[-1])

        if df is not None and not df.empty:
            _us_avg_v = float(df["Volume"].iloc[-6:-1].mean()) if len(df) >= 6 else float(df["Volume"].mean())
            if _us_avg_v > 0 and v_curr > _us_avg_v * 50:
                v_curr = float(df["Volume"].iloc[-1])

    multiplier = 1000.0 if is_kr else 1.0
    if manual_ask > 0 and manual_bid > 0:
        calc_ratio = round(manual_ask / manual_bid, 2)
        ob_data = {"ask": manual_ask * multiplier, "bid": manual_bid * multiplier, "ratio": calc_ratio, "ok": True, "msg": "HTS 직접입력"}
    elif manual_ask > 0 or manual_bid > 0:
        ob_data = {"ask": manual_ask * multiplier, "bid": manual_bid * multiplier, "ratio": None, "ok": False, "msg": "HTS 매도·매수잔량을 모두 입력해야 분석 가능"}
    else:
        ob_data = {"ask": 0.0, "bid": 0.0, "ratio": None, "ok": False, "msg": "실시간 호가 API 미연결"}

    override_pre_p = 0.0
    auto_us_open, auto_us_high, auto_us_low = 0.0, 0.0, 0.0
    is_pre_market_mode = False
    us_session_label = "장외/주간거래"

    if not is_kr:
        if manual_pre_price_str:
            try:
                override_pre_p = float(manual_pre_price_str.replace(",", "").replace("$", ""))
                if override_pre_p > 0:
                    is_pre_market_mode = True
            except ValueError:
                pass
        try:
            _tk = yf.Ticker(symbol.upper())
            _yf_df = _tk.history(period="1d", interval="1m", prepost=True)
            if _yf_df is not None and not _yf_df.empty:
                _ny_min = now_local.hour * 60 + now_local.minute
                is_us_regular = (570 <= _ny_min < 960) and (now_local.weekday() < 5)
                if now_local.weekday() >= 5:
                    us_session_label = "주말 휴장"
                elif is_us_regular:
                    us_session_label = "정규장"
                elif 240 <= _ny_min < 570:
                    us_session_label = "프리마켓"
                elif 960 <= _ny_min < 1200:
                    us_session_label = "애프터마켓"
                else:
                    us_session_label = "주간거래(데이마켓)"
                if not is_pre_market_mode and not is_us_regular:
                    _auto_pre_p = float(_yf_df["Close"].iloc[-1])
                    if _auto_pre_p > 0:
                        override_pre_p = _auto_pre_p
                        is_pre_market_mode = True
                _reg_open = float(_tk.fast_info.get("open", 0.0) or 0.0)
                auto_us_open = _reg_open if _reg_open > 0 else float(_yf_df["Open"].iloc[0])
                auto_us_high = float(_yf_df["High"].max())
                auto_us_low = float(_yf_df["Low"].min())
        except Exception:
            pass

    p = override_pre_p if is_pre_market_mode else auto_p

    if df is None or df.empty:
        return {"status": "EMPTY", "is_kr": is_kr}

    df = df.ffill().dropna()
    if len(df) < 20:
        return {"status": "SHORT_DATA", "is_kr": is_kr, "df": df}

    if is_kr:
        df.index = pd.to_datetime(df.index).date
        today_date = now_local.date()
    else:
        df.index = pd.to_datetime(df.index).tz_localize(None).date if getattr(pd.to_datetime(df.index), 'tz', None) is not None else pd.to_datetime(df.index).date
        today_date = pd.Timestamp.now(tz="America/New_York").date()

    override_prev_p = 0.0
    if manual_prev_price_str:
        try:
            override_prev_p = float(manual_prev_price_str.replace(",", "").replace("원", "").replace("$", ""))
        except ValueError:
            pass

    df_sorted = df.sort_index()
    last_df_date = df_sorted.index[-1]
    is_active_weekday = (now_local.weekday() < 5) and (now_local.hour >= 8)

    if today_date in df_sorted.index:
        target_candle_date = today_date
        df_past = df_sorted.drop(today_date, errors="ignore")
    elif not is_active_weekday and not is_pre_market_mode:
        target_candle_date = last_df_date
        df_past = df_sorted.iloc[:-1]
    else:
        target_candle_date = today_date
        df_past = df_sorted

    naver_prev_p = _naver_quote_values.get("prev_p", 0.0) if is_kr else 0.0
    calc_prev_p = naver_prev_p if naver_prev_p > 0 else (float(df_past["Close"].iloc[-1]) if len(df_past) >= 1 else (float(us_prev_p) if (not is_kr and us_prev_p and us_prev_p > 0) else p))
    prev_p = override_prev_p if override_prev_p > 0 else calc_prev_p

    existing_open = float(df.loc[target_candle_date, "Open"]) if (target_candle_date in df.index and pd.notna(df.loc[target_candle_date, "Open"])) else 0.0
    us_auto_open_val = existing_open if existing_open > 0 else auto_us_open

    if not is_kr and is_pre_market_mode and manual_open <= 0:
        actual_open = prev_p
    else:
        actual_open = manual_open if manual_open > 0 else (real_kr_open if (is_kr and real_kr_open > 0) else (us_auto_open_val if (not is_kr and us_auto_open_val > 0) else (existing_open if existing_open > 0 else prev_p)))

    rt_high = real_kr_high if is_kr else auto_us_high
    rt_low = real_kr_low if is_kr else auto_us_low

    if target_candle_date in df.index:
        df.loc[target_candle_date, "Close"] = p
        df.loc[target_candle_date, "Volume"] = v_curr if v_curr > 0 else df.loc[target_candle_date, "Volume"]
        df.loc[target_candle_date, "Open"] = actual_open
        c_high = df.loc[target_candle_date, "High"]
        c_low = df.loc[target_candle_date, "Low"]
        df.loc[target_candle_date, "High"] = max(c_high if pd.notna(c_high) else p, actual_open, p, rt_high)
        safe_lows = [val for val in [c_low, rt_low] if pd.notna(val) and val > 0]
        df.loc[target_candle_date, "Low"] = min(min(safe_lows), actual_open, p) if safe_lows else min(actual_open, p)
    else:
        df_high = max(rt_high, actual_open, p)
        safe_lows = [val for val in [rt_low] if pd.notna(val) and val > 0]
        df_low = min(min(safe_lows), actual_open, p) if safe_lows else min(actual_open, p)
        new_row = pd.DataFrame({"Open": [actual_open], "High": [df_high], "Low": [df_low], "Close": [p], "Volume": [v_curr]}, index=[target_candle_date])
        df = pd.concat([df, new_row])

    v_avg5 = float(df["Volume"].iloc[-6:-1].mean()) if len(df) >= 6 else float(df["Volume"].mean())
    v_ratio = (v_curr / v_avg5) * 100 if v_avg5 > 0 else 0
    p_diff = p - prev_p
    p_chg = (p_diff / prev_p) * 100 if prev_p > 0 else 0

    if is_kr:
        m_start = now_local.replace(hour=8, minute=0, second=0, microsecond=0)
        m_end = now_local.replace(hour=20, minute=0, second=0, microsecond=0)
        total_minutes = 720
        reg_start = now_local.replace(hour=9, minute=0, second=0, microsecond=0)
        reg_end = now_local.replace(hour=15, minute=30, second=0, microsecond=0)
    else:
        m_start = now_local.replace(hour=9, minute=30, second=0, microsecond=0)
        m_end = now_local.replace(hour=16, minute=0, second=0, microsecond=0)
        total_minutes = 390
        reg_start, reg_end = m_start, m_end

    is_weekday_now = now_local.weekday() < 5
    if is_weekday_now and reg_start <= now_local <= reg_end:
        reg_elapsed_min = (now_local - reg_start).seconds / 60.0
        reg_remain_min = (reg_end - now_local).seconds / 60.0
    else:
        reg_elapsed_min, reg_remain_min = -1.0, -1.0

    is_early_vol_zone = (0.0 <= reg_elapsed_min <= 60.0)
    is_early_wick_zone = (0.0 <= reg_elapsed_min <= 90.0)
    is_late_wick_confirmed = (0.0 <= reg_remain_min <= 90.0) or (not is_weekday_now) or (now_local > reg_end)

    if m_start <= now_local <= m_end and is_weekday_now:
        elapsed = max(10, (now_local - m_start).seconds / 60)
        adj_elapsed = (elapsed * 1.8) if is_early_vol_zone else elapsed
        vol_strength = min(1000, v_ratio / (adj_elapsed / total_minutes))
    else:
        vol_strength = v_ratio

    is_vol_explosion = (vol_strength >= 300) and (v_ratio >= 60.0)

    today_open = float(str(df["Open"].iloc[-1]).replace(',', ''))
    today_high = float(str(df["High"].iloc[-1]).replace(',', ''))
    today_low = float(str(df["Low"].iloc[-1]).replace(',', ''))
    p = float(str(df["Close"].iloc[-1]).replace(',', ''))

    is_down_trend_v = (p < prev_p) and (p_chg < 0)
    day_candle_range = max(0.01, today_high - today_low)
    is_api_delayed = (p > today_high * 1.005) or (p < today_low * 0.995) or (today_high == today_low)

    upper_tail_len = max(0.0, today_high - max(today_open, p))
    lower_tail_len = max(0.0, min(today_open, p) - today_low)
    body_len = abs(p - today_open)
    upper_tail_pct_of_range = (upper_tail_len / day_candle_range) * 100.0 if day_candle_range > 0 else 0.0

    cur_open_price = prev_p if (is_pre_market_mode and manual_open <= 0) else today_open
    if p > cur_open_price:
        candle_color_txt, is_candle_bullish, is_candle_bearish = "빨간색 양봉", True, False
    elif p < cur_open_price:
        candle_color_txt, is_candle_bullish, is_candle_bearish = "파란색 음봉", False, True
    else:
        candle_color_txt = "빨간색 양봉" if p_chg >= 0 else "파란색 음봉"
        is_candle_bullish = (p_chg >= 0)
        is_candle_bearish = (p_chg < 0)

    is_doji_candle = ((body_len <= day_candle_range * 0.05) or (body_len <= cur_open_price * 0.002)) if day_candle_range > 0 else (body_len == 0)
    strict_doji_check = is_doji_candle
    if strict_doji_check:
        is_candle_bullish, is_candle_bearish, candle_color_txt = False, False, "십자형 도지(Doji)"

    if is_pre_market_mode or is_api_delayed:
        is_long_upper_tail, has_upper_tail_resist = False, False
        is_defended, is_candle_unknown, is_strong_bull_body = is_candle_bullish, True, False
    else:
        if strict_doji_check:
            is_long_upper_tail, has_upper_tail_resist = False, False
        else:
            is_long_upper_tail = (upper_tail_len > lower_tail_len) and ((upper_tail_len > body_len) or (upper_tail_len >= day_candle_range * 0.35 and upper_tail_len >= body_len * 0.7))
            has_upper_tail_resist = (upper_tail_len >= day_candle_range * 0.15) or (body_len > 0 and upper_tail_len >= body_len * 0.25) or (today_high > 0 and ((today_high - max(today_open, p)) / today_high) >= 0.008)
        is_tail_defended = (lower_tail_len > upper_tail_len) and (lower_tail_len >= day_candle_range * 0.25) and (not (is_candle_bearish and p_chg < 0 and lower_tail_len < body_len))
        is_strong_bull_body = is_candle_bullish and ((p_chg >= 1.0) or (body_len >= upper_tail_len))
        is_defended = ((p_chg > 0 or is_candle_bullish) and not is_long_upper_tail) or is_tail_defended or is_strong_bull_body
        is_candle_unknown = False

    is_pure_bullish_candle = p >= today_open
    is_bottom_lower_tail = ((lower_tail_len >= day_candle_range * 0.35) or (lower_tail_len >= body_len * 1.0)) and (p_chg >= -1.5)
    is_extreme_lower_tail = (day_candle_range > 0) and (lower_tail_len >= day_candle_range * 0.65) and ((day_candle_range - body_len - lower_tail_len) <= day_candle_range * 0.10) and (lower_tail_len >= body_len * 2.5) and (p_chg >= -1.5)
    is_valid_bottom_candle = (is_pure_bullish_candle or is_bottom_lower_tail) and (not is_down_trend_v)
    is_massive_dump = (vol_strength >= 150 and p_chg <= -2.5) or (vol_strength >= 80 and p_chg <= -4.5)

    # 보조지표 (RSI 14/9, Williams %R 14/6, MACD, Bollinger 20/2)
    delta = df["Close"].diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rsi_series = 100 - (100 / (1 + (gain / (loss + 1e-10))))
    rsi_sig_series = rsi_series.rolling(9).mean()
    rsi_val, rsi_prev = float(rsi_series.iloc[-1]), float(rsi_series.iloc[-2])
    rsi_sig_val, rsi_sig_prev = float(rsi_sig_series.iloc[-1]), float(rsi_sig_series.iloc[-2])

    h14, l14 = df["High"].rolling(14).max(), df["Low"].rolling(14).min()
    will_series = (h14 - df["Close"]) / (h14 - l14 + 1e-10) * -100
    will_sig_series = will_series.rolling(6).mean()
    will_val, will_prev = float(will_series.iloc[-1]), float(will_series.iloc[-2])
    will_sig_val, will_sig_prev = float(will_sig_series.iloc[-1]), float(will_sig_series.iloc[-2])

    macd = df["Close"].ewm(span=12).mean() - df["Close"].ewm(span=26).mean()
    sig_line = macd.ewm(span=9).mean()
    m_l, s_l, m_p, s_p = float(macd.iloc[-1]), float(sig_line.iloc[-1]), float(macd.iloc[-2]), float(sig_line.iloc[-2])
    curr_diff, prev_diff = m_l - s_l, m_p - s_p
    is_macd_bullish = m_l > s_l
    is_macd_accelerating = is_macd_bullish and (curr_diff >= prev_diff)
    is_macd_decelerating = is_macd_bullish and (curr_diff < prev_diff)
    is_macd_recovering = (not is_macd_bullish) and (curr_diff > prev_diff)
    is_macd_reverse_deepening = (not is_macd_bullish) and (curr_diff <= prev_diff)

    df["MA5"] = df["Close"].rolling(5).mean()
    df["MA20"] = df["Close"].rolling(20).mean()
    df["MA60"] = df["Close"].rolling(60).mean()
    df["MA120"] = df["Close"].rolling(120).mean()
    df["Std"] = df["Close"].rolling(20).std()

    mid_line = float(df["MA20"].iloc[-1]) if pd.notna(df["MA20"].iloc[-1]) else p
    std_val = float(df["Std"].iloc[-1]) if pd.notna(df["Std"].iloc[-1]) else 0.0
    up_b = mid_line + (std_val * 2)
    low_b = mid_line - (std_val * 2)

    if len(df) >= 2 and pd.notna(df["MA20"].iloc[-2]) and pd.notna(df["Std"].iloc[-2]):
        prev_mid_line = float(df["MA20"].iloc[-2])
        prev_std_val = float(df["Std"].iloc[-2])
        prev_up_b = prev_mid_line + (prev_std_val * 2)
        prev_low_b = prev_mid_line - (prev_std_val * 2)
        prev_bandwidth = ((prev_up_b - prev_low_b) / prev_mid_line) * 100 if prev_mid_line > 0 else 0
    else:
        prev_up_b, prev_bandwidth = up_b, 0

    bandwidth = (((up_b - low_b) / mid_line) * 100 if mid_line > 0 else 0)
    is_band_expanding = (up_b > prev_up_b) and (bandwidth >= prev_bandwidth)
    bb_range = up_b - low_b
    bb_pct_b = ((p - low_b) / bb_range) * 100.0 if bb_range > 0 else 50.0

    if strict_doji_check:
        _c_short = "도지"
    elif is_candle_bullish:
        _c_short = "윗꼬리양봉" if has_upper_tail_resist else "양봉"
    else:
        _c_short = "극한아래꼬리음봉" if is_extreme_lower_tail else ("윗꼬리음봉" if has_upper_tail_resist else "음봉")

    ma5_val = float(df["MA5"].iloc[-1]) if (len(df) >= 5 and pd.notna(df["MA5"].iloc[-1])) else p
    ma60_val = float(df["MA60"].iloc[-1]) if (len(df) >= 60 and pd.notna(df["MA60"].iloc[-1])) else mid_line
    ma120_val = float(df["MA120"].iloc[-1]) if (len(df) >= 120 and pd.notna(df["MA120"].iloc[-1])) else ma60_val

    def get_ma_slope_arrow(series, lookback=5, flat_pct=0.003):
        if len(series) <= lookback or pd.isna(series.iloc[-1]) or pd.isna(series.iloc[-1 - lookback]):
            return "→"
        prev_val = series.iloc[-1 - lookback]
        curr_val = series.iloc[-1]
        if prev_val == 0:
            return "→"
        diff_pct = (curr_val - prev_val) / prev_val
        if diff_pct >= flat_pct:
            return "↗"
        elif diff_pct <= -flat_pct:
            return "↘"
        return "→"

    _ma20_s = df["Close"].rolling(20).mean()
    arrow_5 = get_ma_slope_arrow(df["MA5"], lookback=3, flat_pct=0.005)
    arrow_20 = get_ma_slope_arrow(_ma20_s, lookback=5, flat_pct=0.003)
    arrow_60 = get_ma_slope_arrow(df["MA60"], lookback=5, flat_pct=0.002)
    arrow_120 = get_ma_slope_arrow(df["MA120"], lookback=5, flat_pct=0.002)

    ma20_fail_days = 0
    for idx in range(len(df) - 2, -1, -1):
        c_val = df["Close"].iloc[idx]
        m_val = _ma20_s.iloc[idx]
        if pd.isna(m_val):
            break
        if c_val < m_val * 1.01:
            ma20_fail_days += 1
        else:
            break

    ma20_fail_days_now = (ma20_fail_days + 1) if (p < mid_line) else 0
    is_ma20_chronic_resist = (ma20_fail_days_now >= 10) and (arrow_20 == "↘")
    _is_bull_today = (p >= float(df["Open"].iloc[-1])) if "Open" in df.columns else True
    _vol_5avg = df["Volume"].iloc[-6:-1].mean() if len(df) >= 6 else 0
    _is_vol_ok = (df["Volume"].iloc[-1] >= _vol_5avg) if _vol_5avg > 0 else True
    is_ma20_breakout_real = (ma20_fail_days >= 10) and (p >= mid_line) and _is_bull_today and _is_vol_ok
    is_ma20_breakout_try = (ma20_fail_days >= 10) and (p >= mid_line) and (not is_ma20_breakout_real)

    is_ma5_safe = p >= ma5_val
    bias_ma5 = ((p - ma5_val) / ma5_val) * 100 if ma5_val > 0 else 0
    is_over_extended_5 = bias_ma5 >= 8.0

    is_trend_lower_tail = (((lower_tail_len >= day_candle_range * 0.35) or (lower_tail_len >= body_len * 1.0)) and (p >= ma5_val * 0.99) and (p_chg >= -2.5))
    is_valid_buy_candle = is_pure_bullish_candle or is_trend_lower_tail
    is_bearish_candle = (p < today_open) and (not is_trend_lower_tail)

    lookback_days = min(250, len(df) - 1) if len(df) > 1 else 1
    high_250 = float(df["High"].iloc[-lookback_days:-1].max()) if lookback_days > 1 else today_high
    is_new_high_breakout = (p > high_250) and (p_chg >= 2.0) and (bias_ma5 >= 3.0)
    recent_high_10 = float(df["High"].iloc[-min(10, len(df)):-1].max()) if len(df) > 1 else today_high
    has_recent_new_high = (recent_high_10 >= high_250) and (high_250 > 0)
    is_new_high_pullback = has_recent_new_high and is_ma5_safe and (-1.0 <= bias_ma5 <= 2.5) and not is_candle_bearish and not (ma5_val < mid_line and mid_line < ma60_val)

    low_b_val = low_b
    bb_bot_check = (p <= (low_b_val * 1.02)) or (bb_pct_b <= 15.0)
    rsi_cold_check = rsi_val <= 38
    will_cold_check = will_val <= -75
    temp_bottom_score = int(bb_bot_check) + int(rsi_cold_check) + int(will_cold_check)

    is_ma_tangled = not (ma5_val > mid_line > ma60_val > ma120_val or ma5_val < mid_line < ma60_val < ma120_val)
    if is_ma_tangled and is_ma5_safe and vol_strength >= 65.0 and bandwidth >= 10.0 and (rsi_val <= 40 or temp_bottom_score >= 1 or (p_chg >= 0.0 and p >= mid_line)):
        is_ma_tangled = False

    ma20_safe_threshold = mid_line * 1.002
    is_ma20_battling = (p >= mid_line * 0.97) and (p <= mid_line * 1.04) and (p >= ma5_val)
    is_ma20_buffer_safe = p >= ma20_safe_threshold
    bottom_score = min(3, temp_bottom_score)

    rsi_pullback_val = 1 if (38.0 <= rsi_val <= 62.0) else 0
    will_pullback_val = 1 if (-65.0 <= will_val <= -35.0) else 0
    bb_center_val = 1 if ((p >= mid_line) and (45.0 <= bb_pct_b <= 70.0 or p <= mid_line * 1.03) and (not is_bearish_candle)) else 0
    pullback_rebound_score = min(3, int(rsi_pullback_val + will_pullback_val + bb_center_val))

    is_bullish = (ma5_val > mid_line and mid_line > ma60_val and ma60_val > ma120_val)
    is_bearish = (ma5_val < mid_line and mid_line < ma60_val and ma60_val < ma120_val)
    is_down_trend_structural = is_bearish or (p < mid_line and mid_line <= ma60_val)

    if is_bullish or (p >= mid_line and ma5_val >= mid_line and mid_line >= ma60_val and arrow_20 != "↘"):
        market_regime = "정배열"
    elif is_down_trend_structural:
        market_regime = "역배열"
    else:
        market_regime = "혼조세"

    rolling_low_b = df["MA20"] - (df["Std"] * 2)
    rolling_up_b = df["MA20"] + (df["Std"] * 2)
    rolling_pct_b = ((df["Close"] - rolling_low_b) / (rolling_up_b - rolling_low_b + 1e-10)) * 100.0
    bb_bot_series = ((df["Close"] <= (rolling_low_b * 1.02)) | (rolling_pct_b <= 15.0)).astype(int)
    rsi_bot_series = (rsi_series <= 38).astype(int)
    will_bot_series = (will_series <= -75).astype(int)
    bottom_score_series = bb_bot_series + rsi_bot_series + will_bot_series

    recent_bottom_entry_flag = (bottom_score_series.iloc[-4:-1].max() >= 1) if len(bottom_score_series) >= 4 else False
    recent_bottom_memory = bottom_score_series.iloc[-3:].max() >= 1
    is_memory_ignored = False
    if user_last_1st_price == 0 and recent_bottom_entry_flag:
        recent_bottom_entry_flag = False
        is_memory_ignored = True

    is_deep_discount_buy = False
    drop_ratio = 0.0
    if user_last_1st_price > 0:
        drop_ratio = ((user_last_1st_price - p) / user_last_1st_price) * 100
        if drop_ratio >= 5.0 and (bottom_score >= 1 or will_val <= -75):
            is_deep_discount_buy = True

    tr1 = df["High"] - df["Low"]
    tr2 = (df["High"] - df["Close"].shift(1)).abs()
    tr3 = (df["Low"] - df["Close"].shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr_14 = float(tr.rolling(14).mean().iloc[-1]) if len(df) >= 14 else float(tr.mean())
    atr_ratio = (atr_14 / ma5_val) if ma5_val > 0 else 0.03
    dynamic_stop_rate = max(0.02, min(0.05, atr_ratio))
    dynamic_stop_pct = dynamic_stop_rate * 100
    dynamic_stop_price = ma5_val * (1 - dynamic_stop_rate)

    lookback_window = min(20, len(df) - 1) if len(df) > 1 else 1
    raw_prev_low = float(df["Low"].iloc[-lookback_window-1:-1].min()) if lookback_window > 1 else float(df["Low"].min())
    prev_low = raw_prev_low * 0.97

    stop_loss_price = dynamic_stop_price if not (p < ma5_val) else prev_low

    defense_link_idx = min(21, len(df))
    raw_defense = float(df["High"].iloc[-defense_link_idx:-1].max()) * 0.93 if len(df) > 1 else p * 0.93
    defense_line = max(raw_defense, mid_line)
    wait_line = low_b_val * 1.02
    target_price_100 = up_b
    is_target_reached = p >= target_price_100
    is_band_riding = is_target_reached and is_band_expanding and is_ma5_safe and (not is_bearish_candle)

    _is_upper_zone = (is_band_riding or is_target_reached or p >= (target_price_100 * 0.98) or bb_pct_b >= 80.0)
    _is_peak_full_cond = is_long_upper_tail and ((rsi_val >= 68.0 and bb_pct_b >= 90.0) or (p < defense_line and bb_pct_b >= 75.0))
    is_peak_dumping_early_warn = _is_peak_full_cond and is_early_wick_zone and (p >= defense_line)
    is_peak_dumping = _is_peak_full_cond and (not is_peak_dumping_early_warn) and (is_late_wick_confirmed or p < defense_line or (rsi_val >= 72.0 and bb_pct_b >= 95.0))
    is_peak_partial_take = is_long_upper_tail and _is_upper_zone and (p >= defense_line) and (rsi_val < 68.0) and (not is_peak_dumping)

    is_ob_stage2_safe, is_ob_stage3_safe = True, True
    ob_ratio_val = ob_data.get("ratio")
    has_manual_ob = manual_ask > 0 and manual_bid > 0
    ob_ratio_available = ob_ratio_val is not None and float(ob_ratio_val) > 0 and has_manual_ob
    if ob_ratio_available:
        ob_ratio_val = float(ob_ratio_val)
        if ob_ratio_val < 0.5:
            is_ob_stage2_safe, is_ob_stage3_safe = False, False
        elif ob_ratio_val < 1.0:
            is_ob_stage2_safe, is_ob_stage3_safe = False, False
        elif ob_ratio_val < 1.5:
            is_ob_stage3_safe = False
    elif manual_ask > 0 or manual_bid > 0:
        is_ob_stage2_safe, is_ob_stage3_safe = False, False

    if bandwidth < 10.0:
        is_bandwidth_ok = False
    elif 10.0 <= bandwidth < 20.0:
        is_bandwidth_ok = (p >= ma5_val) and (not (ma5_val < mid_line))
    else:
        is_bandwidth_ok = True

    is_stop_loss_triggered = False
    if user_avg_price > 0 and p < stop_loss_price:
        is_stop_loss_triggered = True
    elif (recent_bottom_memory or bottom_score >= 1) and p < prev_low:
        is_stop_loss_triggered = True

    is_bottom_indicator_ok = (bottom_score >= 1 or recent_bottom_memory)
    is_macd_not_deepening = not is_macd_reverse_deepening
    is_volume_ok_for_bottom = is_pre_market_mode or ((vol_strength >= 65.0) if (p_chg >= 0.0 and p >= today_open) else (vol_strength >= 70.0))

    is_near_ma5_bottom = (not is_ma5_safe) and (bias_ma5 >= -1.5) and (not is_candle_bearish)
    is_near_ma5_bull = (bias_ma5 >= -2.0) and (bias_ma5 <= 3.0) and (not is_candle_bearish)

    if market_regime == "역배열":
        is_bottom_entry_signal = (
            is_near_ma5_bottom and (bottom_score >= 1 or will_val <= -75)
            and is_volume_ok_for_bottom and (not is_down_trend_v)
            and is_macd_not_deepening and is_valid_bottom_candle and (not is_target_reached)
            and (bb_pct_b <= 40.0)
            and (not has_manual_ob or ob_ratio_val is None or ob_ratio_val >= 0.5)
        )
        is_escape_buy_signal = (
            is_ma5_safe and (p >= mid_line) and is_bottom_indicator_ok
            and (bias_ma5 <= 4.0) and (vol_strength >= 65 or is_pre_market_mode)
            and is_macd_not_deepening and is_valid_buy_candle
            and is_bandwidth_ok and is_ob_stage2_safe and (not is_target_reached)
            and (bb_pct_b < 80.0)
        )
        is_pullback_buy_signal = False
    elif market_regime == "혼조세":
        is_bottom_entry_signal = (
            (is_near_ma5_bottom or (is_ma5_safe and bias_ma5 <= 2.5))
            and (bottom_score >= 1 or will_val <= -70)
            and (vol_strength >= 55.0 or is_pre_market_mode) and (not is_down_trend_v)
            and is_macd_not_deepening and is_valid_bottom_candle and (not is_target_reached)
            and (bb_pct_b <= 50.0)
            and (not has_manual_ob or ob_ratio_val is None or ob_ratio_val >= 0.5)
        )
        is_escape_buy_signal = (
            is_ma5_safe and (p >= mid_line * 0.99)
            and (is_bottom_indicator_ok or pullback_rebound_score >= 1)
            and (bias_ma5 <= 4.5) and (vol_strength >= 60.0 or is_pre_market_mode)
            and is_macd_not_deepening and is_valid_buy_candle
            and is_ob_stage2_safe and (not is_target_reached)
            and (bb_pct_b < 80.0)
        )
        is_pullback_buy_signal = (
            is_ma20_buffer_safe and is_ma5_safe and (pullback_rebound_score >= 1)
            and (vol_strength >= 60.0 or is_pre_market_mode)
            and is_macd_not_deepening and is_valid_buy_candle
            and is_bandwidth_ok and is_ob_stage3_safe and (not is_target_reached)
            and (45.0 <= bb_pct_b < 82.0)
        )
    else:
        is_bottom_entry_signal = (
            is_near_ma5_bull and (not is_ma5_safe or bias_ma5 <= 2.0)
            and (bottom_score >= 1 or pullback_rebound_score >= 1 or rsi_val <= 55)
            and (vol_strength >= 50.0 or is_pre_market_mode)
            and is_macd_not_deepening and is_valid_bottom_candle and (not is_target_reached)
            and (bb_pct_b <= 75.0)
            and (not has_manual_ob or ob_ratio_val is None or ob_ratio_val >= 0.5)
        )
        is_escape_buy_signal = (
            is_ma5_safe and (bias_ma5 <= 5.0)
            and (is_macd_bullish or is_macd_recovering)
            and (vol_strength >= 55.0 or is_pre_market_mode)
            and is_valid_buy_candle and is_ob_stage2_safe and (not is_target_reached)
            and (bb_pct_b < 82.0)
        )
        is_pullback_buy_signal = (
            is_ma20_buffer_safe and is_ma5_safe
            and (pullback_rebound_score >= 1 or (p <= mid_line * 1.04 and is_macd_bullish))
            and (vol_strength >= 50.0 or is_pre_market_mode)
            and is_macd_not_deepening and is_valid_buy_candle
            and is_ob_stage3_safe and (not is_target_reached)
            and (40.0 <= bb_pct_b < 85.0)
        )

    if is_kr:
        is_morning_breakout_fast = (now_local.hour >= 10) and (vol_strength >= 300) and is_ma5_safe
        time_tag_ok = "오전장 화력 및 5일선 안착 완료 (기민 타점 가동)" if is_morning_breakout_fast else "14:00 이후 / 안정적 안착 확인"
    else:
        is_morning_breakout_fast = False
        time_tag_ok = "세션 화력 안착 확인"

    current_chg = float(p_chg)
    margin_diff = ((target_price_100 - p) / p) * 100 if p > 0 else 0
    is_strong_rebound = (p_chg >= 2.0) and (vol_strength >= 100) and (p >= today_open)
    is_yellow_bounce_buy = False

    # === 본체 신호등 최종 판정 트리 (100% 동일) ===
    if is_long_upper_tail and p >= today_open and not is_strong_rebound:
        final_code, col = "WAIT_LONG_TAIL_DEFENSE", "#F57C00"
        sig = "🟡 [관망/보류] 윗꼬 매물 폭탄 / 시가 턱걸이 방어전 (신규 진입 금지)"
    elif is_stop_loss_triggered:
        final_code, col = "STOP_LOSS_ALERT", "#D32F2F"
        sig = "🚨 [비상 손절] 바닥권 전저점 붕괴! 전량 칼손절 후퇴!"
    elif is_massive_dump:
        final_code, col = "BEARISH_GUARD", "#D32F2F"
        sig = "🚨 [대량 투매 경계] 매도 폭탄 출회! (추격·입질 전면 금지)"
    elif is_peak_dumping:
        final_code, col = "RED_SELL_WARNING", "#D32F2F"
        sig = "🔴 [즉시 전량 익절] 고점 윗꼬리 투매·과열 폭발!"
    elif is_peak_dumping_early_warn:
        final_code, col = "WAIT_LONG_TAIL_DEFENSE", "#F57C00"
        sig = "🟡 [장 초반 윗꼬리 주의] 성벽 위 눌림 경계 (확정 매도 대기)"
    elif is_peak_partial_take:
        final_code, col = "PARTIAL_SELL_WARNING", "#E65100"
        sig = f"🟠 [상단 경계 · 분할 익절(30~50%)] 성벽 위 윗꼬리 출회 (RSI {rsi_val:.1f})"
    elif strict_doji_check and (p >= target_price_100 * 0.98 or bb_pct_b >= 85.0):
        final_code, col = "DOJI_TOP_WARNING", "#E65100"
        sig = "🟠 [고점 십자성 경고] 상승 에너지 고갈! 상투 징후"
    elif strict_doji_check and (p <= low_b * 1.05 or bb_pct_b <= 20.0):
        final_code, col = "DOJI_BOTTOM_WAIT", "#F57C00"
        sig = "🟡 [바닥 십자성 포착] 하락 투매 방어 확인! (내일 돌파 대기)"
    elif strict_doji_check and (upper_tail_len <= day_candle_range * 0.1):
        if p < mid_line:
            final_code, col = "DOJI_MID_WAIT", "#F57C00"
            sig = "🟡 [역배열·잠자리 도지] 하방 방어 시그널이나 20일선 아래 관망"
        else:
            final_code, col = "DOJI_DRAGONFLY", "#F57C00"
            sig = "🟡 [강력한 하방 경직] 잠자리형 도지 포착! (내일 돌파 확인 대기)"
    elif strict_doji_check:
        final_code, col = "DOJI_MID_WAIT", "#F57C00"
        sig = "🟡 [추세 변곡 탐색] 십자형 공방전! 내일 승패를 확인하라"
    elif (rsi_val >= 70 and rsi_val < rsi_sig_val) or (will_val >= -20 and will_val < will_sig_val):
        final_code, col = "SELL_PROFIT_TAKE", "#D32F2F"
        sig = "🚨 [선제 익절/수확 경보] 지표 초과열권 꺾임 포착!"
    elif is_long_upper_tail and (p >= defense_line or p >= mid_line):
        final_code, col = "LONG_TAIL_WARNING", "#F57C00"
        sig = "🟡 [위꼬리 저항 경계] 고점 매물 출회 / 추격 매수 금지"
    elif is_new_high_breakout:
        final_code, col = "NEW_HIGH_BREAKOUT_WARNING", "#D32F2F"
        sig = "🚨 [250일 고점 돌파 첫날] 불기둥 추격 매수 엄금!"
    elif is_new_high_pullback and (p >= high_250 * 0.92) and (bb_pct_b >= 50.0):
        _c_range = max(today_high - today_low, 1e-9)
        _body_len = abs(p - today_open)
        _upper_wick = today_high - max(p, today_open)
        _is_top_doji_or_wick = (_body_len / _c_range <= 0.25) or (_upper_wick > _body_len) or ("윗꼬리" in _c_short) or ("도지" in _c_short)
        if bb_pct_b >= 75.0 or _is_top_doji_or_wick:
            final_code, col = "NEW_HIGH_BREAKOUT_WARNING", "#FB8C00"
            sig = "🟠 [250일 고점 상단 도지/저항] 힘 빠짐 경계 (신규 매수 금지 · 보유자만 대응)"
        else:
            final_code, col = "NEW_HIGH_PULLBACK_BUY", "#2E7D32"
            sig = "🟢 [250일 고점 후 첫 눌림목] 타점 (비중 채운 보유자는 불타기 금지)"
    elif p >= target_price_100:
        if bandwidth <= 12.0:
            final_code, col = "SQUEEZE_BREAKOUT_ATTACK", "#D84315"
            sig = "🔥 [스퀴즈 상단 돌파] 볼린저 상단 돌파 대시세! (비중 채운 보유자는 불타기 금지)"
        else:
            final_code, col = "BAND_RIDING_HARVEST", "#6A1B9A"
            sig = "🟣 [상방 확장 중] 목표선 상방 돌파 완료!"
    elif p >= (target_price_100 * 0.98) or bb_pct_b >= 92.0:
        if bandwidth <= 12.0:
            final_code, col = "SQUEEZE_BREAKOUT_ATTACK", "#D84315"
            sig = "🔥 [스퀴즈 상단 임박] 밸브 폭발 1초 전! (비중 채운 보유자는 불타기 금지)"
        else:
            final_code, col = "RED_SELL_TARGET", "#D32F2F"
            sig = "🔴 [1차 선제적 익절] 수확 목표선 코앞 도달! (준비 구간)"
    elif p >= defense_line:
        if is_candle_bearish:
            final_code, col = "RED_SELL_WARNING", "#D32F2F"
            sig = "🔴 [성벽 위 음봉] 가짜 돌파(페이크) 경계 및 리스크 관리"
        elif p >= ma5_val:
            _upside_pct = ((target_price_100 - p) / p * 100.0) if (p and p > 0 and target_price_100) else 999.0
            if bb_pct_b >= 80.0 and ("윗꼬리" in _c_short):
                final_code, col = "WAIT_MA20_BREAK_UPPER_WICK", "#E65100"
                sig = f"🟠 [상단 윗꼬리·과열 경계] 성벽 위 매물 출회 (볼린저 {bb_pct_b:.1f}% / 5일선 +{bias_ma5:.1f}%)"
            elif _upside_pct < 5.0:
                final_code, col = "BREAKOUT_NEAR_TARGET_WAIT", "#F57C00"
                sig = f"🟡 [상단 근접·여력 {_upside_pct:.1f}%] 신규 추격 금지 / 보유자 관망·추종"
            else:
                final_code, col = "BREAKOUT_ATTACK", "#1E5B94"
                sig = f"🔵 [보유자 전용 · 성벽 위 {candle_color_txt}] 기세 유지 랠리 추종"
        else:
            final_code, col = "BREAKOUT_WARNING", "#F57C00"
            sig = "⚠️ [성벽 위 턱걸이] 5일선 이탈 경계"
    elif (bottom_score >= 1 or pullback_rebound_score >= 1) and has_manual_ob and ob_ratio_val is not None and ob_ratio_val < 0.5 and not is_ma5_safe:
        final_code, col = "WAIT_ORDERBOOK", "#F57C00"
        sig = "🟡 [관망/보류] 허매수 징후 포착 (폭락 경계)"
    elif is_ma5_safe and is_ma20_chronic_resist:
        _dist_to_ma20 = ((mid_line - p) / mid_line * 100.0) if (mid_line and mid_line > 0 and p) else 999.0
        if is_massive_dump:
            final_code, col = "BEARISH_GUARD", "#D32F2F"
            sig = "🚨 [대량 투매 경계] 5일선 위이나 매도 폭탄 출회! (추격·입질 금지)"
        elif _dist_to_ma20 <= 5.0:
            final_code, col = "WAIT_MA20_RESIST", "#F57C00"
            sig = f"🟠 [일부 매도·저항 경계] 20일선 {ma20_fail_days_now}일 장기 공방 저항 (이격 {_dist_to_ma20:+.1f}%)"
        elif bias_ma5 >= 7.0:
            final_code, col = "WAIT_MA5_BOUNCE", "#D32F2F"
            sig = f"🚨 [역배열·이격 과열] 추격 매수 금지! (5일선 이격 +{bias_ma5:.1f}%)"
        else:
            final_code, col = "WAIT_MA5_BOUNCE", "#F57C00"
            sig = f"🟡 [단기 반등 · 소량 진입 허락] 5일선 안착 반격 중 (20일선까지 +{_dist_to_ma20:.1f}% 거리)"
            is_yellow_bounce_buy = True
    elif is_ma20_breakout_real:
        if bb_pct_b >= 80.0 and ("윗꼬리" in _c_short):
            final_code, col = "WAIT_MA20_BREAK_UPPER_WICK", "#E65100"
            sig = f"🟠 [상단 윗꼬리·과열 경계] {ma20_fail_days}일 만의 20일선 돌파 속 매물 출회 (5일선 이격 +{bias_ma5:.1f}%)"
        elif bias_ma5 >= 7.0:
            final_code, col = "WAIT_MA20_BREAK_OVEREXT", "#F57C00"
            sig = f"🟡 [돌파 성공·이격 과열] {ma20_fail_days}일 만의 20일선 돌파 (5일선 이격 +{bias_ma5:.1f}%)"
        else:
            final_code, col = "BUY_MA20_BREAKOUT", "#F57C00"
            sig = f"🟡 [돌파 확인] {ma20_fail_days}일 만의 20일선 첫 돌파 (안착 확인)"
    elif is_ma20_breakout_try:
        final_code, col = "WAIT_MA20_BREAK_TRY", "#F57C00"
        sig = f"🟡 [돌파 시도] {ma20_fail_days}일 만의 20일선 돌파 시도 (종가 안착 확인)"
    elif is_ma5_safe and not is_down_trend_structural and (bottom_score >= 1 or pullback_rebound_score >= 1) and has_manual_ob and ((pullback_rebound_score >= 1 and not is_ob_stage3_safe) or (bottom_score >= 1 and not is_ob_stage2_safe)):
        final_code, col = "WAIT_ORDERBOOK", "#F57C00"
        sig = "🟡 [관망/보류] 매도잔량비 실전 기준 미달 (속임수 윗꼬 경계)"
    elif is_ma20_battling:
        final_code, col = "WAIT_MA20_BATTLE", "#F57C00"
        sig = "🟡 [관망/대기] 20일선 성벽 수성전 (안착 대기)" if p >= mid_line else "🟡 [관망/대기] 20일선 성벽 공방전 (돌파 대기)"
    elif is_over_extended_5 and (vol_strength >= 300) and (p >= today_open) and (not is_long_upper_tail):
        final_code, col = "HIGH_PASS_OVEREXTENDED", "#F57C00"
        sig = f"🟡 [불기둥 과다이격 경계] 대량 거래 폭발! 이격({bias_ma5:+.1f}%) 추격 금지"
    elif is_over_extended_5:
        final_code, col = "WAIT_OVER_EXTENDED", "#F57C00"
        sig = f"🟡 [관망/보류] 5일선 과다이격 (+{bias_ma5:.1f}%) / 추격 매수 금지"
    elif (bottom_score >= 1 or pullback_rebound_score >= 1) and (rsi_val < rsi_prev) and (will_val < will_prev) and (p < ma5_val):
        final_code, col = "WAIT_INDICATOR_FALLING", "#F57C00"
        sig = "🟡 [관망/대기] 지표 하락 진행 중 (떨어지는 칼날)"
    elif p >= ma20_safe_threshold and bandwidth <= 12.0 and p >= today_open and (vol_strength >= 65 or is_pre_market_mode):
        if margin_diff < 4.0:
            final_code, col = "WAIT_NARROW_MARGIN", "#F57C00"
            sig = "🟡 [관망/보류] 상승 여력 부족 (수지타산 불량)"
        else:
            final_code, col = "SQUEEZE_BREAKOUT_ATTACK", "#D84315"
            sig = "🔥 [스퀴즈 돌파] 압력밥솥 폭발! (비중 채운 보유자는 불타기 금지)"
    elif is_deep_discount_buy:
        final_code, col = "DEEP_DISCOUNT_ENTRY", "#2E7D32"
        sig = f"🟢 [낙폭 과대 하이패스] 추가 1단계 유효 (직전 매수가 대비 -{drop_ratio:.1f}% 폭탄 세일)"
    elif (bottom_score >= 2 or rsi_val <= 30):
        if is_massive_dump:
            final_code, col = "BEARISH_GUARD", "#D32F2F"
            sig = "🚨 [투매/칼날 추락 중] 지표 바닥이나 대량 투매 폭발!"
        elif margin_diff < 4.0:
            final_code, col = "WAIT_NARROW_MARGIN", "#F57C00"
            sig = "🟡 [관망/보류] 상승 여력 부족 (수지타산 불량)"
        elif not is_defended:
            if p < (ma5_val * 0.97):
                final_code, col = "WATERFALL_DROP_WARNING", "#D32F2F"
                sig = f"🚨 [절대 관망령] 지하실 폭포수 추락 중! (5일선 {bias_ma5:.1f}% 붕괴)"
            else:
                final_code, col = "BEARISH_GUARD", "#D32F2F"
                sig = "🔴 [떨어지는 칼날 경고] 지표는 바닥이나 하방 압력 지속!"
        elif recent_bottom_entry_flag and not is_strong_rebound:
            final_code, col = "WAIT_COOL_TIME", "#F57C00"
            sig = "🟡 [관망/보류] 1단계 진입 쿨타임 가동 중 (중복 노이즈 차단)"
        elif p < (ma5_val * 0.97):
            if p_chg <= 0 or is_candle_bearish:
                final_code, col = "WATERFALL_DROP_WARNING", "#D32F2F"
                sig = "🚨 [절대 관망령] 지하실 폭포수 추락 중! (단 1주도 아깝소!)"
            else:
                final_code, col = "DEAD_CAT_WARNING", "#D32F2F"
                sig = "🚨 [절대 관망령] 데드캣 바운스 경계 (단 1주도 아깝소!)"
        elif "윗꼬리" in str(_c_short):
            final_code, col = "WAIT_BOTTOM_UPPER_TAIL", "#F57C00"
            sig = "🟡 [진바닥·윗꼬리 주의] 매물 저항 출회 (종가 확인 후 1단계)"
        elif is_candle_bearish and not is_extreme_lower_tail:
            final_code, col = "BEARISH_GUARD", "#D32F2F"
            sig = "🚨 [진바닥·음봉 압력 주의] 양봉 전환 및 지지 확인 전까지 관망"
        else:
            final_code, col = "EXTREME_BOTTOM_ENTRY", "#388E3C"
            sig = "🟢 [극한 진바닥 포착] 신규 1단계 유효 (기 1단계 매수자는 추매 금지)"
    elif is_bottom_entry_signal and (p >= today_open) and (p_chg >= -1.5):
        if margin_diff < 4.0:
            final_code, col = "WAIT_NARROW_MARGIN", "#F57C00"
            sig = "🟡 [관망/보류] 상승 여력 부족 (수지타산 불량)"
        elif not is_defended:
            final_code, col = "WAIT_GENERAL", "#F57C00"
            sig = "🟡 [관망/보류] 1단계 입질 구역이나 방어선 미확인"
        elif recent_bottom_entry_flag and not is_strong_rebound:
            final_code, col = "WAIT_COOL_TIME", "#F57C00"
            sig = "🟡 [관망/보류] 1단계 진입 쿨타임 가동 중 (중복 노이즈 차단)"
        elif is_long_upper_tail:
            final_code, col = "TRAP_UPPER_TAIL_1", "#D32F2F"
            sig = "🚨 [진입 보류] 치명적 윗꼬리 발생! 1단계 입질 백지화"
        elif is_vol_explosion:
            final_code, col = "OVERHEATED_BLOCK_1", "#D32F2F"
            sig = "🚨 [진입 보류] 거래량 광기(과열)! 1단계 입질 백지화"
        else:
            final_code, col = "BOTTOM_ENTRY", "#388E3C"
            sig = f"🟢 [진바닥 입질] 신규 1단계 유효 (기 1단계 매수자는 2단계 대기) ({time_tag_ok})"
    elif is_escape_buy_signal and (market_regime == "정배열" or bottom_score >= 1 or pullback_rebound_score >= 1):
        if margin_diff < 4.0:
            final_code, col = "WAIT_NARROW_MARGIN", "#F57C00"
            sig = "🟡 [관망/보류] 상승 여력 부족 (수지타산 불량)"
        elif (rsi_val >= 68) or (will_val >= -25) or (bb_pct_b >= 80.0):
            final_code, col = "WAIT_OVER_HEATED_IND", "#F57C00"
            sig = "🚨 [진입 보류] 지표/볼린저 단기 과열권 도달! 2단계 진격 보류"
        elif is_long_upper_tail:
            final_code, col = "TRAP_UPPER_TAIL", "#D32F2F"
            sig = "🚨 [진입 보류] 치명적 윗꼬리 발생! 2단계 진격 백지화"
        elif is_vol_explosion:
            final_code, col = "OVERHEATED_BLOCK", "#D32F2F"
            sig = "🚨 [진입 보류] 거래량 광기(과열)! 2단계 진격 백지화"
        else:
            final_code, col = "ESCAPE_BUY", "#2E7D32"
            sig = f"🟢 [5일선 강세 돌파·2단계 탈출] 5일선(+{bias_ma5:.1f}%) 힘찬 안착 ({time_tag_ok})" if bias_ma5 >= 1.5 else f"🟢 [추가 진격] 2단계 바닥 탈출 (기 2단계 매수자는 추매 금지) ({time_tag_ok})"
    elif is_pullback_buy_signal:
        if margin_diff < 4.0:
            final_code, col = "WAIT_NARROW_MARGIN", "#F57C00"
            sig = "🟡 [관망/보류] 상승 여력 부족 (수지타산 불량)"
        elif (not is_valid_buy_candle) or (p_chg < 0):
            final_code, col = "WAIT_DUMP_WARNING", "#F57C00"
            sig = "🟡 [관망/보류] 떨어지는 칼날 (음봉 하락 경고)"
        else:
            final_code, col = "PULLBACK_BUY", "#2E7D32"
            sig = "🟢 [정석 눌림목 진격] 20일 중심선 완벽 돌파 (비중 채운 보유자는 불타기 금지)"
    elif is_ma_tangled:
        final_code, col = "MA_TANGLED_WARNING", "#F57C00"
        sig = "🟡 [이평선 꼬임 혼조세] 방향성 상실로 인한 관망"
    elif (current_chg < 0.0 or p < actual_open) and bias_ma5 < 0.0 and not strict_doji_check:
        final_code, col = "BEARISH_GUARD", "#F57C00"
        sig = "🟡 [하락/조정] 음봉 압력 속 추세 이탈 경계" if p < actual_open else "🟡 [하락/조정] 갭하락 반등 양봉이나 5일선 아래 경계"
    elif is_ma5_safe and not is_bottom_indicator_ok and not is_down_trend_structural:
        final_code, col = "WAIT_INDICATOR", "#F57C00"
        sig = "🟡 [관망/보류] 지표 충족이나 볼린저 중심선/캔들 안전마진 부족" if pullback_rebound_score >= 1 else "🟡 [관망/보류] 5일선 안착했으나 지표/수급 미충족 (안착 대기)"
    else:
        final_code, col = "WAIT_GENERAL", "#E68A00"
        sig = "🟡 [관망] 조건 미충족 / 뇌동매매 금지"

    if user_last_1st_price > 0 and final_code in ["BOTTOM_ENTRY", "EXTREME_BOTTOM_ENTRY"]:
        final_code, col = "WAIT_GENERAL", "#F57C00"
        sig = "🟡 [관망/보류] 기 매수자 추가 진입 금지 (대세 하락 방어 가동)"
    if "투매" in sig and (v_ratio < 15) and (p_chg > -4.0):
        is_massive_dump = False
        final_code, col = "WAIT_GENERAL", "#F57C00"
        sig = "🟡 [관망/보류] 장 초반 시간보정 노이즈 (가짜 투매 방어)"

    # 스캐너 포착 여부 판별 (본체 초록불 + 주황불 스퀴즈 돌파 + 노란불 20일선 첫돌파/소량 반등 허락)
    is_buy_hit = (
        final_code in [
            "EXTREME_BOTTOM_ENTRY",
            "BOTTOM_ENTRY",
            "ESCAPE_BUY",
            "PULLBACK_BUY",
            "NEW_HIGH_PULLBACK_BUY",
            "SQUEEZE_BREAKOUT_ATTACK",
            "BUY_MA20_BREAKOUT",
        ]
        or is_yellow_bounce_buy
    )

    if final_code in ["EXTREME_BOTTOM_ENTRY", "BOTTOM_ENTRY"]:
        scan_stage_group = "1단계 진바닥 입질"
    elif final_code == "ESCAPE_BUY":
        scan_stage_group = "2단계 탈출"
    elif final_code in ["PULLBACK_BUY", "NEW_HIGH_PULLBACK_BUY", "SQUEEZE_BREAKOUT_ATTACK"]:
        scan_stage_group = "3단계 눌림목·돌파"
    elif final_code == "BUY_MA20_BREAKOUT" or is_yellow_bounce_buy:
        scan_stage_group = "🟡 노란불 조건부·소량"
    else:
        scan_stage_group = "관망·경계"

    return {
        "status": "OK",
        "is_kr": is_kr,
        "df": df,
        "currency": currency,
        "fmt_p": fmt_p,
        "now_local": now_local,
        "p": p,
        "prev_p": prev_p,
        "p_diff": p_diff,
        "p_chg": p_chg,
        "actual_open": actual_open,
        "today_open": today_open,
        "today_high": today_high,
        "today_low": today_low,
        "v_curr": v_curr,
        "v_ratio": v_ratio,
        "vol_strength": vol_strength,
        "is_vol_explosion": is_vol_explosion,
        "is_pre_market_mode": is_pre_market_mode,
        "us_session_label": us_session_label,
        "ob_data": ob_data,
        "ob_ratio_val": ob_ratio_val,
        "has_manual_ob": has_manual_ob,
        "ob_ratio_available": ob_ratio_available,
        "ma5_val": ma5_val,
        "mid_line": mid_line,
        "ma60_val": ma60_val,
        "ma120_val": ma120_val,
        "arrow_5": arrow_5,
        "arrow_20": arrow_20,
        "arrow_60": arrow_60,
        "arrow_120": arrow_120,
        "bias_ma5": bias_ma5,
        "is_ma5_safe": is_ma5_safe,
        "is_over_extended_5": is_over_extended_5,
        "is_ma20_chronic_resist": is_ma20_chronic_resist,
        "ma20_fail_days": ma20_fail_days,
        "ma20_fail_days_now": ma20_fail_days_now,
        "is_ma20_breakout_real": is_ma20_breakout_real,
        "is_ma20_breakout_try": is_ma20_breakout_try,
        "is_ma20_battling": is_ma20_battling,
        "ma20_safe_threshold": ma20_safe_threshold,
        "up_b": up_b,
        "low_b": low_b,
        "bandwidth": bandwidth,
        "bb_pct_b": bb_pct_b,
        "is_band_expanding": is_band_expanding,
        "is_band_riding": is_band_riding,
        "wait_line": wait_line,
        "defense_line": defense_line,
        "target_price_100": target_price_100,
        "stop_loss_price": stop_loss_price,
        "dynamic_stop_pct": dynamic_stop_pct,
        "dynamic_stop_price": dynamic_stop_price,
        "prev_low": prev_low,
        "rsi_val": rsi_val,
        "rsi_prev": rsi_prev,
        "rsi_sig_val": rsi_sig_val,
        "rsi_sig_prev": rsi_sig_prev,
        "will_val": will_val,
        "will_prev": will_prev,
        "will_sig_val": will_sig_val,
        "will_sig_prev": will_sig_prev,
        "is_macd_bullish": is_macd_bullish,
        "is_macd_accelerating": is_macd_accelerating,
        "is_macd_decelerating": is_macd_decelerating,
        "is_macd_recovering": is_macd_recovering,
        "bottom_score": bottom_score,
        "pullback_rebound_score": pullback_rebound_score,
        "recent_bottom_memory": recent_bottom_memory,
        "is_memory_ignored": is_memory_ignored,
        "drop_ratio": drop_ratio,
        "margin_diff": margin_diff,
        "market_regime": market_regime,
        "candle_color_txt": candle_color_txt,
        "_c_short": _c_short,
        "strict_doji_check": strict_doji_check,
        "is_candle_bullish": is_candle_bullish,
        "is_candle_bearish": is_candle_bearish,
        "is_candle_unknown": is_candle_unknown,
        "is_long_upper_tail": is_long_upper_tail,
        "has_upper_tail_resist": has_upper_tail_resist,
        "upper_tail_len": upper_tail_len,
        "lower_tail_len": lower_tail_len,
        "body_len": body_len,
        "day_candle_range": day_candle_range,
        "upper_tail_pct_of_range": upper_tail_pct_of_range,
        "is_defended": is_defended,
        "is_strong_bull_body": is_strong_bull_body,
        "is_tail_defended": is_tail_defended,
        "is_extreme_lower_tail": is_extreme_lower_tail,
        "is_down_trend_v": is_down_trend_v,
        "is_down_trend_structural": is_down_trend_structural,
        "is_bullish": is_bullish,
        "is_bearish": is_bearish,
        "is_massive_dump": is_massive_dump,
        "is_peak_dumping": is_peak_dumping,
        "is_stop_loss_triggered": is_stop_loss_triggered,
        "is_escape_buy_signal": is_escape_buy_signal,
        "is_morning_breakout_fast": is_morning_breakout_fast,
        "time_tag_ok": time_tag_ok,
        "high_250": high_250,
        "final_code": final_code,
        "sig": sig,
        "col": col,
        "is_buy_hit": is_buy_hit,
        "scan_stage_group": scan_stage_group,
    }

if "scan_buy_hits" not in st.session_state:
    st.session_state.scan_buy_hits = []
if "scan_last_time" not in st.session_state:
    st.session_state.scan_last_time = ""

def _evaluate_buy_scan_one(code: str, name: str, sector: str):
    """공통 엔진(_evaluate_signal_engine)을 그대로 호출해 본체 신호등과 100% 일치하는 매수 후보만 추출"""
    try:
        res = _evaluate_signal_engine(code, lookback_days_fetch=260)
        if res.get("status") != "OK" or not res.get("is_buy_hit"):
            return None
        reason_txt = (
            f"[{res['market_regime']}] RSI {res['rsi_val']:.1f} · %B {res['bb_pct_b']:.0f}%({res['_c_short']}) · "
            f"5일선이격 {res['bias_ma5']:+.1f}% · 화력 {res['vol_strength']:.0f}점"
        )
        return {
            "sector": sector,
            "code": code,
            "name": name,
            "price": res["p"],
            "chg_pct": res["p_chg"],
            "stage": res["sig"],
            "stage_group": res["scan_stage_group"],
            "reason": reason_txt,
        }
    except Exception:
        return None

with st.expander(f"🎯 매수 타점 일괄 스캐너 — 국장 {len(CLEAN_WATCHLIST_41)}종목 / 미장 {len(US_WATCHLIST_19)}종목 (본체 신호등 100% 동기화)", expanded=False):
    col_btn_kr, col_btn_us = st.columns(2)
    with col_btn_kr:
        run_kr_scan = st.button(f"🇰🇷 국장 {len(CLEAN_WATCHLIST_41)}종목 매수 타점 스캔", key="btn_run_kr_scan", use_container_width=True)
    with col_btn_us:
        run_us_scan = st.button(f"🇺🇸 미장 {len(US_WATCHLIST_19)}종목 매수 타점 스캔", key="btn_run_us_scan", use_container_width=True)

    if run_kr_scan or run_us_scan:
        targets = CLEAN_WATCHLIST_41 if run_kr_scan else US_WATCHLIST_19
        market_tag = "🇰🇷 국장" if run_kr_scan else "🇺🇸 미장"
        hits = []
        prog = st.progress(0)
        for idx, (sec, c, n) in enumerate(targets, start=1):
            res_item = _evaluate_buy_scan_one(c, n, sec)
            if res_item:
                res_item["is_kr"] = run_kr_scan
                hits.append(res_item)
            prog.progress(idx / max(1, len(targets)))
        prog.empty()
        st.session_state.scan_buy_hits = hits
        st.session_state.scan_last_time = f"{market_tag} · " + datetime.now(ZoneInfo("Asia/Seoul")).strftime("%H:%M:%S")

    if st.session_state.scan_last_time:
        st.caption(f"마지막 스캔: {st.session_state.scan_last_time} · 포착된 매수 타점 종목: {len(st.session_state.scan_buy_hits)}개 (본체 신호등 판정과 100% 일치)")

    if st.session_state.scan_buy_hits:
        stage_opts = ["전체 단계", "1단계 진바닥 입질", "2단계 탈출", "3단계 눌림목·돌파", "🟡 노란불 조건부·소량"]
        picked_stage = st.selectbox("매수 단계 필터", stage_opts, key="scan_stage_filter")

        filtered_hits = [
            h for h in st.session_state.scan_buy_hits
            if picked_stage == "전체 단계" or picked_stage == h.get("stage_group", "")
        ]
        st.caption(f"표시 중인 종목: {len(filtered_hits)}개")

        if filtered_hits:
            for h in filtered_hits:
                c_info, c_btn = st.columns([5, 1])
                with c_info:
                    p_str = f"{h['price']:,.0f}원" if h.get("is_kr", True) else f"{h['price']:,.2f} USD"
                    st.markdown(
                        f"**{h['stage']}** | **[{h['sector']}] {h['name']} (`{h['code']}`)** - "
                        f"**{p_str}** (`{h['chg_pct']:+.2f}%`) · {h['reason']}"
                    )
                with c_btn:
                    if st.button("정밀진단", key=f"pick_scan_{h['code']}"):
                        st.session_state["sym_input_key"] = h["code"]
                        st.session_state["last_active_symbol"] = h["code"]
                        st.rerun()
        else:
            st.info("선택하신 매수 단계에 해당하는 종목이 없사옵니다. '전체 단계'로 돌려보시옵소서.")
    elif st.session_state.scan_last_time:
        st.info("현재 조건에 부합하는 매수 타점(초록불·주황불·노란불 조건부) 종목이 없사옵니다. 관망·차분히 대기하시옵소서.")
st.divider()

# ==============================================================================
# ★ [1단계: 종목별 수동 입력값 무한 기억 및 🎛️ 실전 타점 통제소 UI 개편]
# ==============================================================================
if 'price_memory' not in st.session_state:
    st.session_state.price_memory = {}

st.markdown("### 🎛️ 실전 정밀 타점 통제소")

col_sym, _ = st.columns([1, 3])
with col_sym:
    if "sym_input_key" not in st.session_state:
        st.session_state["sym_input_key"] = st.session_state.get("last_active_symbol", "272210")

    raw_symbol_input = st.text_input("📊 종목번호", key="sym_input_key")
    symbol = raw_symbol_input.strip()
    if symbol:
        st.session_state["last_active_symbol"] = symbol

mem_data = st.session_state.price_memory.get(symbol, {})
saved_open = float(mem_data.get('open', 0.0))
saved_prev = str(mem_data.get('prev', ""))
saved_pre = str(mem_data.get('pre', ""))
saved_avg = float(mem_data.get('avg', 0.0))
saved_1st = float(mem_data.get('1st', 0.0))
saved_ask = float(mem_data.get('ask', 0.0))
saved_bid = float(mem_data.get('bid', 0.0))

st.markdown("<hr style='margin: 5px 0 15px 0; border: 1px solid #CFD8DC;'>", unsafe_allow_html=True)

with st.expander("⚙️ [시장 기준 가격 및 수동 통제소] (필요 시 클릭하여 열기)", expanded=False):
    st.markdown("<span style='color:#1565C0; font-size:18px;'><b>[시장 기준 가격 통제]</b></span>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        manual_open = st.number_input("📌 HTS 호가창 시가 (0=자동)", value=saved_open, step=10.0, key=f"open_{symbol}")
    with c2:
        manual_prev_price_str = st.text_input("🎯 HTS 전일종가", value=saved_prev, help="전일 기준가", key=f"prev_{symbol}")
    with c3:
        manual_pre_price_str = st.text_input("us 미장 프리(Pre) 시세", value=saved_pre, help="미장 프리마켓 시세", key=f"pre_{symbol}")

    st.write("")

    st.markdown("<span style='color:#D32F2F; font-size:18px;'><b>[보유 계좌 및 호가창 수급 동향]</b></span>", unsafe_allow_html=True)
    c4, c5, c6, c7 = st.columns(4)
    with c4:
        user_avg_price = st.number_input("💡 보유 평단가", min_value=0.0, value=saved_avg, step=100.0, key=f"avg_{symbol}")
    with c5:
        user_last_1st_price = st.number_input("📉 직전 1차 매수가", min_value=0.0, value=saved_1st, step=100.0, key=f"1st_{symbol}")
    with c6:
        manual_ask = st.number_input("🔴 총매도잔량", min_value=0.0, value=saved_ask, step=1.0, format="%.2f", key=f"ask_{symbol}")
    with c7:
        manual_bid = st.number_input("🔵 총매수잔량", min_value=0.0, value=saved_bid, step=1.0, format="%.2f", key=f"bid_{symbol}")

st.session_state.price_memory[symbol] = {
    'open': manual_open,
    'prev': manual_prev_price_str,
    'pre': manual_pre_price_str,
    'avg': user_avg_price,
    '1st': user_last_1st_price,
    'ask': manual_ask,
    'bid': manual_bid
}

st.markdown("<hr style='margin: 15px 0 20px 0; border: 1px solid #CFD8DC;'>", unsafe_allow_html=True)

_, btn_col, _ = st.columns([1, 2, 1])
with btn_col:
    if st.button("🔄 정밀 분석 가동"):
        st.rerun()

if symbol:
    try:
        eng = _evaluate_signal_engine(
            symbol=symbol,
            manual_open=manual_open,
            manual_prev_price_str=manual_prev_price_str,
            manual_pre_price_str=manual_pre_price_str,
            user_avg_price=user_avg_price,
            user_last_1st_price=user_last_1st_price,
            manual_ask=manual_ask,
            manual_bid=manual_bid,
            lookback_days_fetch=500,
        )

        is_kr = eng["is_kr"]
        if eng["status"] == "EMPTY":
            st.warning(f"⚠️ [{symbol}] 종목의 데이터를 불러오지 못했구먼. 종목번호를 다시 확인해 주시게.")
        elif eng["status"] == "SHORT_DATA":
            df_short = eng["df"]
            _close_val = float(df_short["Close"].iloc[-1]) if (not df_short.empty and "Close" in df_short.columns and pd.notna(df_short["Close"].iloc[-1])) else None
            _price_parts = []
            if _close_val is not None:
                _close_str = f"{_close_val:,.0f}원" if is_kr else f"${_close_val:,.2f}"
                _price_parts.append(f"최근종가: <span style='color:#0D47A1;'>{_close_str}</span>")
            _cur_p_txt = (" | " + " / ".join(_price_parts)) if _price_parts else ""
            st.markdown(f"<div style='background-color:#FFF8E1; border:2px solid #FFB300; border-left:8px solid #FF6F00; padding:16px 20px; border-radius:8px; color:#3E2723; font-size:17px; font-weight:700; line-height:1.5;'>🚨 [{symbol}] 신규 상장 / 데이터 부족 분석 불가 — 현재 누적 거래일이 <span style='color:#D32F2F;'>{len(df_short)}일</span>뿐이라 20일선 및 보조지표 산출이 불가능하오! 최소 20거래일 이상 데이터가 쌓인 뒤 분석하시게.{_cur_p_txt}</div>", unsafe_allow_html=True)
            st.stop()
        else:
            # 공통 엔진에서 판정한 변수 풀기
            df = eng["df"]
            currency, fmt_p = eng["currency"], eng["fmt_p"]
            now_local = eng["now_local"]
            p, prev_p, p_diff, p_chg = eng["p"], eng["prev_p"], eng["p_diff"], eng["p_chg"]
            actual_open, today_open, today_high, today_low = eng["actual_open"], eng["today_open"], eng["today_high"], eng["today_low"]
            v_curr, v_ratio, vol_strength = eng["v_curr"], eng["v_ratio"], eng["vol_strength"]
            is_vol_explosion, is_pre_market_mode, us_session_label = eng["is_vol_explosion"], eng["is_pre_market_mode"], eng["us_session_label"]
            ob_data, ob_ratio_val, has_manual_ob, ob_ratio_available = eng["ob_data"], eng["ob_ratio_val"], eng["has_manual_ob"], eng["ob_ratio_available"]
            ma5_val, mid_line, ma60_val, ma120_val = eng["ma5_val"], eng["mid_line"], eng["ma60_val"], eng["ma120_val"]
            arrow_5, arrow_20, arrow_60, arrow_120 = eng["arrow_5"], eng["arrow_20"], eng["arrow_60"], eng["arrow_120"]
            bias_ma5, is_ma5_safe, is_over_extended_5 = eng["bias_ma5"], eng["is_ma5_safe"], eng["is_over_extended_5"]
            is_ma20_chronic_resist, ma20_fail_days, ma20_fail_days_now = eng["is_ma20_chronic_resist"], eng["ma20_fail_days"], eng["ma20_fail_days_now"]
            is_ma20_breakout_real, is_ma20_breakout_try, is_ma20_battling = eng["is_ma20_breakout_real"], eng["is_ma20_breakout_try"], eng["is_ma20_battling"]
            ma20_safe_threshold = eng["ma20_safe_threshold"]
            up_b, low_b, bandwidth, bb_pct_b = eng["up_b"], eng["low_b"], eng["bandwidth"], eng["bb_pct_b"]
            is_band_expanding, is_band_riding = eng["is_band_expanding"], eng["is_band_riding"]
            wait_line, defense_line, target_price_100 = eng["wait_line"], eng["defense_line"], eng["target_price_100"]
            stop_loss_price, dynamic_stop_pct, dynamic_stop_price, prev_low = eng["stop_loss_price"], eng["dynamic_stop_pct"], eng["dynamic_stop_price"], eng["prev_low"]
            rsi_val, rsi_prev, rsi_sig_val, rsi_sig_prev = eng["rsi_val"], eng["rsi_prev"], eng["rsi_sig_val"], eng["rsi_sig_prev"]
            will_val, will_prev, will_sig_val, will_sig_prev = eng["will_val"], eng["will_prev"], eng["will_sig_val"], eng["will_sig_prev"]
            is_macd_bullish, is_macd_accelerating, is_macd_decelerating, is_macd_recovering = eng["is_macd_bullish"], eng["is_macd_accelerating"], eng["is_macd_decelerating"], eng["is_macd_recovering"]
            bottom_score, pullback_rebound_score, recent_bottom_memory, is_memory_ignored = eng["bottom_score"], eng["pullback_rebound_score"], eng["recent_bottom_memory"], eng["is_memory_ignored"]
            drop_ratio, margin_diff, market_regime = eng["drop_ratio"], eng["margin_diff"], eng["market_regime"]
            candle_color_txt, _c_short, strict_doji_check = eng["candle_color_txt"], eng["_c_short"], eng["strict_doji_check"]
            is_candle_bullish, is_candle_bearish, is_candle_unknown = eng["is_candle_bullish"], eng["is_candle_bearish"], eng["is_candle_unknown"]
            is_long_upper_tail, has_upper_tail_resist = eng["is_long_upper_tail"], eng["has_upper_tail_resist"]
            upper_tail_len, lower_tail_len, body_len, day_candle_range, upper_tail_pct_of_range = eng["upper_tail_len"], eng["lower_tail_len"], eng["body_len"], eng["day_candle_range"], eng["upper_tail_pct_of_range"]
            is_defended, is_strong_bull_body, is_tail_defended, is_extreme_lower_tail = eng["is_defended"], eng["is_strong_bull_body"], eng["is_tail_defended"], eng["is_extreme_lower_tail"]
            is_down_trend_v, is_down_trend_structural, is_bullish, is_bearish = eng["is_down_trend_v"], eng["is_down_trend_structural"], eng["is_bullish"], eng["is_bearish"]
            is_massive_dump, is_peak_dumping, is_stop_loss_triggered = eng["is_massive_dump"], eng["is_peak_dumping"], eng["is_stop_loss_triggered"]
            is_escape_buy_signal, is_morning_breakout_fast, time_tag_ok, high_250 = eng["is_escape_buy_signal"], eng["is_morning_breakout_fast"], eng["time_tag_ok"], eng["high_250"]
            final_code, sig, col = eng["final_code"], eng["sig"], eng["col"]

            if manual_open > 0:
                debug_msg = f"🟢 [수동 룰 작동] 명장님의 하명({manual_open:{fmt_p}}{currency}) 데이터에 완벽 각인!"
            else:
                debug_msg = f"🟡 [자동 시가 모드] 실시간/장부 시가 ({today_open:{fmt_p}}{currency}) 적용 중"

            _final_str = f"{today_open:{fmt_p}}"
            _disp_cur = "&#36;" if currency == "$" else currency
            st.markdown(
                f"<div style='font-size:16px; margin-bottom:8px;'>🚨 <b>[시가 수동 통제]</b> {debug_msg} | 📌 <b>확정 시가:</b> {_final_str}{_disp_cur} (당일 고가: {today_high:{fmt_p}}{_disp_cur} / 저가: {today_low:{fmt_p}}{_disp_cur})</div>",
                unsafe_allow_html=True,
            )

            # 볼린저 위치×캔들 해설
            _tail_note = f" (단, 고점 {today_high:{fmt_p}}{currency} 대비 윗꼬리 매물 저항 동반)" if has_upper_tail_resist else ""
            if p < low_b:
                if is_candle_bullish or is_extreme_lower_tail:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"🌱 지하실 이탈 후 {_c_short} 반발 ({bb_pct_b:.1f}%)", f"지하실 {_c_short}", "#E65100"
                    bb_pos_desc = f"볼린저 바닥선({low_b:{fmt_p}}{currency}) 아래({bb_pct_b:.1f}%)로 이탈했으나, <b>{candle_color_txt} 방어세</b>가 유입되며 바닥선 재진입을 노리고 있소{_tail_note}."
                else:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"🚨 하단선 지하실 음봉 추락 ({bb_pct_b:.1f}%)", "지하실 음봉추락", "#D32F2F"
                    bb_pos_desc = f"현재가가 볼린저 바닥선({low_b:{fmt_p}}{currency})마저 깨고 <b>{candle_color_txt}으로 언더슈팅 추락({bb_pct_b:.1f}%)</b> 중인 위험 구역이오!"
            elif bb_pct_b <= 15.0 or p <= (low_b * 1.02):
                if is_candle_bullish or is_extreme_lower_tail:
                    if p_chg < 0 and bb_pct_b <= 15.0:
                        bb_pos_tag, bb_pos_short, bb_pos_col = f"📉 하단 바닥선 {_c_short} 반발 타진 ({bb_pct_b:.1f}%)", f"하단 {_c_short}반발타진", "#F57C00"
                        bb_pos_desc = f"볼린저 하단 바닥선({low_b:{fmt_p}}{currency}) 부근({bb_pct_b:.1f}% 지점)에서 <b>{candle_color_txt}</b>으로 저가 반발을 시도 중이나, 전일 대비 하락({p_chg:.2f}%) 추세가 이어지고 있으니 경계하며 확인하시게."
                    else:
                        bb_pos_tag, bb_pos_short, bb_pos_col = f"🎯 하단 바닥선 {_c_short} 지지 ({bb_pct_b:.1f}%)", f"하단 {_c_short}지지", "#2E7D32"
                        bb_pos_desc = f"볼린저 하단 바닥선({low_b:{fmt_p}}{currency}) 코앞({bb_pct_b:.1f}% 지점)에서 <b>{candle_color_txt}</b>으로 하락을 멈춰 세우며 진바닥 반등 시동을 걸고 있소!"
                elif strict_doji_check:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"⚖️ 하단 바닥선 도지 방어 ({bb_pct_b:.1f}%)", "하단 도지방어", "#F57C00"
                    bb_pos_desc = f"볼린저 하단 바닥선({low_b:{fmt_p}}{currency}) 부근({bb_pct_b:.1f}% 지점)에서 십자 도지를 만들며 투매를 멈춰 세웠소. 내일 양봉 전환을 주시하시게."
                else:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"⚠️ 하단 바닥선 음봉 압박 ({bb_pct_b:.1f}%)", "하단 음봉압박", "#D32F2F"
                    bb_pos_desc = f"볼린저 하단 바닥선({low_b:{fmt_p}}{currency}) 코앞({bb_pct_b:.1f}% 지점)에 도달했으나, <b>{candle_color_txt} 매도 압력에 밀려 바닥 붕괴를 위협</b>받고 있으니 양봉 확인 전까지 입질을 금하오!"
            elif bb_pct_b < 45.0:
                if is_candle_bullish:
                    if p_chg < 0 and p < ma5_val:
                        bb_pos_tag, bb_pos_short, bb_pos_col = f"📉 갭하락 양봉 방어 시도 ({bb_pct_b:.1f}%)", f"하단부 {_c_short} 방어시도", "#F57C00"
                        bb_pos_desc = f"볼린저 하단부({bb_pct_b:.1f}% 지점)에서 <b>{candle_color_txt}</b>으로 저가 방어를 시도 중이나, 전일 대비 하락({p_chg:.2f}%) 및 대세 역배열 압력이 남아 있어 섣부른 진입은 보류하시게."
                    elif p < ma5_val:
                        bb_pos_tag, bb_pos_short, bb_pos_col = f"🌱 5일선 아래 {_c_short} 반등 시도 ({bb_pct_b:.1f}%)", f"하단부 {_c_short}", "#E65100"
                        bb_pos_desc = f"볼린저 하단권({bb_pct_b:.1f}% 지점)에서 <b>{candle_color_txt}</b>으로 반등을 시도 중이나, 아직 5일선({ma5_val:{fmt_p}}{currency}) 저항이 남아 있으니 안착 여부를 확인하시게."
                    else:
                        bb_pos_tag, bb_pos_short, bb_pos_col = f"🌱 중심선 아래 {_c_short} 반격 ({bb_pct_b:.1f}%)", f"하단부 {_c_short}", "#1565C0"
                        bb_pos_desc = f"바닥을 찍고 <b>{candle_color_txt}</b>을 세우며 20일 중심선({mid_line:{fmt_p}}{currency})을 향해 치고 올라가는 반등 구간({bb_pct_b:.1f}% 지점)이오."
                elif strict_doji_check:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"⚖️ 중심선 아래 도지 탐색 ({bb_pct_b:.1f}%)", "하단부 도지탐색", "#F57C00"
                    bb_pos_desc = f"20일 중심선({mid_line:{fmt_p}}{currency}) 아래({bb_pct_b:.1f}% 지점)에서 십자 도지로 숨을 고르며 반등 여부를 탐색 중이오."
                else:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"📉 중심선 아래 음봉 조정 ({bb_pct_b:.1f}%)", "하단부 음봉밀림", "#D32F2F"
                    bb_pos_desc = f"20일 중심선({mid_line:{fmt_p}}{currency}) 아래({bb_pct_b:.1f}% 지점)에서 <b>{candle_color_txt}</b>으로 숨 고르며 지지력을 시험 중이오." if p >= ma5_val else f"20일 중심선({mid_line:{fmt_p}}{currency}) 아래({bb_pct_b:.1f}% 지점)에 갇힌 채 <b>{candle_color_txt}</b>으로 밀리며 하단 바닥선을 향해 뒷걸음질치는 약세 구역이오."
            elif bb_pct_b <= 55.0:
                state_word = "지지 사수" if p >= mid_line else "돌파 시도"
                if is_candle_bullish:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"🔵 20일 중심선 {_c_short} {state_word} ({bb_pct_b:.1f}%)", f"중심선 {_c_short}", "#2E7D32"
                    bb_pos_desc = f"볼린저 정중앙인 20일 중심선({mid_line:{fmt_p}}{currency}) 허리({bb_pct_b:.1f}% 지점)에서 <b>{candle_color_txt}을 띄우며 {state_word}에 나서고 있는</b> 핵심 맥점이오{_tail_note}!"
                elif strict_doji_check:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"⚖️ 20일 중심선 도지 공방 ({bb_pct_b:.1f}%)", "중심선 도지공방", "#F57C00"
                    bb_pos_desc = f"20일 중심선({mid_line:{fmt_p}}{currency}) 부근({bb_pct_b:.1f}% 지점)에서 매수·매도가 팽팽히 맞서며 십자 공방을 벌이는 허리 구역이오."
                else:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"⚠️ 20일 중심선 음봉 밀림 ({bb_pct_b:.1f}%)", "중심선 음봉저항", "#D32F2F"
                    bb_pos_desc = f"20일 중심선({mid_line:{fmt_p}}{currency}) 부근({bb_pct_b:.1f}% 지점)에서 <b>{candle_color_txt} 매물을 맞고 밀려나며 중심선 안착에 애를 먹는</b> 저항 구역이오!"
            elif bb_pct_b < 85.0:
                if is_candle_bullish:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"📈 중심선 위 {_c_short} 순항 ({bb_pct_b:.1f}%)", f"상단부 {_c_short}", "#2E7D32"
                    bb_pos_desc = f"20일 중심선({mid_line:{fmt_p}}{currency})을 밟고 올라서서 <b>{candle_color_txt} 기세를 유지하며</b> 상단 목표선({up_b:{fmt_p}}{currency}) 쪽으로 나아가는 구역({bb_pct_b:.1f}% 지점)이오{_tail_note}."
                elif strict_doji_check:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"⚖️ 중심선 위 도지 숨고르기 ({bb_pct_b:.1f}%)", "상단부 도지대기", "#F57C00"
                    bb_pos_desc = f"20일 중심선 위({bb_pct_b:.1f}% 지점) 상방 구역에서 십자 도지를 띄우며 단기 숨고르기를 진행 중이오."
                else:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"🟡 중심선 위 음봉 숨고르기 ({bb_pct_b:.1f}%)", "상단부 음봉조정", "#F57C00"
                    bb_pos_desc = f"20일 중심선({mid_line:{fmt_p}}{currency}) 위 상방 구역({bb_pct_b:.1f}% 지점)에 있으나, 당일 <b>{candle_color_txt} 차익 매물로 눌림 조정을 받는 중</b>이니 5일선·20일선 지지를 확인하시게."
            elif bb_pct_b <= 100.0:
                if is_candle_bullish and not is_long_upper_tail:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"🔥 상단 수확선 {_c_short} 도달 ({bb_pct_b:.1f}%)", f"상단선 {_c_short}", "#E65100"
                    bb_pos_desc = f"볼린저 상단 목표선({up_b:{fmt_p}}{currency}) 턱밑({bb_pct_b:.1f}% 지점)까지 <b>{candle_color_txt}으로 치솟은</b> 수확/돌파 임박 구역이오{_tail_note}!"
                else:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"🔴 상단 수확선 음봉·윗꼬리 저항 ({bb_pct_b:.1f}%)", "상단선 음봉저항", "#D32F2F"
                    bb_pos_desc = f"볼린저 상단 목표선({up_b:{fmt_p}}{currency}) 부근({bb_pct_b:.1f}% 지점)에서 <b>{candle_color_txt}(또는 윗꼬리) 차익 매물 폭탄을 맞고 꺾이는</b> 위험 고점이오!"
            else:
                if is_candle_bullish and not is_long_upper_tail:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"🟣 상단선 돌파 {_c_short} 폭발 ({bb_pct_b:.1f}%)", f"상단돌파 {_c_short}", "#6A1B9A"
                    bb_pos_desc = f"볼린저 상단선({up_b:{fmt_p}}{currency})을 <b>강력한 {candle_color_txt}으로 뚫고 밴드 밖({bb_pct_b:.1f}% 지점)으로 날아오르는</b> 대시세 밴드 라이딩 구역이오{_tail_note}!"
                else:
                    bb_pos_tag, bb_pos_short, bb_pos_col = f"🚨 상단선 밖 음봉 차익투매 ({bb_pct_b:.1f}%)", "상단돌파 음봉꺾임", "#D32F2F"
                    bb_pos_desc = f"볼린저 상단선({up_b:{fmt_p}}{currency}) 밖({bb_pct_b:.1f}% 지점) 과열권에서 <b>{candle_color_txt} 매물이 쏟아지며 밴드 안으로 밀려 들어오는</b> 상투 경보 구역이오!"

            if market_regime == "정배열":
                regime_badge, stage1_alloc, stage2_alloc, stage3_alloc = "🟢 [정배열 · 추세 추종 모드]", "10%", "20~30%", "50%"
            elif market_regime == "역배열":
                regime_badge, stage1_alloc, stage2_alloc, stage3_alloc = "🔴 [역배열 · 방어 최우선 모드]", "5~10%(초소액 정찰)", "15~20%(20일선 돌파 조건부)", "20일선 안착 후 눌림목 대기"
            else:
                regime_badge, stage1_alloc, stage2_alloc, stage3_alloc = "🟡 [혼조세 · 선별 짧은 호흡 모드]", "10%", "20%", "40~50%"

            if not (p < ma5_val):
                stop_loss_label = f"🛡 단기 추세 체크포인트: 5일선 -{dynamic_stop_pct:.1f}% 이탈 시 비중 조절 및 관망({stop_loss_price:{fmt_p}}{currency})"
            else:
                stop_loss_label = f"🚨 칼손절 경보: 최근 20일 저점 -3% 마지노선({stop_loss_price:{fmt_p}}{currency})"

            if not is_kr and not has_manual_ob:
                ob_status_msg = "💡 <b>미장 자동 호가 미제공</b> (수동 입력 시에만 HTS 잔량비 연산 가동)"
            elif ob_ratio_available:
                ask_formatted = f"{ob_data.get('ask', 0.0):,.0f}"
                bid_formatted = f"{ob_data.get('bid', 0.0):,.0f}"
                if ob_ratio_val >= 1.5:
                    ob_status_msg = f"🔥 <b>[본진 투입 합격]</b> 매도/매수 잔량비 <b>{ob_ratio_val:.2f}배</b> (매도:{ask_formatted} / 매수:{bid_formatted}) - 매도벽을 걷어차는 강력 매수세 확정 (3단계 합격)"
                elif ob_ratio_val >= 1.0:
                    ob_status_msg = f"⚖️ <b>[탈출 공방 호가]</b> 매도/매수 잔량비 <b>{ob_ratio_val:.2f}배</b> (매도:{ask_formatted} / 매수:{bid_formatted}) - 5일선 돌파 의지 확인 (2단계 합격 / 3단계 보류)"
                elif ob_ratio_val >= 0.5:
                    ob_status_msg = f"⚠️ <b>[속임수/윗꼬리 경계]</b> 매도/매수 잔량비 <b>{ob_ratio_val:.2f}배</b> (매도:{ask_formatted} / 매수:{bid_formatted}) - 1.0배 미만! 세력이 위로 살 의지가 없는 속임수 경계"
                else:
                    ob_status_msg = f"🚨 <b>[허매수 폭락 경고]</b> 매도/매수 잔량비 <b>{ob_ratio_val:.2f}배</b> (매도:{ask_formatted} / 매수:{bid_formatted}) - 매수잔량이 2배 이상 많아 바닥을 가장한 허매수 투매 위험!"
            elif manual_ask > 0 or manual_bid > 0:
                ob_status_msg = "⚠️ <b>[호가 입력 불완전]</b> HTS 총매도잔량과 총매수잔량을 둘 다 입력해야 잔량비를 계산할 수 있습니다."
            else:
                ob_status_msg = "💡 <b>HTS 총매도·매수잔량을 입력하면 입력값 기준 호가 분석을 가동합니다.</b> (미입력 시 조건 패스)"

            if bandwidth < 10.0:
                bw_diag_msg = f"밴드폭 극소({bandwidth:.1f}%) 에너지 응축 중 / 돌파 방향 확인 대기"
                squeeze_info_str = f"<br>• ⚡ <b>[밴드폭 극소({bandwidth:.1f}%)]</b> 에너지가 바짝 응축 중이오! 돌파 방향 확인 전까지 진입 금지."
            elif 10.0 <= bandwidth < 20.0:
                if p >= ma5_val:
                    if ma5_val < mid_line:
                        bw_diag_msg = f"밴드폭 응축({bandwidth:.1f}%) 5일선 위 안착 / 역배열 저항 경계"
                        squeeze_info_str = f"<br>• ⚠️ <b>[밴드폭 응축({bandwidth:.1f}%)]</b> 5일선 위 안착 중이나, 머리 위 역배열 저항 매물벽(중심선 아래 위치 {bb_pct_b:.1f}%)을 경계하시오."
                    else:
                        bw_diag_msg = f"밴드폭 응축돌파({bandwidth:.1f}%) 5일선 안착 / 에너지 분출 초입"
                        if vol_strength < 65 or is_candle_bearish:
                            adjust_type_str = "음봉 조정" if is_candle_bearish else "숨고르기 공방"
                            squeeze_info_str = f"<br>• ⚠ <b>[성벽 위 {adjust_type_str}/차익매물출회({bandwidth:.1f}%)]</b> 5일선 위 안착 상태이나 당일 고점 차익 매물이 출회 중이오."
                        elif is_long_upper_tail:
                            squeeze_info_str = f"<br>• ⚠️ <b>[5일선 안착 속 상단 위꼬리 저항({bandwidth:.1f}%)]</b> 5일선({ma5_val:{fmt_p}}{currency}) 위는 뚫고 올라섰으나, 장중 고점({today_high:{fmt_p}}{currency})에서 위꼬리 매물 폭탄을 맞고 밀려 내려왔소!"
                        else:
                            squeeze_info_str = f"<br>• 🟢 <b>[밴드폭 응축돌파({bandwidth:.1f}%)]</b> 5일선을 뚫고 올라섰네! 상방 분출 초입으로 유효하오."
                else:
                    if is_candle_bearish or p_chg < 0:
                        bw_diag_msg = f"밴드폭 응축({bandwidth:.1f}%) 5일선 이탈/하방 압력"
                        squeeze_info_str = f"<br>• 📉 <b>[밴드폭 응축({bandwidth:.1f}%)]</b> 5일선을 깨고 하락 중이오! 섣부른 매수를 멈추고 지지를 확인하시게."
                    else:
                        bw_diag_msg = f"밴드폭 응축({bandwidth:.1f}%) 5일선 상향 돌파 대기"
                        squeeze_info_str = f"<br>• ⏳ <b>[밴드폭 응축({bandwidth:.1f}%)]</b> 5일선 돌파 전이오. 안착 신호를 기다리시게."
            else:
                bw_diag_msg = f"밴드폭 넉넉함({bandwidth:.1f}%) 상하 변동 진폭 확보"
                if p < ma5_val and (is_candle_bearish or p_chg < 0):
                    squeeze_info_str = f"<br>• 🌊 <b>[밴드폭 넉넉함({bandwidth:.1f}%)]</b> 진폭은 트였으나 5일선 아래로 추락 중이오. 칼날을 피하시게."
                elif p < ma5_val:
                    squeeze_info_str = f"<br>• 🌊 <b>[밴드폭 넉넉함({bandwidth:.1f}%)]</b> 진폭은 트였으나 5일선 돌파 전이오. 안착을 기다리시게."
                else:
                    squeeze_info_str = f"<br>• 🌊 <b>[밴드폭 넉넉함({bandwidth:.1f}%)]</b> 상하 진폭 활주로는 충분히 트였으나, 위 지표 조건 충족 시에만 진격하시게."

            bb_pos_summary_line = f"<br>• 📍 <b>[볼린저 위치×캔들 판독]:</b> <span style='color:{bb_pos_col}; font-weight:bold;'>{bb_pos_tag}</span> — {bb_pos_desc}"
            squeeze_info_str = bb_pos_summary_line + squeeze_info_str

            ma5_str = f"{ma5_val:{fmt_p}}{currency}({arrow_5})"
            ma20_str = f"{mid_line:{fmt_p}}{currency}({arrow_20})"
            ma60_str = f"{ma60_val:{fmt_p}}{currency}({arrow_60})"
            ma120_str = f"{ma120_val:{fmt_p}}{currency}({arrow_120})"

            if is_ma5_safe and is_ma20_chronic_resist:
                ma20_resist_msg = f"<br>⚠️ <b>[20일선 천장 저항]</b> 최근 <b>{ma20_fail_days_now}거래일 연속</b> 20일선 돌파 실패 중 (우하향 압박)<br>"
            elif is_ma20_breakout_real:
                if bias_ma5 >= 7.0:
                    ma20_resist_msg = f"<br>⚠️ <b>[장기 저항 돌파·이격 과열]</b> {ma20_fail_days}일간의 20일선 천장 돌파! (단, 5일선 이격 +{bias_ma5:.1f}% 과열로 추격 금지)<br>"
                else:
                    ma20_resist_msg = f"<br>🚀 <b>[장기 저항 첫 돌파!]</b> {ma20_fail_days}일간의 20일선 천장을 거래량 실린 양봉으로 돌파!<br>"
            elif is_ma20_breakout_try:
                ma20_resist_msg = f"<br>⏳ <b>[20일선 돌파 시도]</b> {ma20_fail_days}일 만에 20일선 상향 시도 중<br>"
            else:
                ma20_resist_msg = ""

            if is_bullish:
                if p < mid_line: trend_status = "⚠️ <b>[정배열 붕괴 경계]</b> 완벽한 우상향이나 현재가가 20일선 성벽을 깨고 추락 중"
                elif p < ma5_val: trend_status = "⚠️ <b>[정배열 단기 조정]</b> 우상향 성벽 속 5일선 이탈 숨고르기"
                else: trend_status = "🔥 <b>[대세 정배열]</b> 완벽한 우상향 성벽 구축 완료"
            elif is_bearish:
                if p > mid_line: trend_status = "🌱 <b>[역배열 탈출 시도]</b> 지하실에서 20일선을 뚫고 강력 반등 모색 중"
                else: trend_status = "⚠️ <b>[대세 역배열]</b> 지하실 향하는 하락 추세"
            elif ma5_val > mid_line:
                if p < ma5_val and p < mid_line: trend_status = "📉 <b>[추세 이탈/하락 반전]</b> 5일선·20일선 연쇄 붕괴! 하방 압력 심화 중"
                elif p < ma5_val: trend_status = "📉 <b>[단기 지지 이탈]</b> 5일선이 20일선 위에 있으나 현재가가 5일선을 깨고 밀리는 중"
                else: trend_status = "🌱 <b>[단기 반등 초입]</b> 5일선이 20일선 돌파! 상방 반전 시도 중"
            elif ma5_val <= mid_line:
                if p > ma5_val and p > mid_line:
                    if p < today_open: trend_status = "⚠️ <b>[20일선 위 음봉 조정]</b> 20일선 위에 있으나 파란 음봉으로 밀리며 지지 시험 중"
                    else: trend_status = "🔥 <b>[강력 반등 국면]</b> 5일선 역배열이나 현재가가 20일선을 강하게 돌파 중"
                elif p > ma5_val:
                    if p < today_open or p_chg < 0: trend_status = "📉 <b>[약세권 음봉 밀림]</b> 20일선 아래에서 5일선 위에 턱걸이 중이나 음봉으로 밀리는 중"
                    else: trend_status = "🌱 <b>[단기 바닥 반등]</b> 20일선 아래에서 현재가가 5일선 위로 고개를 드는 중"
                else:
                    trend_status = "📉 <b>[하락 추세 심화]</b> 20일선 아래에서 단기 생명선(5일선)마저 붕괴! 하방 위험 증가"
            else:
                trend_status = "⚖️ <b>[추세 혼조]</b> 방향 탐색 중"

            def generate_ma_hierarchy(current_price):
                ma_dict = {"120일": ma120_val, "60일": ma60_val, "20일": mid_line, "5일": ma5_val, "현재가": current_price}
                sorted_items = sorted(ma_dict.items(), key=lambda x: x[1], reverse=True)
                hierarchy_parts = [f'<span style="color:#ff6600; font-weight:bold;">현재가({current_price:{fmt_p}}{currency})</span>' if name == "현재가" else f"{name}" for name, _ in sorted_items]
                hierarchy_str = " > ".join(hierarchy_parts)
                if ma5_val < mid_line < ma60_val < ma120_val: comment = "*(대세 역배열 저항 압박)*"
                elif ma5_val > mid_line > ma60_val > ma120_val: comment = "*(완벽 정배열 상승 랠리)*"
                else: comment = "*(이평선 혼조세 횡보 구간)*"
                return f"&nbsp;&nbsp;&nbsp;&nbsp;<b>[이평선 층위]</b> {hierarchy_str} {comment}"

            ma_price_summary = (
                "<br>• 📌 <b>[주요 이동평균선 현황]</b><br>&nbsp;&nbsp;&nbsp;<span"
                f" style='color:#D32F2F; font-weight:bold;'>🔴 5일선: {ma5_str} (이격:"
                f" {bias_ma5:+.1f}%)</span> | <span style='color:#1976D2;'"
                f" font-weight:bold;'>🔵 20일선: {ma20_str}</span> | <span"
                f" style='color:#388E3C; font-weight:bold;'>🟢 60일선: {ma60_str}</span> |"
                f" <span style='color:#7B1FA2; font-weight:bold;'>🟣 120일선: {ma120_str}</span><br>{ma20_resist_msg}"
            ) + generate_ma_hierarchy(p)

            final_display_name = get_stock_name(symbol, is_kr)
            safe_display_name = html.escape(final_display_name)

            st.markdown("### 📊 현재주가현황")
            display_price = f"{p:{fmt_p}}{currency} (전일비: {p_diff:+{fmt_p}} / {p_chg:+.2f}%)"
            st.markdown(
                f"<div style='background-color:#f8f9fa; padding:20px; border-radius:10px; border-left:10px solid #1565C0;'>"
                f"<p style='font-size:35px; color:#1565C0; font-weight:bold; margin:0;'>{safe_display_name}</p>"
                f"<p style='font-size:30px; color:#FF4B4B; font-weight:bold; margin:10px 0 0 0;'>{display_price}</p></div>",
                unsafe_allow_html=True
            )

            c_wait, c_def, c_tgt = st.columns(3)
            with c_wait:
                wait_diff = ((p - wait_line) / wait_line) * 100 if wait_line > 0 else 0
                wait_tag = f"🎯 바닥 사정권 ({_c_short})" if (p <= wait_line * 1.03 or bb_pct_b <= 15.0) else f"바닥 상회 (위치 {bb_pct_b:.0f}%·{_c_short})"
                wait_color = "#E65100" if (p <= wait_line * 1.03 or bb_pct_b <= 15.0) else "#1565C0"
                st.markdown(
                    f"""<div class='price-card' style='border-top: 5px solid {wait_color}; margin-top: 10px;'>
                    <div style='font-size: 20px; color: #37474F;'>🎯 공략대기선 (볼린저 바닥선)</div>
                    <div style='font-size: 30px; color: {wait_color}; margin: 8px 0;'>{wait_line:{fmt_p}}{currency}</div>
                    <div style='font-size: 17px; color: {wait_color};'>{wait_tag} ({wait_diff:+.1f}%)</div>
                    </div>""", unsafe_allow_html=True
                )

            with c_def:
                def_diff = ((p - defense_line) / defense_line) * 100 if defense_line > 0 else 0
                def_status_tag = f"🏰 성벽 돌파/수성 ({_c_short})" if p >= defense_line else f"⚠️ 성벽 아래 함락 ({_c_short})"
                def_color = "#2E7D32" if p >= defense_line else "#D32F2F"
                st.markdown(
                    f"""<div class='price-card' style='border-top: 5px solid {def_color}; margin-top: 10px;'>
                    <div style='font-size: 20px; color: #37474F;'>🛡️ 성벽 (최후 방어선 / 돌파선)</div>
                    <div style='font-size: 30px; color: {def_color}; margin: 8px 0;'>{defense_line:{fmt_p}}{currency}</div>
                    <div style='font-size: 17px; color: {def_color};'>{def_status_tag} ({def_diff:+.1f}%)</div>
                    </div>""", unsafe_allow_html=True
                )

            with c_tgt:
                _real_candidates = [x for x in [defense_line, ma60_val] if x > p and x < target_price_100]
                if is_down_trend_structural and _real_candidates:
                    _disp_tgt = min(_real_candidates)
                    _disp_tgt_name = "성벽" if _disp_tgt == defense_line else "60일선"
                    _disp_diff = ((_disp_tgt - p) / p) * 100 if p > 0 else 0
                    tgt_title = f"🏆 1차 현실 목표선 (역배열 {_disp_tgt_name})"
                    tgt_val_show = _disp_tgt
                    tgt_status_tag = f"현실 여력 {_disp_diff:+.1f}% (볼린저상단 {target_price_100:{fmt_p}}{currency})"
                    tgt_color = "#E65100"
                else:
                    tgt_title = "🏆 수확 목표선 (볼린저 상단)"
                    tgt_val_show = target_price_100
                    tgt_diff = ((target_price_100 - p) / p) * 100 if p > 0 else 0
                    if is_band_riding: tgt_status_tag, tgt_color = "🌊 목표선 상방 확장 중 (밴드 라이딩)", "#6A1B9A"
                    elif p >= (target_price_100 * 0.98) or bb_pct_b >= 90.0: tgt_status_tag, tgt_color = f"🎯 목표 임박/도달 ({_c_short} 수확 구역)", "#E65100"
                    else: tgt_status_tag, tgt_color = f"상승 여력 {tgt_diff:+.1f}%", "#1565C0"

                st.markdown(
                    f"""<div class='price-card' style='border-top: 5px solid {tgt_color}; margin-top: 10px;'>
                    <div style='font-size: 20px; color: #37474F;'>{tgt_title}</div>
                    <div style='font-size: 30px; color: {tgt_color}; margin: 8px 0;'>{tgt_val_show:{fmt_p}}{currency}</div>
                    <div style='font-size: 17px; color: {tgt_color};'>{tgt_status_tag}</div>
                    </div>""", unsafe_allow_html=True
                )

            st.write("")
            is_positive_day = p >= prev_p if prev_p > 0 else False
            if is_pre_market_mode:
                _us_src = "수동 입력 시세" if manual_pre_price_str else "실시간 장외 시세"
                v_status, v_adv = (f"{us_session_label} 대기", f"🇺🇸 <b>[{us_session_label} 모드]</b> {_us_src} 반영 중이오. 정규장 외 시간대는 체결량이 얇으니 실시간 수급 차단 로직을 우회하여 타점을 판독하오.")
            elif is_positive_day:
                if is_vol_explosion: v_status, v_adv = ("광기 폭발(오버슈팅)", f"🔥 <b>[화력 폭발/광기]</b> 시간보정 강도 {vol_strength:.1f}점(실제 {v_ratio:.1f}%)! 매수세가 폭발 중이오. 윗꼬리(상투) 조심하시게.")
                elif vol_strength >= 100: v_status, v_adv = ("매집 시작(강세)", f"🚀 <b>[매집시작]</b> 시간보정 강도 {vol_strength:.1f}점! 화력이 강하게 차오르며 하락 수압을 밀어 올리고 있소.")
                elif vol_strength >= 65: v_status, v_adv = ("정상 화력(유입)", f"⚔️ <b>[정상화력]</b> 시간보정 강도 {vol_strength:.1f}점! 상승 기세가 든든하게 유지되고 있소.")
                else: v_status, v_adv = ("거래 숨고르기", f"🧊 <b>[거래 숨고르기]</b> 시간보정 강도 {vol_strength:.1f}점! 1단계 진바닥 입질 및 양봉 지지력 확인 구역이오.")
            else:
                is_basement = (rsi_val <= 38 or will_val <= -75 or bb_pct_b <= 15.0)
                if is_massive_dump: v_status, v_adv = ("대량 투매 경계", f"🚨 <b>[대량 투매 폭발/칼날 주의]</b> 시간보정 강도 {vol_strength:.1f}점! 매도 물량이 쏟아지는 칼날 구간이오. 섣부른 입질을 금하시게.")
                elif vol_strength >= 300:
                    v_status, v_adv = ("투매 절정 / 패닉셀", f"🚨 <b>[투매 절정/바닥 징후]</b> 시간보정 강도 {vol_strength:.1f}점! 지하실 패닉셀이 폭발했소!") if is_basement else ("대량 차익투매", f"🔥 <b>[대량 차익투매 경계]</b> 시간보정 강도 {vol_strength:.1f}점! 섣부른 줍줍을 금하시게.")
                elif vol_strength >= 100:
                    if is_basement: v_status, v_adv = ("바닥 물량 매집", f"🟢 <b>[바닥권 매집/손바뀜]</b> 시간보정 강도 {vol_strength:.1f}점! 투매 물량을 세력이 받아내는 방어선이오.")
                    elif is_down_trend_structural: v_status, v_adv = ("역배열 과열", f"⚠️ <b>[역배열과열]</b> 시간보정 강도 {vol_strength:.1f}점! 하락 추세 속 속임수 음봉 거래량이오.")
                    else: v_status, v_adv = ("차익 매물 출회", f"⚠️ <b>[차익매물출회]</b> 시간보정 강도 {vol_strength:.1f}점! 성벽 저항대에서 차익 매물이 출회 중이오.")
                elif vol_strength >= 65:
                    if is_basement: v_status, v_adv = ("바닥 지지 테스트", f"🛡️ <b>[바닥 지지 공방]</b> 시간보정 강도 {vol_strength:.1f}점! 냉골 구역에서 하락 방어전이 치열하오.")
                    elif not is_down_trend_v: v_status, v_adv = ("정상 눌림목 조정", f"🛡️ <b>[숨고르기조정]</b> 시간보정 강도 {vol_strength:.1f}점! 정상적인 눌림목 음봉 조정 중이오.")
                    else: v_status, v_adv = ("추세 하락 진행", f"⚠️ <b>[하락 압력]</b> 시간보정 강도 {vol_strength:.1f}점! 음봉 압력이 지속되고 있소.")
                else:
                    v_status, v_adv = ("거래량 미달 / 절벽", f"🟡 <b>[거래량 미달 / 관망]</b> 시간보정 강도 {vol_strength:.1f}점! 수급이 마르고 동력이 없으니 뇌동매매를 엄금하네.")

            st.markdown(
                f"<div class='vol-box'><div style='font-size:32px; font-weight:bold; color:#0D47A1; margin-bottom:10px;'>📊 거래량 전환: {v_status} (실시간 {v_ratio:.1f}% / 5일평균대비)</div>"
                f"<div style='font-size:18px; color:#37474F; background:#FFFFFF; padding:10px; border-radius:8px; border-left:6px solid #1976D2; margin-bottom:10px;'>{v_adv}</div>"
                f"<div style='font-size: 18px; color: #37474F; background: #FFFFFF; padding: 10px; border-radius: 8px; border-left: 6px solid #FF9800;'>🎯 <b>[호가창 잔량 공방]</b> {ob_status_msg}</div></div>",
                unsafe_allow_html=True,
            )

            # 최종 결론 문구 및 행동 강령 생성
            final_adv = f"• <b>[최종 결론]</b> <b>{sig}</b> — 현재가({p:{fmt_p}}{currency}), 5일선 이격 {bias_ma5:+.1f}%, 볼린저 위치 {bb_pct_b:.1f}%({_c_short}) 기준 판정이오."
            if is_memory_ignored and final_code in ["BOTTOM_ENTRY", "EXTREME_BOTTOM_ENTRY"]:
                final_adv += "<br><br>💡 <b style='color:#FFEB3B;'>[이수할아버지의 안내]</b> 최근 3일 내 바닥 신호가 있었소. 이미 매수하셨다면 상단 <b>[직전 1차 매수가]</b> 칸에 금액을 입력하시게!"

            _arr_name = "대세 정배열" if is_bullish else ("대세 역배열" if is_bearish else "이평선 혼조세")
            _ma5_state = f"5일선 안착({bias_ma5:+.1f}%)" if is_ma5_safe else f"5일선 이탈({bias_ma5:+.1f}%)"
            _macd_short = "정회전 가속" if is_macd_accelerating else ("정회전 둔화" if is_macd_decelerating else ("역회전 감소" if is_macd_recovering else "역회전 심화"))
            _ob_short = f" · 호가잔량비 {ob_ratio_val:.2f}배" if ob_ratio_available else ""
            _score_phrase = f"진바닥({bottom_score}/3점) · 눌림목({pullback_rebound_score}/3점) · RSI {rsi_val:.1f} · 볼린저 {bb_pct_b:.1f}%[{_c_short}]"
            _holistic_prefix = f"🔍 <b>[지표 판독 근거]</b> {regime_badge} | <b>{_arr_name}({_ma5_state})</b> | 화력(<b>{vol_strength:.1f}점·{v_status}</b>) | {_score_phrase} | 엔진(<b>{_macd_short}</b>){_ob_short}"
            _pure_body = final_adv.replace("• <b>[최종 결론]</b> ", "")
            signal_box_adv = (
                f"<div style='font-size: 1.08em; font-weight: bold; line-height: 1.5; margin-bottom: 10px;'>💡 [핵심 지침] {_pure_body}</div>"
                f"<hr style='border: 0; border-top: 1px dashed rgba(255,255,255,0.45); margin: 8px 0;'>"
                f"<div style='font-size: 0.82em; opacity: 0.9; font-weight: normal; line-height: 1.4;'>{_holistic_prefix}</div>"
            )

            if final_code in ["BOTTOM_ENTRY", "EXTREME_BOTTOM_ENTRY"]:
                action_command_msg = f"🎯 [최종 실전 행동 강령 · {market_regime}] 신규 진입자는 비중 {stage1_alloc} 이내로 '1단계 정찰병'만 가볍게 투입하시게! (2단계 기준선 5일선 {ma5_val:{fmt_p}}{currency} / 손절선 {stop_loss_price:{fmt_p}}{currency})"
            elif final_code == "DEEP_DISCOUNT_ENTRY":
                action_command_msg = f"🎯 [최종 실전 행동 강령 · {market_regime}] 직전 매수가 대비 -{drop_ratio:.1f}% 폭탄 세일 구간이오! 추가 1단계 물타기를 집행하되 손절선({stop_loss_price:{fmt_p}}{currency})을 엄수하시게."
            elif final_code == "ESCAPE_BUY":
                action_command_msg = f"🎯 [최종 실전 행동 강령 · {market_regime}] 5일선({ma5_val:{fmt_p}}{currency}) 양봉 안착 확인! 신규 및 1단계 소량 보유자는 총 비중 {stage2_alloc}까지 '2단계 증원 매수'를 집행하시게!"
            elif final_code == "BUY_MA20_BREAKOUT":
                action_command_msg = f"🎯 [최종 실전 행동 강령 · {market_regime}] {ma20_fail_days}일 만의 20일선({mid_line:{fmt_p}}{currency}) 첫 돌파! 20일선 지지 안착 확인 후 총 비중 {stage2_alloc} 한도 내 분할 진입을 검토하시게!"
            elif final_code in ["PULLBACK_BUY", "NEW_HIGH_PULLBACK_BUY", "SQUEEZE_BREAKOUT_ATTACK"]:
                action_command_msg = f"🎯 [최종 실전 행동 강령 · {market_regime}] 핵심 승부처이오! 신규 및 1·2단계 소량 보유자는 총 비중 {stage3_alloc}까지 '3단계 본진'을 투입하고, 기 보유자는 수확 목표선({target_price_100:{fmt_p}}{currency})까지 5일선을 타고 즐기시게!"
            elif final_code == "WAIT_MA5_BOUNCE" and eng["is_buy_hit"]:
                action_command_msg = f"🎯 [최종 실전 행동 강령 · {market_regime}] [소량 진입 허락] 5일선({ma5_val:{fmt_p}}{currency}) 위 단기 반격 구간이오! 정찰병 소량만 허용하며 5일선 이탈 시 즉각 끊어내시게."
            elif final_code == "STOP_LOSS_ALERT":
                action_command_msg = f"🎯 [최종 실전 행동 강령] 최후의 마지노선({stop_loss_price:{fmt_p}}{currency})이 무너졌소! 전량 시장가 칼손절로 계좌를 사수하시게!"
            else:
                action_command_msg = f"🎯 [최종 실전 행동 강령 · {market_regime}] 신규 진입 및 무리한 추매 전면 금지! 안전마진과 양봉 지지 확인 전까지 현금을 100% 사수하며 대기하시게. (손절 기준선: {stop_loss_price:{fmt_p}}{currency})"

            st.markdown(
                f"<div class='signal-box' style='background-color: {col};'>"
                f"<div class='signal-text'>{sig}</div>"
                f"<div class='signal-subtext'>{signal_box_adv}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

            # 보유자 가이드 및 4대 보조지표 박스 렌더링
            if user_avg_price > 0:
                profit_rate = ((p - user_avg_price) / user_avg_price) * 100
                holder_guide_msg = f"• <b>[보유자 현황 (평단가: {user_avg_price:{fmt_p}}{currency} / 수익률: {profit_rate:+.2f}%)]</b><br>• <b>방어 기준:</b> 5일선({ma5_val:{fmt_p}}{currency}) 지지 확인 및 마지노선({stop_loss_price:{fmt_p}}{currency}) 엄수.<br>• <b>수확 목표:</b> 상단 목표선({target_price_100:{fmt_p}}{currency}) 도달 시 분할 수확."
            else:
                holder_guide_msg = f"현재 미보유(또는 평단가 미입력) 상태이오. 성벽({defense_line:{fmt_p}}{currency}) 및 5일선 안착 여부를 확인하며 위 행동 강령대로 움직이시게. (★ <b>{stop_loss_label}</b>)"

            ma5_guide_text = f"현재가({p:{fmt_p}}{currency})는 5일선({ma5_val:{fmt_p}}{currency}) 대비 <b>{bias_ma5:+.1f}%</b> 위치에 있소."
            def_status = f"성벽({defense_line:{fmt_p}}{currency}) 대비 {'상단 안착 돌파' if p >= defense_line else '하단 공방'} 상태이며, 1차 목표선은 {target_price_100:{fmt_p}}{currency}이오."
            indicator_verify_text = f"{ma_price_summary}<br>• <b>[추세 정밀 판독]:</b> {trend_status}<br>• <b>[지표 연산]:</b> 진바닥 <b>{bottom_score}/3점</b> | 눌림목 <b>{pullback_rebound_score}/3점</b>{squeeze_info_str}"
            macd_strategy_msg = f"<b>엔진 상태:</b> {'정회전 가속 🔥' if is_macd_accelerating else ('정회전 둔화 ⚠️' if is_macd_decelerating else ('역회전 감소 🌤️' if is_macd_recovering else '역회전 심화 ⚙️'))} (MACD 추세 연동)"

            st.markdown(
                f"""<div class='trend-card'><div class='trend-title'>⚔️ 실전 필살 대응 전략</div><div style='margin-bottom: 20px;'><span style='color: #1565C0; font-weight: 900; font-size: 24px;'>1. 단기 생명선(5일선) 사수</span><br><span style='color: #333333; font-weight: bold; font-size: 20px;'>{ma5_guide_text}</span></div><div style='margin-bottom: 20px;'><span style='color: #1565C0; font-weight: 900; font-size: 24px;'>2. 성벽 사수 및 공방 확인</span><br><span style='color: #333333; font-weight: bold; font-size: 20px;'>{def_status}</span></div><div style='margin-bottom: 20px;'><span style='color: #1565C0; font-weight: 900; font-size: 24px;'>3. 중장기 추세 진단 및 지표 동조 현황</span><br><span style='color: #333333; font-weight: bold; font-size: 20px;'>{indicator_verify_text}</span></div><div style='margin-bottom: 20px;'><span style='color: #1565C0; font-weight: 900; font-size: 24px;'>4. 엔진(MACD) 확인</span><br><span style='color: #333333; font-weight: bold; font-size: 20px;'>{macd_strategy_msg}</span></div><div style='margin-bottom: 25px;'><span style='color: #D32F2F; font-weight: 900; font-size: 24px;'>5. 🛡️ [보유자 전용] 실전 행동 가이드</span><br><span style='color: #2E7D32; font-weight: bold; font-size: 20px;'>👉 {holder_guide_msg}</span></div><hr style='border:1px solid #FFEBEE; margin: 20px 0;'><div class='final-msg'>{action_command_msg}</div></div>""",
                unsafe_allow_html=True,
            )

            st.divider()

            i1, i2 = st.columns(2)
            with i1:
                bb_full_diag = f"📍 <b>[볼린저 위치×캔들]: <span style='color:{bb_pos_col};'>{bb_pos_tag}</span></b><br>• <b>위치 해설:</b> {bb_pos_desc}<hr style='margin:8px 0; border:0.5px dashed #CFD8DC;'>• <b>밴드폭:</b> {bandwidth:.1f}% ({bw_diag_msg})"
                st.markdown(f"<div class='ind-box'><p class='ind-title'>Bollinger (기세/위치)</p><p style='font-size:28px; color:{bb_pos_col}; margin:10px 0;'>위치 {bb_pct_b:.1f}% <span style='font-size:18px; color:{bb_pos_col};'>({bb_pos_short})</span></p><p class='ind-diag'>{bb_full_diag}</p></div>", unsafe_allow_html=True)

            with i2:
                rsi_cross_up = (rsi_prev <= rsi_sig_prev) and (rsi_val > rsi_sig_val)
                rsi_cross_down = (rsi_prev >= rsi_sig_prev) and (rsi_val < rsi_sig_val)
                rsi_trend_tag = "🚀 골든크로스" if rsi_cross_up else ("🩸 데드크로스" if rsi_cross_down else ("▲ 정배열(상승)" if rsi_val > rsi_sig_val else "▼ 역배열(하락)"))
                rsi_trend_col = "#D32F2F" if rsi_cross_up else ("#1976D2" if rsi_cross_down else ("#E65100" if rsi_val > rsi_sig_val else "#1565C0"))
                r_status = f"• <b>현재 수치:</b> {rsi_val:.2f} (시그널 {rsi_sig_val:.2f})<br>• <b>상태 판독:</b> {'과열권 경계(70↑)' if rsi_val >= 70 else ('냉골 바닥권(38↓)' if rsi_val <= 38 else '중립·적정 온도 구간')}"
                st.markdown(f"<div class='ind-box'><p class='ind-title'>RSI (14,9 시그널)</p><p style='font-size:32px; color:#E65100; margin:10px 0;'>{rsi_val:.2f} <span style='font-size:18px; color:{rsi_trend_col};'>({rsi_trend_tag})</span></p><p class='ind-diag'>{r_status}</p></div>", unsafe_allow_html=True)

            i3, i4 = st.columns(2)
            with i3:
                will_cross_up = (will_prev <= will_sig_prev) and (will_val > will_sig_val)
                will_cross_down = (will_prev >= will_sig_prev) and (will_val < will_sig_val)
                will_trend_tag = "🚀 골든크로스" if will_cross_up else ("🩸 데드크로스" if will_cross_down else ("▲ 정배열(상승)" if will_val > will_sig_val else "▼ 역배열(하락)"))
                will_trend_col = "#D32F2F" if will_cross_up else ("#1976D2" if will_cross_down else ("#E65100" if will_val > will_sig_val else "#1565C0"))
                w_status = f"• <b>현재 수치:</b> {will_val:.2f} (시그널 {will_sig_val:.2f})<br>• <b>상태 판독:</b> {'천장 과열(-20↑)' if will_val >= -20 else ('개미 항복 바닥권(-75↓)' if will_val <= -75 else '중간 공방 지대')}"
                st.markdown(f"<div class='ind-box'><p class='ind-title'>Williams %R (14,6 시그널)</p><p style='font-size:32px; color:#E65100; margin:10px 0;'>{will_val:.2f} <span style='font-size:18px; color:{will_trend_col};'>({will_trend_tag})</span></p><p class='ind-diag'>{w_status}</p></div>", unsafe_allow_html=True)

            with i4:
                st.markdown(f"<div class='ind-box'><p class='ind-title'>MACD (추세 엔진)</p><p class='ind-diag'>{macd_strategy_msg}</p></div>", unsafe_allow_html=True)

    except Exception as e:
        st.error(f"👵 아이구! 오류: {e}")
