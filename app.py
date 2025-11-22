import streamlit as st
import pandas as pd
import os

# Configure the page
st.set_page_config(
    page_title="Databricks GENL Mock Test",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'current_sheet' not in st.session_state:
    st.session_state.current_sheet = None
if 'current_question' not in st.session_state:
    st.session_state.current_question = 0
if 'user_answers' not in st.session_state:
    st.session_state.user_answers = {}
if 'show_answers' not in st.session_state:
    st.session_state.show_answers = {}
if 'sheets_data' not in st.session_state:
    st.session_state.sheets_data = {}
if 'show_results' not in st.session_state:
    st.session_state.show_results = False

def load_excel_file(file_path):
    try:
        excel_file = pd.read_excel(file_path, sheet_name=None)
        return excel_file
    except Exception as e:
        st.error(f"Error loading Excel file: {e}")
        return None

def clean_data(value):
    if pd.isna(value) or value == '':
        return None
    return str(value).strip()

def convert_letter_answer_to_text(raw_answer, row_data):
    """
    Converts letter-based answers (e.g., 'B', 'CE') to full text.
    Only supports single-letter answers for now (radio button UI).
    Multi-select (e.g., 'CE') is skipped since UI doesn't support it.
    """
    if not raw_answer or len(raw_answer) != 1:
        return raw_answer  # fallback

    letter = raw_answer.upper()
    choice_map = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5}
    if letter in choice_map:
        col = f"Choice{choice_map[letter]}"
        if col in row_data.index:
            return clean_data(row_data[col])
    return raw_answer

