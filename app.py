"""A small Streamlit chatbot powered by OpenAI."""

import streamlit as st
from openai import OpenAI


st.set_page_config(page_title="OpenAI 챗봇", page_icon="💬")

SYSTEM_PROMPT = """당신은 친절하고 정확한 AI 어시스턴트입니다.
사용자의 언어에 맞춰 자연스럽고 간결하게 답변하세요."""


def get_client() -> OpenAI | None:
    """Create an API client from Streamlit Community Cloud Secrets."""
    api_key = st.secrets.get("OPENAI_API_KEY")
    if not api_key:
        st.error("OPENAI_API_KEY가 설정되지 않았습니다.")
        st.info("Streamlit Community Cloud의 **Settings → Secrets**에 API 키를 추가해 주세요.")
        return None
    return OpenAI(api_key=api_key)


def main() -> None:
    st.title("💬 OpenAI 챗봇")
    st.caption("gpt-4o-mini 기반 챗봇")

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

    prompt = st.chat_input("메시지를 입력하세요")
    if not prompt:
        return

    client = get_client()
    if client is None:
        return

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            stream = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    *st.session_state.messages,
                ],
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
