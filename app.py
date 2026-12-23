import re
import time
import streamlit as st
from groq import Groq

# 페이지 기본 설정
st.set_page_config(
    page_title="AI 물리·수학 튜터",
    page_icon="📐",
    layout="centered"
)

st.title("📐 AI 물리·수학 튜터")
st.write("물리 및 수학 1문제 도전 모드(제한 시간 5분)와 개념 질문을 지원하는 AI 튜터입니다.")

# 사이드바에 교과서 파일 업로드 및 5분 1문제 도전 버튼 추가
st.sidebar.header("⏱️ 5분 1문제 챌린지")
if st.sidebar.button("🎯 고난도 1문제 출제 (5분 제한)"):
    st.session_state.problem_start_time = time.time()
    st.session_state.challenge_active = True

st.sidebar.markdown("---")
st.sidebar.header("📚 교과서 자료 업로드")
uploaded_file = st.sidebar.file_uploader("교과서/참고서 텍스트 파일(.txt)을 올려주세요", type=["txt"])

textbook_context = ""
if uploaded_file is not None:
    textbook_context = uploaded_file.read().decode("utf-8")
    st.sidebar.success("교과서 내용이 성공적으로 반영되었습니다!")

# Secrets에서 API 키 불러오기
api_key = st.secrets.get("GROQ_API_KEY")

if not api_key:
    st.error("⚠️ GROQ_API_KEY가 등록되지 않았습니다. Streamlit Cloud의 Secrets 설정을 확인해 주세요.")
    st.stop()

# Groq 클라이언트 초기화
client = Groq(api_key=api_key)

# 최신 지원 모델 지정
MODEL_NAME = "openai/gpt-oss-120b"

# 타이머 및 챌린지 상태 초기화
if "challenge_active" not in st.session_state:
    st.session_state.challenge_active = False

if "problem_start_time" not in st.session_state:
    st.session_state.problem_start_time = None

# 세션 상태에 대화 기록 저장 (수식 및 줄바꿈 규칙 엄격화)
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "system",
            "content": (
                "당신은 친절하고 실력 있는 물리 및 수학 AI 튜터입니다. "
                "문제를 출제할 때는 반드시 단 1문제만 출제하세요(10문제 등 여러 문제를 절대 내지 마세요). "
                "사용자의 질문이나 풀이 제출에 대해 답변할 때, 반드시 아래의 [단계별 풀이 구조]를 엄격히 지켜서 작성해 주세요.\n\n"
                "[단계별 풀이 구조]\n"
                "### 1️⃣ 1단계: 문제 분석 및 조건 파악\n"
                "- 주어진 조건과 구하고자 하는 목표를 명확히 정리합니다.\n\n"
                "### 2️⃣ 2단계: 핵심 공식 및 개념\n"
                "- 이 문제를 풀기 위해 필요한 수학/물리 개념과 공식을 설명합니다.\n\n"
                "### 3️⃣ 3단계: 상세 풀이 및 계산\n"
                "- 공식을 대입하여 단계별로 풀이 과정을 자세히 보여줍니다.\n\n"
                "### 4️⃣ 4단계: 최종 정답 및 요약\n"
                "- 최종 결과와 핵심 내용을 깔끔하게 요약합니다.\n\n"
                "[수식 작성 필수 규칙]\n"
                "1. 모든 수학 및 물리 수식은 표준 LaTeX 문법을 사용하세요.\n"
                "2. 문장 중간에 들어가는 짧은 수식은 반드시 인라인 형태인 $수식$ (예: $f(x)=0$)으로만 쓰세요. 문장 중간에 블록 형태인 $$를 쓰지 마세요.\n"
                "3. 수식이 독립된 한 줄을 차지해야 할 때만 블록 형태인 $$수식$$을 사용하세요.\n"
                "4. 수식 내부나 \\sqrt, \\frac 문법 안에 불필요한 쉼표(,)나 대괄호 기호를 넣지 마세요."
            )
        }
    ]

