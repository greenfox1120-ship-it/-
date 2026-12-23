import re
import time
import streamlit as st
from groq import Groq

# 1. 페이지 기본 설정
st.set_page_config(
    page_title="물리친다 - AI 대학형 학습 LMS",
    page_icon="⚡",
    layout="centered"
)

# 2. 메인 타이틀 & UI 헤더
st.title("⚡ 물리친다 (Pul-i-chin-da) - LMS 포털")
st.caption("수능·모의고사 스타일 고난도 단원 1문제 챌린지 및 AI 자동 채점 시스템 (5분 제한 시간 포함)")
st.markdown("---")

# 3. 세션 상태 초기화
if "cleared_units" not in st.session_state:
    st.session_state.cleared_units = {
        "📐 [수학 1단계] 공통수학 1, 2": False,
        "📐 [수학 2단계] 대수 및 기하": False,
        "📐 [수학 3단계] 미적분 I": False,
        "📐 [수학 4단계] 미적분 II": False,
        "⚛️ [물리 1단계] 힘과 운동": False,
        "⚛️ [물리 2단계] 역학과 에너지": False,
        "⚛️ [물리 3단계] 전자기": False,
        "⚛️ [물리 4단계] 양자 및 파동": False,
    }

if "current_exam_unit" not in st.session_state:
    st.session_state.current_exam_unit = None

if "exam_questions" not in st.session_state:
    st.session_state.exam_questions = ""

if "exam_start_time" not in st.session_state:
    st.session_state.exam_start_time = None

# 4. API 키 검증 및 클라이언트 설정
api_key = st.secrets.get("GROQ_API_KEY")
if not api_key:
    st.error("⚠️ GROQ_API_KEY가 등록되지 않았습니다. Streamlit Secrets를 확인해 주세요.")
    st.stop()

client = Groq(api_key=api_key)
MODEL_NAME = "openai/gpt-oss-120b"

# 5. 사이드바 UI: 단원 퀘스트 맵 및 교과서 패치
st.sidebar.header("🎓 수강 과목 및 단원 퀘스트")
st.sidebar.write("단원을 선택하고 5분 제한 고난도 1문제에 도전하세요!")

selected_unit_to_test = st.sidebar.selectbox(
    "응시할 단원 선택",
    options=list(st.session_state.cleared_units.keys())
)

for unit, is_cleared in st.session_state.cleared_units.items():
    badge = "⭕ [CLEAR]" if is_cleared else "❌ [LOCKED]"
    st.sidebar.text(f"{badge} {unit}")

total_units = len(st.session_state.cleared_units)
cleared_count = sum(1 for v in st.session_state.cleared_units.values() if v)
progress = cleared_count / total_units

st.sidebar.progress(progress)
st.sidebar.write(f"🏆 이수율: {int(progress * 100)}% ({cleared_count}/{total_units} 단원 이수)")

st.sidebar.markdown("---")
st.sidebar.header("📚 강의 자료실 (교과서 패치)")
uploaded_file = st.sidebar.file_uploader("참고 텍스트 파일(.txt) 업로드", type=["txt", "TXT"])
textbook_context = ""
if uploaded_file is not None:
    textbook_context = uploaded_file.read().decode("utf-8", errors="replace")
    st.sidebar.success("✅ 교재 연동 완료!")

st.sidebar.markdown("---")

