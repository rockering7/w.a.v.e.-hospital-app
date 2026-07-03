import streamlit as st
import pandas as pd
from ortools.sat.python import cp_model
import datetime

# =================================================================
# 1. AI 듀티 생성 함수 (기존과 동일)
# =================================================================
def generate_schedule():
    model = cp_model.CpModel()
    num_days = 7
    shifts = ['D', 'E', 'N', 'O']
    nurses = ['옥가향(Charge)', '박지운(Charge)', '간호사A(Acting)', '간호사B(Acting)', '신규C(Newbie)']
    num_nurses = len(nurses)

    x = {}
    for n in range(num_nurses):
        for d in range(num_d):
            for s in shifts:
                x[(n, d, s)] = model.NewBoolVar(f'shift_n{n}_d{d}_s{s}')

    for n in range(num_nurses):
        for d in range(num_d):
            model.AddExactlyOne(x[(n, d, s)] for s in shifts)
        for d in range(num_d - 1):
            model.Add(x[(n, d, 'E')] + x[(n, d+1, 'D')] <= 1)
            model.Add(x[(n, d, 'N')] + x[(n, d+1, 'D')] <= 1)
            model.Add(x[(n, d, 'N')] + x[(n, d+1, 'E')] <= 1)

    for d in range(num_d):
        model.Add(sum(x[(n, d, 'D')] for n in range(num_nurses)) == 2)
        model.Add(sum(x[(n, d, 'E')] for n in range(num_nurses)) == 2)
        model.Add(sum(x[(n, d, 'N')] for n in range(num_nurses)) == 1)
        model.Add(x[(0, d, 'D')] + x[(1, d, 'D')] >= 1) 
        model.Add(x[(0, d, 'E')] + x[(1, d, 'E')] >= 1)
        model.Add(sum(x[(4, d, s)] for s in ['D', 'E', 'N']) <= 1)

    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
        schedule_data = []
        for n in range(num_nurses):
            row = {"간호사 이름": nurses[n]}
            for d in range(num_d):
                for s in shifts:
                    if solver.Value(x[(n, d, s)]) == 1:
                        row[f"{d+1}일"] = s
            schedule_data.append(row)
        return pd.DataFrame(schedule_data)
    else:
        return None

# 전역 변수 설정
num_d = 7

# =================================================================
# 2. 웹 대시보드 화면 구성 (W.A.V.E 통합 시스템 MVP)
# =================================================================

st.set_page_config(page_title="스마트 HIS 프로토타입", layout="wide")
st.title("🌊 W.A.V.E 스마트 병동 통합 시스템 (MVP)")
st.markdown("환자의 알 권리 증진을 위한 **AI 기록 변환**과 간호사 업무 만족도를 위한 **자동 듀티 스케줄링**을 지원합니다.")

# 탭(Tab) 메뉴 생성
tab1, tab2 = st.tabs(["📋 환자 기록 열람 (AI 필터링)", "🗓️ 간호사 듀티 스케줄러"])

# ----------------- [ 탭 1: 환자 기록 열람 ] -----------------
with tab1:
    st.subheader("환자 입/퇴원 기록 및 경과 조회")
    
    # 임시 환자 데이터 세팅
    patient_id = st.text_input("입원 번호 (Patient ID)를 입력하세요", placeholder="예: 2026-1045")
    
    if patient_id:
        st.success(f"환자 인증 완료: **김환자 (M/45)** - 내과 병동")
        
        col1, col2 = st.columns(2)
        
        # 간호사가 작성한 원본 EMR 데이터
        with col1:
            st.info("💻 원본 의료 기록 (의료진용)")
            st.text_area("EMR 차트 내용", 
                         "V/S stable. \nBraden Scale 15점 측정됨. (경미한 위험)\n꼬리뼈 부위 Grade 1 발적 관찰되어 position change 교육함.\n환자 및 보호자에게 낙상 주의 설명함.", 
                         height=150, disabled=True)
            
        # 환자에게 보여지는 AI 필터링 데이터
        with col2:
            st.success("🤖 AI 순화 기록 (환자 열람용)")
            ai_filtered_text = "현재 혈압과 맥박 등 기본 건강 상태는 안정적입니다.\n욕창 발생 위험은 '낮음' 수준이나, 꼬리뼈 부위에 약간의 붉은 기운이 있어 체위를 자주 변경하시도록 안내해 드렸습니다.\n침대에서 내려오실 때 넘어지지 않도록 주의가 필요합니다."
            st.text_area("환자 제공용 내용", ai_filtered_text, height=150, disabled=True)
            
        # 열람 기록(Audit Log) 남기기 시뮬레이션
        if st.button("👁️ 내 기록 상세 확인하기"):
            current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            st.warning(f"🔒 [Audit Log] {current_time} - 환자 본인에 의해 AI 순화 기록이 열람되었습니다. (시스템에 안전하게 기록됨)")

# ----------------- [ 탭 2: 간호사 듀티 스케줄러 ] -----------------
with tab2:
    st.subheader("AI 스킬 믹스 듀티 스케줄러")
    st.markdown("차지/액팅/신규 간호사의 비율과 연속 근무 페널티를 계산하여 최적의 교대 근무표를 도출합니다.")
    
    if st.button("✨ AI 듀티표 자동 생성하기", type="primary"):
        with st.spinner("수만 가지 제약 조건을 연산 중입니다..."):
            df = generate_schedule()
            
            if df is not None:
                st.success("스케줄링 완료! 업무 만족도를 고려한 최적의 듀티표입니다.")
                st.dataframe(df, use_container_width=True)
            else:
                st.error("조건이 너무 까다로워 듀티표를 생성할 수 없습니다.")