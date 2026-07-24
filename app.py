"""Streamlit chatbot with email summaries and Korean stock quotes."""

import smtplib
from email.message import EmailMessage

import streamlit as st
import yfinance as yf
from yfinance import cache as yf_cache
from openai import OpenAI


st.set_page_config(page_title="OpenAI 챗봇", page_icon="💬", layout="wide")
yf_cache.set_cache_location(".yfinance_cache")

SYSTEM_PROMPT = """당신은 친절하고 정확한 AI 어시스턴트입니다.
사용자의 언어에 맞춰 자연스럽고 간결하게 답변하세요."""

# KRX large-cap company tickers. Prices are fetched live from Yahoo Finance.
KOREA_TOP_10 = {
    "삼성전자": "005930.KS",
    "SK하이닉스": "000660.KS",
    "삼성바이오로직스": "207940.KS",
    "LG에너지솔루션": "373220.KS",
    "현대차": "005380.KS",
    "기아": "000270.KS",
    "POSCO홀딩스": "005490.KS",
    "셀트리온": "068270.KS",
    "NAVER": "035420.KS",
    "KB금융": "105560.KS",
}


def get_client() -> OpenAI | None:
    api_key = st.secrets.get("OPENAI_API_KEY")
    if not api_key:
        st.error("OPENAI_API_KEY가 설정되지 않았습니다.")
        st.info("Streamlit Community Cloud의 Settings → Secrets에 API 키를 추가해 주세요.")
        return None
    return OpenAI(api_key=api_key)


@st.cache_data(ttl=300, show_spinner=False)
def get_stock_quotes() -> list[dict[str, float | str]]:
    """Fetch the latest intraday price, falling back to the latest daily close."""
    tickers = list(KOREA_TOP_10.values())
    intraday = yf.download(
        tickers,
        period="1d",
        interval="1m",
        auto_adjust=False,
        progress=False,
        group_by="ticker",
        threads=True,
    )
    daily = yf.download(
        tickers,
        period="5d",
        interval="1d",
        auto_adjust=False,
        progress=False,
        group_by="ticker",
        threads=True,
    )
    quotes: list[dict[str, float | str]] = []
    for name, ticker in KOREA_TOP_10.items():
        try:
            daily_closes = daily[ticker]["Close"].dropna()
            intraday_closes = intraday[ticker]["Close"].dropna()
            latest = float(intraday_closes.iloc[-1]) if not intraday_closes.empty else float(daily_closes.iloc[-1])
            previous = float(daily_closes.iloc[-2])
            change = (latest - previous) / previous * 100
            quotes.append({"name": name, "price": latest, "change": change})
        except (KeyError, IndexError, TypeError):
            quotes.append({"name": name, "price": "-", "change": "-"})
    return quotes


def render_stock_ticker() -> None:
    st.caption("국내 시가총액 상위 주요 10종목 · Yahoo Finance 기준 · 장중 최근 체결가 · 5분마다 갱신")
    try:
        quotes = get_stock_quotes()
    except Exception:
        st.warning("주가 정보를 불러오지 못했습니다. 잠시 후 새로고침해 주세요.")
        return

    with st.container(horizontal=True, horizontal_alignment="left"):
        for quote in quotes:
            if quote["price"] == "-":
                label = "-"
                delta = None
            else:
                label = f"₩{quote['price']:,.0f}"
                delta = f"{quote['change']:+.2f}%"
            with st.container(border=True, width=155):
                st.metric(str(quote["name"]), label, delta)


def summarize_text(client: OpenAI, text: str) -> str:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "다음 답변을 이메일용으로 핵심만 3~5개의 한국어 불릿으로 요약하세요.",
            },
            {"role": "user", "content": text},
        ],
    )
    return response.choices[0].message.content or "요약을 생성하지 못했습니다."


def send_summary_email(recipient: str, summary: str) -> None:
    required = ("SMTP_HOST", "SMTP_PORT", "SMTP_USERNAME", "SMTP_PASSWORD")
    missing = [key for key in required if not st.secrets.get(key)]
    if missing:
        raise ValueError(f"Secrets에 SMTP 설정이 없습니다: {', '.join(missing)}")

    message = EmailMessage()
    message["Subject"] = "OpenAI 챗봇 답변 요약"
    message["From"] = st.secrets["SMTP_USERNAME"]
    message["To"] = recipient
    message.set_content(summary)

    host = st.secrets["SMTP_HOST"]
    port = int(st.secrets["SMTP_PORT"])
    username = st.secrets["SMTP_USERNAME"]
    password = st.secrets["SMTP_PASSWORD"]
    if st.secrets.get("SMTP_USE_SSL", False):
        with smtplib.SMTP_SSL(host, port) as server:
            server.login(username, password)
            server.send_message(message)
    else:
        with smtplib.SMTP(host, port) as server:
            server.starttls()
            server.login(username, password)
            server.send_message(message)


def render_email_form(client: OpenAI) -> None:
    latest_answer = next(
        (message["content"] for message in reversed(st.session_state.messages) if message["role"] == "assistant"),
        None,
    )
    if not latest_answer:
        return

    with st.expander("✉️ 마지막 답변 요약 이메일 보내기"):
        with st.form("email-summary-form"):
            recipient = st.text_input("수신 이메일", value=st.secrets.get("EMAIL_RECIPIENT", ""))
            submitted = st.form_submit_button("요약 후 이메일 발송")
        if submitted:
            if not recipient:
                st.warning("수신 이메일 주소를 입력해 주세요.")
                return
            try:
                with st.spinner("답변을 요약하고 이메일을 보내는 중입니다..."):
                    summary = summarize_text(client, latest_answer)
                    send_summary_email(recipient, summary)
                st.success(f"{recipient}로 요약 이메일을 보냈습니다.")
            except Exception as error:
                st.error("이메일 발송에 실패했습니다. SMTP 설정을 확인해 주세요.")
                st.exception(error)


def main() -> None:
    st.title("💬 OpenAI 챗봇")
    st.caption("gpt-4o-mini 기반 챗봇")
    render_stock_ticker()
    st.divider()

    if "messages" not in st.session_state:
        st.session_state.messages = []

    with st.sidebar:
        st.header("대화 설정")
        if st.button("대화 초기화", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    client = get_client()
    if client is not None:
        render_email_form(client)

    prompt = st.chat_input("메시지를 입력하세요")
    if not prompt or client is None:
        return

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            stream = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "system", "content": SYSTEM_PROMPT}, *st.session_state.messages],
                stream=True,
            )
            response = st.write_stream(stream)
        except Exception as error:
            st.error("응답을 가져오는 중 오류가 발생했습니다. API 키와 사용 한도를 확인해 주세요.")
            st.exception(error)
            return
    st.session_state.messages.append({"role": "assistant", "content": response})


if __name__ == "__main__":
    main()