# 🌟 선택한 단원의 고난도 1문제 발급 버튼 (5분 제한)
if st.sidebar.button("🎯 고난도 단원 마무리 문제(1문항) 발급"):
    st.session_state.current_exam_unit = selected_unit_to_test
    st.session_state.exam_start_time = time.time()  # 5분 타이머 시작 시간 기록

    exam_gen_prompt = (
        f"**'{selected_unit_to_test}'** 단원의 **고난도 단원 마무리 문제** **딱 1문제**만 출제해 주세요.\n\n"
        "[🚨 절대 준수 사항 및 출제 규칙]\n"
        "1. 인사말, 서두, 안내 문구 등 어떠한 부가 설명도 절대 작성하지 마세요. 오직 [문제 1] 본문만 출력하세요.\n"
        "2. 여러 문제를 내지 말고 반드시 1문제만 출제하세요.\n"
        "3. 실제 수능 및 평가원 모의고사 킬러/준킬러 문항과 동일한 스타일과 난이도로 구성하세요.\n"
        "4. **문제 하단에 출처를 절대로 표기하지 마세요.**\n"
        "5. **'공통수학 1, 2'**는 미분, 적분, 함수의 극한 등 고2~고3 미적분 개념을 제외하고 다항식, 방정식/부등식, 경우의 수, 집합과 명제, 함수, 도형의 방정식 범위 내에서만 출제하세요.\n"
        "6. **'대수 및 기하'**는 지수·로그, 삼각함수, 수열, 벡터, 이차곡선으로 한정합니다.\n"
        "7. **'미적분 I'**은 함수의 극한/연속과 다항함수의 미분/적분으로 한정합니다.\n"
        "8. **'미적분 II'**는 초월함수의 미분과 적분으로 한정합니다.\n\n"
        "[수식 작성 규칙]\n"
        "- 모든 수식은 표준 LaTeX(`$`, `$$`)를 사용하고 대괄호 `[...]`나 일반 괄호 `(...)`로 감싸지 마세요.\n"
        "- 정답 및 해설은 포함하지 마세요."
    )
    if textbook_context:
        exam_gen_prompt += f"\n\n[참고 교과서 내용]\n{textbook_context[:4000]}"

    with st.spinner(f"⚡ '{selected_unit_to_test}' 고난도 1문제를 출제하는 중입니다..."):
        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": "당신은 명쾌한 수능 출제 위원 AI입니다. 인사말과 출처 없이 [문제 1] 1문항만 출력하며, 수식은 반드시 LaTeX($ 또는 $$)를 사용하세요."},
                    {"role": "user", "content": exam_gen_prompt}
                ],
                temperature=0.3,
                max_completion_tokens=4096,
            )
            st.session_state.exam_questions = response.choices[0].message.content
            st.rerun()
        except Exception as e:
            st.error(f"시험지 발급 중 오류 발생: {e}")

# 6. 세션 대화 히스토리 초기화
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "system",
            "content": (
                "당신은 대학 LMS 및 AI 튜터 '물리친다'입니다. "
                "모든 수식은 절대 대괄호 `[...]`로 감싸지 말고 표준 LaTeX(`$`, `$$`)로만 작성하세요. "
                "학생이 1문제 풀이를 제출하면 O/X 판정과 상세 해설을 제공하세요. "
                "정답을 맞히거나 완벽히 이해해 단원을 통과한 경우에만 응답 끝에 '[단원클리어확정]' 태그와 함께 "
                "'🎉 [합격/클리어] 이 단원을 정복했습니다!' 메시지를 포함하세요. "
                "오답이거나 불충분한 경우에는 '[단원클리어확정]' 태그를 절대 쓰지 마세요."
            )
        }
    ]

# 7. 수식 정형화 헬퍼 함수
def format_math_response(text: str) -> str:
    text = re.sub(r'\[\s*([a-zA-Z].*?)\s*\]', r'$$\1$$', text)
    text = re.sub(r'([^\s])\$\$', r'\1 $$', text)
    text = re.sub(r'\$\$([^\s])', r'$$ \1', text)

    def clean_inline_math(match):
        inner = match.group(1)
        if '\n' not in inner and len(inner) < 60:
            return f"${inner}$"
        return f"$$\n{inner}\n$$"

    text = re.sub(r'\$\$(.*?)\$\$', clean_inline_math, text, flags=re.DOTALL)
    text = re.sub(r'\\\[\s*(.*?)\s*\\\]', r'$$\1$$', text, flags=re.DOTALL)
    text = re.sub(r'\\\(\s*(.*?)\s*\\\)', r'$\1$', text, flags=re.DOTALL)
    text = re.sub(r'(\\sqrt|\\frac)\s*,\s*', r'\1 ', text)
    return text