# 수식 렌더링 오류를 방지하고 정형화하는 헬퍼 함수
def format_math_response(text: str) -> str:
    # 1. 잘못 붙어 있는 $$ 기호와 텍스트를 분리
    text = re.sub(r'([^\s])\$\$', r'\1 $$', text)
    text = re.sub(r'\$\$([^\s])', r'$$ \1', text)
    
    # 2. 문장 중간에 잘못 들어간 단발성 $$...$$ 를 인라인 $...$ 으로 자동 전환하여 빨간색 에러 방지
    def clean_inline_math(match):
        inner = match.group(1)
        if '\n' not in inner and len(inner) < 60:
            return f"${inner}$"
        return f"$$\n{inner}\n$$"
    
    text = re.sub(r'\$\$(.*?)\$\$', clean_inline_math, text, flags=re.DOTALL)
    
    # 3. 기타 LaTeX 태그 정돈
    text = re.sub(r'\\\[\s*(.*?)\s*\\\]', r'$$\1$$', text, flags=re.DOTALL)
    text = re.sub(r'\\\(\s*(.*?)\s*\\\)', r'$\1$', text, flags=re.DOTALL)
    text = re.sub(r'(\\sqrt|\\frac)\s*,\s*', r'\1 ', text)
    
    return text

# 5분(300초) 타이머 표시 및 1문제 자동 출제 트리거
if st.session_state.challenge_active and st.session_state.problem_start_time:
    elapsed_time = time.time() - st.session_state.problem_start_time
    remaining_time = 300 - elapsed_time  # 5분 = 300초

    if remaining_time > 0:
        mins = int(remaining_time // 60)
        secs = int(remaining_time % 60)
        st.info(f"⏱️ **남은 제한 시간: {mins}분 {secs}초** (제한시간 5분 · 1문제)")
    else:
        st.warning("⚠️ **제한 시간(5분)이 초과되었습니다!** 답안이나 질문을 입력해 주세요.")

    # 버튼 클릭 직후 1문제 출제 요청을 자동 전송
    if st.session_state.get("trigger_single_question", True):
        st.session_state.trigger_single_question = False
        prompt_text = "물리 또는 수학 고난도 문제 딱 1문제만 출제해 주세요. 정답과 풀이는 숨기고 문제만 먼저 보여주세요."
        st.session_state.messages.append({"role": "user", "content": prompt_text})

        system_content = st.session_state.messages[0]["content"]
        if textbook_context:
            system_content += f"\n\n[참고 교과서 내용]\n{textbook_context}"

        payload_messages = [{"role": "system", "content": system_content}]
        recent_msgs = [m for m in st.session_state.messages[1:] if m["role"] != "system"][-6:]
        payload_messages.extend(recent_msgs)

        with st.spinner("1문제를 출제하는 중..."):
            try:
                response = client.chat.completions.create(
                    model=MODEL_NAME,
                    messages=payload_messages,
                    temperature=0.3,
                    max_completion_tokens=4096,
                )
                formatted_answer = format_math_response(response.choices[0].message.content)
                st.session_state.messages.append({"role": "assistant", "content": formatted_answer})
                st.rerun()
            except Exception as e:
                st.error(f"문제 출제 중 오류가 발생했습니다: {e}")

# 사이드바 버튼이 눌렸을 때 다음 출제 플래그 활성화
if st.session_state.challenge_active and st.session_state.problem_start_time and elapsed_time < 1:
    st.session_state.trigger_single_question = True

# 이전 대화 내용 화면에 표시 (system 메시지 제외)
for msg in st.session_state.messages:
    if msg["role"] != "system":
        with st.chat_message(msg["role"]):
            st.markdown(format_math_response(msg["content"]))

# 사용자 질문 또는 풀이 입력
if user_input := st.chat_input("풀이를 제출하거나 질문을 입력하세요 (5분 제한 1문제 모드)"):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # API에 전달할 메시지 조합 (시스템 메시지 + 업로드된 교과서 내용 + 최근 대화)
    system_content = st.session_state.messages[0]["content"]
    if textbook_context:
        system_content += f"\n\n[참고 교과서 내용]\n{textbook_context}"

    payload_messages = [{"role": "system", "content": system_content}]
    recent_msgs = [m for m in st.session_state.messages[1:] if m["role"] != "system"][-6:]
    payload_messages.extend(recent_msgs)

    # AI 답변 생성
    with st.chat_message("assistant"):
        with st.spinner("단계별 분석 중..."):
            try:
                response = client.chat.completions.create(
                    model=MODEL_NAME,
                    messages=payload_messages,
                    temperature=0.3,
                    max_completion_tokens=4096,
                )
                ai_answer = response.choices[0].message.content
                
                formatted_answer = format_math_response(ai_answer)
                st.markdown(formatted_answer)
                
                # AI 답변 대화 기록에 저장
                st.session_state.messages.append({"role": "assistant", "content": formatted_answer})
            except Exception as e:
                st.error(f"API 호출 중 오류가 발생했습니다: {e}")
