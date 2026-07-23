# OpenAI Streamlit 챗봇

`gpt-4o-mini`를 사용하는 간단한 Streamlit 챗봇입니다. API 키는 코드에 넣지 않고 Streamlit Community Cloud의 Secrets에서만 읽습니다.

## 로컬 실행

1. 의존성을 설치합니다.

   ```bash
   pip install -r requirements.txt
   ```

2. `.streamlit/secrets.toml` 파일을 만들고 아래처럼 API 키를 넣습니다. 이 파일은 Git에 올리지 마세요.

   ```toml
   OPENAI_API_KEY = "sk-..."
   ```

3. 앱을 실행합니다.

   ```bash
   streamlit run app.py
   ```

## Streamlit Community Cloud 배포

1. 이 폴더를 GitHub 저장소에 푸시합니다.
2. Streamlit Community Cloud에서 저장소를 선택하고, 메인 파일을 `app.py`로 지정합니다.
3. 앱의 **Settings → Secrets**에 아래 내용을 붙여 넣고 저장합니다.

   ```toml
   OPENAI_API_KEY = "sk-..."
   ```

API 키는 `secrets.toml`이나 코드에 커밋하지 마세요.