def display_question(question_data, question_num, total_questions):
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.markdown(f"### Question {question_num + 1} of {total_questions}")
    
    with col2:
        progress = (question_num + 1) / total_questions
        st.progress(progress)
        st.caption(f"Progress: {question_num + 1}/{total_questions}")
    
    st.markdown(
        f"""
        <div style='
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 2rem;
            border-radius: 15px;
            margin-bottom: 2rem;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        '>
            <h3 style='margin:0; color: white; font-weight: 500;'>{question_data['Question']}</h3>
        </div>
        """, 
        unsafe_allow_html=True
    )
    
    choices = []
    for i in range(1, 7):
        choice_col = f'Choice{i}'
        if choice_col in question_data.index:
            choice_val = clean_data(question_data[choice_col])
            if choice_val:
                choices.append(choice_val)
    
    if not choices:
        st.warning("⚠️ No choices found for this question.")
        return

    question_key = f"q_{question_num}"
    current_answer = st.session_state.user_answers.get(question_key, "")

    # Resolve correct answer (handle letter → text)
    raw_answer = clean_data(question_data['Answer'])
    correct_answer = convert_letter_answer_to_text(raw_answer, question_data)
    if not correct_answer:
        correct_answer = raw_answer  # fallback

    def on_radio_change():
        selected = st.session_state.get(f"radio_{question_key}", "")
        if selected and selected in choices:
            st.session_state.user_answers[question_key] = selected
        else:
            st.session_state.user_answers.pop(question_key, None)

    # Determine index for radio
    index = 0
    if current_answer in choices:
        index = choices.index(current_answer)

    selected_option = st.radio(
        "**Select your answer:**",
        options=choices,
        index=index,
        key=f"radio_{question_key}",
        on_change=on_radio_change
    )

    # Show feedback
    user_answer = st.session_state.user_answers.get(question_key, "")
    if user_answer:
        st.markdown("<br>", unsafe_allow_html=True)
        if user_answer == correct_answer:
            st.markdown(
                """
                <div style='
                    background: #d4edda;
                    border-left: 5px solid #28a745;
                    padding: 1rem;
                    border-radius: 8px;
                    margin-top: 1rem;
                '>
                    <span style='color: #155724; font-size: 1.1rem; font-weight: 600;'>
                        ✅ Correct! Well done.
                    </span>
                </div>
                """,
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                """
                <div style='
                    background: #f8d7da;
                    border-left: 5px solid #dc3545;
                    padding: 1rem;
                    border-radius: 8px;
                    margin-top: 1rem;
                '>
                    <span style='color: #721c24; font-size: 1.1rem; font-weight: 600;'>
                        ❌ Incorrect
                    </span>
                </div>
                """,
                unsafe_allow_html=True
            )
            
            if st.session_state.show_answers.get(question_key, False):
                st.markdown(
                    f"""
                    <div style='
                        background: #d1ecf1;
                        border-left: 5px solid #0c5460;
                        padding: 1rem;
                        border-radius: 8px;
                        margin-top: 0.5rem;
                    '>
                        <span style='color: #0c5460; font-weight: 600;'>
                            💡 Correct answer: {correct_answer}
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            else:
                if st.button("🔍 Show Correct Answer", key=f"show_{question_num}"):
                    st.session_state.show_answers[question_key] = True
                    st.rerun()

def calculate_score(sheet_data):
    total_score = 0
    max_score = 0
    results = []
    
    for i in range(len(sheet_data)):
        question_data = sheet_data.iloc[i]
        question_key = f"q_{i}"
        user_answer = st.session_state.user_answers.get(question_key, "")
        raw_answer = clean_data(question_data['Answer'])
        correct_answer = convert_letter_answer_to_text(raw_answer, question_data)
        if not correct_answer:
            correct_answer = raw_answer
        
        is_correct = user_answer == correct_answer if correct_answer else False
        
        try:
            marks = float(question_data.get('Marks', 1.0))
        except:
            marks = 1.0
        
        if is_correct:
            total_score += marks
        max_score += marks
        
        results.append({
            'question': i + 1,
            'question_text': question_data['Question'],
            'user_answer': user_answer,
            'correct_answer': correct_answer,
            'is_correct': is_correct,
            'marks': marks
        })
    
    return total_score, max_score, results

def main():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
        * { font-family: 'Inter', sans-serif; }
        .main-header {
            font-size: 3rem; font-weight: 700;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            text-align: center;
            margin-bottom: 2rem;
            animation: fadeIn 1s ease-in;
        }
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(-20px); }
            to { opacity: 1; transform: translateY(0); }
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #f8f9fa 0%, #e9ecef 100%);
        }
        .stButton>button {
            border-radius: 10px; font-weight: 600; border: none;
        }
        .stRadio > div {
            background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.05);
        }
        .stProgress > div > div > div {
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        }
        </style>
    """, unsafe_allow_html=True)
    
    st.markdown('<h1 class="main-header">🧠 Databricks GENL Mock Test</h1>', unsafe_allow_html=True)
    
    # ✅ Updated file list — ensure these files exist in /data/
    excel_file_path = [
        "data/Databricks Genai Mock Test 1.xlsx",
        "data/Databricks Genai Mock Test 2.xlsx",
        "data/Databricks Practice Mock Test.xlsx",
        "data/final dump question.xlsx"
    ]
    
    if not st.session_state.sheets_data:
        with st.spinner("📚 Loading test data..."):
            combined_sheets = {}
            for path in excel_file_path:
                if not os.path.exists(path):
                    st.error(f"❌ File not found: {path}")
                    return
                sheets = load_excel_file(path)
                if sheets:
                    file_name = os.path.splitext(os.path.basename(path))[0]
                    for sheet_name, df in sheets.items():
                        combined_sheets[f"{file_name} - {sheet_name}"] = df
            if combined_sheets:
                st.session_state.sheets_data = combined_sheets
                st.success("✅ All Excel files loaded successfully!")
            else:
                st.error("❌ Failed to load Excel files.")
                return
    
    sheets_data = st.session_state.sheets_data
    
    with st.sidebar:
        st.markdown("## 🧭 Navigation")
        available_sheets = list(sheets_data.keys())
        selected_sheet = st.selectbox(
            "**Select Test Sheet:**",
            options=available_sheets,
            index=0
        )
        
        if selected_sheet != st.session_state.current_sheet:
            st.session_state.current_sheet = selected_sheet
            st.session_state.current_question = 0
            st.session_state.user_answers = {}
            st.session_state.show_answers = {}
            st.session_state.show_results = False
            st.rerun()
        
        st.markdown("---")
        current_data = sheets_data[selected_sheet]
        if 'Type' in current_data.columns:
            objective_questions = current_data[current_data['Type'] == 'Objective']
        else:
            objective_questions = current_data

        total_questions = len(objective_questions)
        if total_questions == 0:
            st.warning("No objective questions found.")
            return

        col_prev, col_next = st.columns(2)
        with col_prev:
            if st.button("⬅️ Previous", disabled=st.session_state.current_question == 0):
                st.session_state.current_question -= 1
                st.rerun()
        with col_next:
            if st.button("Next ➡️", disabled=st.session_state.current_question == total_questions - 1):
                st.session_state.current_question += 1
                st.rerun()

        st.markdown("---")
        if st.button("📊 Submit Test"):
            st.session_state.show_results = True
            st.rerun()

    # Results or question view
    if st.session_state.show_results:
        total_score, max_score, results = calculate_score(objective_questions)
        st.markdown("## 📊 Test Results")
        st.metric("Score", f"{total_score:.1f} / {max_score:.1f}")
        accuracy = (total_score / max_score * 100) if max_score > 0 else 0
        st.progress(accuracy / 100)
        st.caption(f"Accuracy: {accuracy:.1f}%")
        
        with st.expander("📝 View Detailed Results"):
            for res in results:
                color = "#d4edda" if res['is_correct'] else "#f8d7da"
                border = "#28a745" if res['is_correct'] else "#dc3545"
                icon = "✅" if res['is_correct'] else "❌"
                st.markdown(
                    f"""
                    <div style='
                        background: {color};
                        border-left: 5px solid {border};
                        padding: 1rem;
                        border-radius: 8px;
                        margin-bottom: 1rem;
                    '>
                        <strong>Q{res['question']}:</strong> {res['question_text']}<br>
                        Your answer: <strong>{res['user_answer'] or '—'}</strong><br>
                        Correct answer: <strong>{res['correct_answer']}</strong> {icon}
                    </div>
                    """,
                    unsafe_allow_html=True
                )
        if st.button("↩️ Retake Test"):
            st.session_state.current_question = 0
            st.session_state.user_answers = {}
            st.session_state.show_answers = {}
            st.session_state.show_results = False
            st.rerun()
    else:
        if st.session_state.current_question < len(objective_questions):
            question_data = objective_questions.iloc[st.session_state.current_question]
            display_question(question_data, st.session_state.current_question, len(objective_questions))
        else:
            st.info("End of test. Click 'Submit Test' in the sidebar to view results.")

if __name__ == "__main__":
    main()