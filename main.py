import streamlit as st
import streamlit.components.v1 as components

# ==========================================
# 1. 페이지 기본 설정 및 헤더
# ==========================================
st.set_page_config(
    page_title="청각 피로도 진단 프로그램",
    page_icon="🎧",
    layout="centered"
)

# 메인 타이틀 (변경된 부분)
st.title("🎧 청각 피로도 진단 프로그램")
st.write("---")

# ==========================================
# 2. 1kHz 기준음 캘리브레이션 (Web Audio API)
# ==========================================
def play_1khz_tone_html():
    html_code = """
    <div style="display: flex; align-items: center; gap: 12px; margin: 5px 0;">
        <button onclick="playTone()" style="
            background-color: #2E86C1;
            color: white;
            border: none;
            padding: 10px 18px;
            border-radius: 8px;
            font-size: 15px;
            font-weight: 600;
            cursor: pointer;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            transition: background-color 0.2s;
        " onmouseover="this.style.backgroundColor='#1B4F72'" onmouseout="this.style.backgroundColor='#2E86C1'">
            🔊 1kHz 기준 소리 재생 (1.5초)
        </button>
        <span style="font-size: 13px; color: #555;">
            평소 음악 듣는 볼륨으로 맞춘 뒤 눌러 체감 크기를 확인하세요.
        </span>
    </div>
    <script>
    function playTone() {
        const AudioContext = window.AudioContext || window.webkitAudioContext;
        if (!AudioContext) {
            alert("이 브라우저는 Web Audio API를 지원하지 않습니다.");
            return;
        }
        const ctx = new AudioContext();
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();

        osc.type = 'sine';
        osc.frequency.setValueAtTime(1000, ctx.currentTime); // 1000Hz (1kHz)

        gain.gain.setValueAtTime(0.01, ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.3, ctx.currentTime + 0.1);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 1.5);

        osc.connect(gain);
        gain.connect(ctx.destination);

        osc.start();
        osc.stop(ctx.currentTime + 1.5);
    }
    </script>
    """
    components.html(html_code, height=65)

st.subheader("1. 기준음 확인")
play_1khz_tone_html()
st.write("")

# ==========================================
# 3. 기본 정보 입력
# ==========================================
st.subheader("2. 기본 정보 입력")

col1, col2 = st.columns(2)
with col1:
    age_group = st.selectbox(
        "연령대를 선택하세요",
        ["10대 이하", "20대 ~ 30대", "40대 이상"]
    )
with col2:
    device_os = st.selectbox(
        "스마트폰 종류를 선택하세요",
        ["아이폰 (iOS)", "갤럭시 (Android)"]
    )

listening_method = st.radio(
    "청취 방식을 선택하세요",
    ["이어폰 / 헤드폰", "외부 스피커"],
    horizontal=True
)

# 조건부 UI: 이어폰/헤드폰 선택 시에만 청취 형태 표시
is_continuous = "쉬지 않고 연속으로 청취"
if listening_method == "이어폰 / 헤드폰":
    is_continuous = st.radio(
        "청취 형태를 선택하세요",
        ["쉬지 않고 연속으로 청취", "중간에 쉬면서 청취 (간헐적 청취)"],
        horizontal=True
    )

# 기기별 볼륨 선택지 독립 매핑
if device_os == "아이폰 (iOS)":
    volume_options = {
        "볼륨 25% 이하 (약 52 dB)": 52,
        "볼륨 50% 수준 (약 68 dB)": 68,
        "볼륨 75% 수준 (약 82 dB)": 82,
        "볼륨 90% 이상 (약 94 dB)": 94
    }
else:
    volume_options = {
        "볼륨 25% 이하 (약 50 dB)": 50,
        "볼륨 50% 수준 (약 65 dB)": 65,
        "볼륨 75% 수준 (약 84 dB)": 84,
        "볼륨 90% 이상 (약 96 dB)": 96
    }

col3, col4 = st.columns(2)
with col3:
    selected_vol_label = st.selectbox(
        "평소 청취 음량을 선택하세요",
        list(volume_options.keys())
    )
    base_db = volume_options[selected_vol_label]

with col4:
    listen_duration = st.number_input(
        "1회 총 청취 시간 (분)",
        min_value=10,
        max_value=480,
        value=60,
        step=10
    )

st.write("---")

# ==========================================
# 4. 청각 피로도 계산 및 결과 출력
# ==========================================
if st.button("청각 피로도 진단하기", type="primary", use_container_width=True):
    # 연령 가중치
    if "10대" in age_group:
        age_factor = 1.10
    elif "20대" in age_group:
        age_factor = 1.00
    else:
        age_factor = 0.90

    # 실질 음압 보정 (이어폰 착용 시 외이도 밀폐 +3dB)
    effective_db = base_db
    if listening_method == "이어폰 / 헤드폰":
        effective_db += 3

    # 청취 형태 가중치
    if listening_method == "이어폰 / 헤드폰" and "중간에 쉬면서" in is_continuous:
        rest_factor = 0.75
    elif listening_method == "이어폰 / 헤드폰":
        rest_factor = 1.15
    else:
        rest_factor = 1.00

    # 4단계 음량 대역별 구간선형 보정식 (스파이크 및 수치 역전 방지)
    time_ratio = listen_duration / 60.0

    if effective_db < 60:
        base_fatigue = (effective_db / 60) * 15
    elif effective_db < 75:
        base_fatigue = 15 + ((effective_db - 60) / 15) * 20
    elif effective_db < 88:
        base_fatigue = 35 + ((effective_db - 75) / 13) * 35
    else:
        base_fatigue = 70 + ((effective_db - 88) / 12) * 30

    raw_fatigue = base_fatigue * (time_ratio ** 0.8) * age_factor * rest_factor
    fatigue_score = min(max(int(round(raw_fatigue)), 0), 100)

    # 결과 출력 섹션
    st.subheader("3. 진단 결과")
    st.metric(label="현재 청각 피로도 지수", value=f"{fatigue_score} / 100 점")
    st.progress(fatigue_score / 100)

    if fatigue_score < 30:
        st.success("✅ **안전 단계**: 현재 내이 유세포에 큰 무리가 없는 양호한 상태입니다.")
        st.info("💡 **권장 휴식 가이드**: 지금처럼 적정 음량을 유지하시고, 2시간 청취 후 약 5분 정도 귀를 쉬게 해주세요.")
    elif fatigue_score < 70:
        st.warning("⚠️ **주의 단계**: 일시적 청력 손실(TTS) 유발 자극이 누적되고 있습니다.")
        st.info("💡 **권장 휴식 가이드**: 이어폰을 빼고 조용한 환경에서 **최소 15분~30분 이상** 휴식을 취하세요.")
    else:
        st.error("🚨 **위험 단계**: 영구적 청력 손실(PTS) 위험에 노출된 높은 피로 상태입니다.")
        st.info("💡 **권장 휴식 가이드**: 즉시 음향 기기 사용을 중단하고, 조용한 곳에서 **최소 45분~1시간 이상** 충분히 귀를 회복시켜 주세요.")