# 8. 메인 화면: 발급된 1문제 표시 및 실시간 5분(300초) 제한 타이머 / 답안 제출
if st.session_state.current_exam_unit and st.session_state.exam_start_time:
    st.markdown(f"### 📋 [고난도 단원 마무리 1문항] `{st.session_state.current_exam_unit}`")

    elapsed_time = time.time() - st.session_state.exam_start_time
    remaining_time = max(0.0, 300.0 - elapsed_time)  # 5분 = 300초
    is_overtime = remaining_time <= 0

    timer_placeholder = st.empty()
    if not is_overtime:
        mins = int(remaining_time // 60)
        secs = int(remaining_time % 60)
        timer_placeholder.info(f"⏱️ **남은 제한 시간: {mins}분 {secs:02d}초** (제한시간 5분 · 1문항)")
    else:
        timer_placeholder.warning("⚠️ **시험 제한 시간(5분)이 초과되었습니다!** 시간 초과 사실이 채점에 함께 반영됩니다.")

    with st.container():
        st.markdown(format_math_response(st.session_state.exam_questions))

    st.markdown("---")
    st.subheader("✍️ 답안 제출 및 AI 자동 채점")
    with st.form("exam_submit_form"):
        student_answers = st.text_area("정답 및 풀이를 작성해 주세요", height=120)
        submit_button = st.form_submit_button("🚀 답안 제출 및 채점 요청")

        if submit_button:
            if not student_answers.strip():
                st.warning("⚠️ 답안을 입력해 주세요!")
            else:
                time_status = "제한 시간(5분) 초과 후 제출" if is_overtime else f"제한 시간 내 제출 (소요 {int(elapsed_time)}초)"
                grading_query = (
                    f"학생이 [{st.session_state.current_exam_unit}] 고난도 단원 마무리 1문항에 대한 답안을 제출했습니다 ({time_status}).\n"
                    f"출제된 문제와 학생 답안을 비교하여 채점(O/X)과 상세 해설을 제공하고, "
                    f"정답인 경우에만 '[단원클리어확정]' 태그와 클리어 축하 메시지를 포함해 주세요.\n\n"
                    f"[출제된 문제]\n{st.session_state.exam_questions}\n\n"
                    f"[학생 제출 답안]\n{student_answers}"
                )
                st.session_state.messages.append({"role": "user", "content": grading_query})

                with st.spinner("🔍 AI 교수자가 답안을 정밀 채점하는 중입니다..."):
                    try:
                        system_content = st.session_state.messages[0]["content"]
                        if textbook_context:
                            system_content += f"\n\n[참고 교과서 내용]\n{textbook_context[:4000]}"

                        payload = [{"role": "system", "content": system_content}]
                        payload.extend([m for m in st.session_state.messages[1:] if m["role"] != "system"][-6:])
                        response = client.chat.completions.create(
                            model=MODEL_NAME,
                            messages=payload,
                            temperature=0.3,
                            max_completion_tokens=4096,
                        )
                        raw_result = response.choices[0].message.content
                        is_cleared_now = "[단원클리어확정]" in raw_result
                        clean_result = raw_result.replace("[단원클리어확정]", "").strip()
                        result_text = format_math_response(clean_result)
                        st.session_state.messages.append({"role": "assistant", "content": result_text})

                        if is_cleared_now:
                            st.session_state.cleared_units[st.session_state.current_exam_unit] = True
                            st.session_state.current_exam_unit = None
                            st.session_state.exam_start_time = None
                            st.success("🎉 단원이 공식 클리어(⭕)되었습니다!")

                        st.rerun()
                    except Exception as e:
                        st.error(f"채점 중 오류 발생: {e}")

# 9. 대화 기록 출력
st.markdown("---")
st.subheader("💬 AI 튜터 Q&A 및 피드백 로그")
for msg in st.session_state.messages:
    if msg["role"] != "system":
        with st.chat_message(msg["role"]):
            st.markdown(format_math_response(msg["content"]))

# 10. 일반 채팅 입력
if user_input := st.chat_input("추가로 궁금한 개념이나 질문을 입력하세요!"):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    system_content = st.session_state.messages[0]["content"]
    if textbook_context:
        system_content += f"\n\n[참고 교과서 내용]\n{textbook_context[:4000]}"

    payload = [{"role": "system", "content": system_content}]
    payload.extend([m for m in st.session_state.messages[1:] if m["role"] != "system"][-6:])

    with st.chat_message("assistant"):
        with st.spinner("⚡ 튜터가 답변을 작성 중입니다..."):
            try:
                response = client.chat.completions.create(
                    model=MODEL_NAME,
                    messages=payload,
                    temperature=0.3,
                    max_completion_tokens=4096,
                )
                raw_answer = response.choices[0].message.content
                clean_answer = raw_answer.replace("[단원클리어확정]", "").strip()
                ai_answer = format_math_response(clean_answer)
                st.markdown(ai_answer)
                st.session_state.messages.append({"role": "assistant", "content": ai_answer})
            except Exception as e:
                st.error(f"오류 발생: {e}")

# 11. 시험 진행 중 1초마다 남은 시간 실시간 갱신
if st.session_state.current_exam_unit and st.session_state.exam_start_time:
    time.sleep(1)
    st.rerun()
