# ai_interview_coach.py
import streamlit as st
import re
import random
import json
import os
from typing import List, Dict
from datetime import datetime
import time
import tempfile

# Try importing PDF library
try:
    import PyPDF2
    HAS_PDF = True
except ImportError:
    HAS_PDF = False

# Try importing speech recognition
try:
    import speech_recognition as sr
    HAS_SPEECH = True
except ImportError:
    HAS_SPEECH = False

# ---------------------- PAGE CONFIG ----------------------
st.set_page_config(
    page_title="AI Interview Coach",
    page_icon="🎯",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# ---------------------- USER DATABASE (JSON File) ----------------------
USER_DB_FILE = "users.json"

def load_users():
    """Load user data from JSON file."""
    if os.path.exists(USER_DB_FILE):
        try:
            with open(USER_DB_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_users(users):
    """Save user data to JSON file."""
    with open(USER_DB_FILE, 'w') as f:
        json.dump(users, f, indent=2)

def register_user(email, password):
    """Register a new user."""
    users = load_users()
    if email in users:
        return False, "Email already registered!"
    users[email] = {
        "password": password,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "attempts": 0
    }
    save_users(users)
    return True, "Registration successful!"

def login_user(email, password):
    """Authenticate a user."""
    users = load_users()
    if email not in users:
        return False, "Email not found. Please register first."
    if users[email]["password"] == password:
        users[email]["attempts"] += 1
        save_users(users)
        return True, "Login successful!"
    return False, "Incorrect password!"

# ---------------------- PDF EXTRACTION FUNCTION ----------------------
def extract_text_from_pdf(file_bytes):
    """Extract text from PDF file."""
    try:
        if not HAS_PDF:
            return None, "PyPDF2 not installed. Please install it: pip install PyPDF2"
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_file.write(file_bytes)
            tmp_file_path = tmp_file.name
        
        with open(tmp_file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
        
        if os.path.exists(tmp_file_path):
            os.unlink(tmp_file_path)
        
        if text.strip():
            return text, None
        else:
            return None, "Could not extract text from PDF. The file might be scanned or empty."
            
    except Exception as e:
        return None, f"Error reading PDF: {str(e)}"

# ---------------------- INITIALIZE SESSION STATE ----------------------
def init_session_state():
    """Initialize all session state variables."""
    if "step" not in st.session_state:
        st.session_state.step = 0
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
    if "user_email" not in st.session_state:
        st.session_state.user_email = ""
    if "resume_text" not in st.session_state:
        st.session_state.resume_text = ""
    if "questions" not in st.session_state:
        st.session_state.questions = []
    if "score" not in st.session_state:
        st.session_state.score = None
    if "remark" not in st.session_state:
        st.session_state.remark = ""
    if "evaluated" not in st.session_state:
        st.session_state.evaluated = False
    if "auth_mode" not in st.session_state:
        st.session_state.auth_mode = "login"
    if "interview_completed" not in st.session_state:
        st.session_state.interview_completed = False
    if "current_question_index" not in st.session_state:
        st.session_state.current_question_index = 0
    if "voice_recordings" not in st.session_state:
        st.session_state.voice_recordings = {}

# ---------------------- BALANCED QUESTION GENERATION ----------------------
def generate_questions_from_resume(resume_text: str) -> List[str]:
    """Generate 10 balanced interview questions based ONLY on what's in the resume."""
    lower = resume_text.lower()
    
    # Extract skills from resume
    skills = []
    skill_keywords = {
        "react": "React", "react.js": "React", "reactjs": "React",
        "angular": "Angular", "vue": "Vue.js",
        "python": "Python", "django": "Django", "flask": "Flask",
        "java": "Java", "spring": "Spring Boot",
        "javascript": "JavaScript", "typescript": "TypeScript",
        "html": "HTML", "css": "CSS", "sass": "SASS",
        "sql": "SQL", "mysql": "MySQL", "postgresql": "PostgreSQL",
        "mongodb": "MongoDB", "firebase": "Firebase",
        "aws": "AWS", "azure": "Azure", "gcp": "GCP",
        "docker": "Docker", "kubernetes": "Kubernetes",
        "git": "Git", "github": "GitHub", "gitlab": "GitLab",
        "node": "Node.js", "node.js": "Node.js", "nodejs": "Node.js"
    }
    
    for key, value in skill_keywords.items():
        if key in lower:
            skills.append(value)
    
    seen = set()
    skills = [x for x in skills if not (x in seen or seen.add(x))]
    
    # Detect coding languages
    coding_languages = []
    lang_keywords = {
        "python": "Python", "django": "Python", "flask": "Python",
        "java": "Java", "spring": "Java",
        "javascript": "JavaScript", "typescript": "TypeScript",
        "react": "JavaScript", "angular": "JavaScript", "vue": "JavaScript",
        "node": "JavaScript", "node.js": "JavaScript", "nodejs": "JavaScript",
        "c++": "C++", "c#": "C#", "php": "PHP", "ruby": "Ruby",
        "swift": "Swift", "kotlin": "Kotlin", "go": "Go"
    }
    
    for key, value in lang_keywords.items():
        if key in lower and value not in coding_languages:
            coding_languages.append(value)
    
    # Generate 10 questions
    all_questions = []
    
    # 3 Technical questions
    if skills:
        all_questions.append(f"What's your experience with {skills[0]}? Can you explain a project where you used it?")
        if len(skills) > 1:
            all_questions.append(f"How do you use {skills[0]} and {skills[1]} together in your projects?")
        else:
            all_questions.append(f"What are the key features of {skills[0]} that you find most useful?")
        all_questions.append("Describe a technical problem you faced and how you solved it.")
    else:
        all_questions.append("What technical skills do you have?")
        all_questions.append("Describe a technical project you worked on.")
        all_questions.append("How do you approach learning new technologies?")
    
    # 2 Coding questions
    if coding_languages:
        lang = coding_languages[0]
        all_questions.append(f"Write a simple function in {lang} to check if a number is even or odd.")
        if len(coding_languages) > 1:
            lang2 = coding_languages[1]
            all_questions.append(f"Write a simple function in {lang2} to reverse a string.")
        else:
            all_questions.append(f"Write a simple function in {lang} to find the maximum number in a list.")
    else:
        all_questions.append("Write a simple function to check if a number is even or odd in your preferred language.")
        all_questions.append("Write a function to reverse a string in your preferred language.")
    
    # 3 HR questions
    hr_questions = [
        "Why did you choose this field? What do you enjoy about it?",
        "Where do you see yourself in 5 years? What are your career goals?",
        "How do you handle feedback or criticism at work?"
    ]
    all_questions.extend(hr_questions)
    
    # 2 Personality questions
    personality_questions = [
        "What are your strengths and weaknesses?",
        "How do you handle stress and pressure at work?"
    ]
    all_questions.extend(personality_questions)
    
    # Ensure exactly 10 questions
    if len(all_questions) > 10:
        all_questions = all_questions[:10]
    elif len(all_questions) < 10:
        extra_hr = [
            "What motivates you to do your best work?",
            "How do you prioritize your tasks when you have multiple deadlines?",
            "What do you look for in a company culture?"
        ]
        while len(all_questions) < 10:
            for q in extra_hr:
                if q not in all_questions:
                    all_questions.append(q)
                    if len(all_questions) >= 10:
                        break
    
    return all_questions

def evaluate_answers(questions: List[Dict]) -> tuple:
    """Evaluate answers and return (score, remarks)."""
    total_score = 0
    per_question_remarks = []
    
    for idx, q in enumerate(questions):
        ans = q.get("answer", "").strip()
        score = 0
        
        if not ans or len(ans) < 5:
            score = 0
        else:
            if len(ans) > 100:
                score += 4
            elif len(ans) > 60:
                score += 3
            elif len(ans) > 30:
                score += 2
            elif len(ans) > 15:
                score += 1
            
            keywords = [
                "experience", "project", "team", "skill", "work",
                "develop", "create", "design", "help", "learn",
                "achieve", "solve", "improve", "manage", "lead",
                "code", "function", "program", "debug", "test"
            ]
            bonus = 0
            for kw in keywords:
                if kw in ans.lower():
                    bonus += 0.4
            score += min(bonus, 5)
            
            if "example" in ans.lower():
                score += 0.5
            if any(word in ans.lower() for word in ["first", "second", "third", "finally", "then"]):
                score += 0.5
            if "because" in ans.lower() or "since" in ans.lower():
                score += 0.5
            
            score = min(10, max(0, score))
        
        total_score += score
        per_question_remarks.append(f"Q{idx+1}: {score:.1f}/10")
    
    average = total_score / len(questions)
    final_score = round(average, 1)
    
    if final_score >= 8:
        remark = "🌟 Excellent! You gave clear, detailed, and well-structured answers. Great job!"
    elif final_score >= 7:
        remark = "👏 Very good! Your answers were clear and informative. Try adding a bit more detail."
    elif final_score >= 6:
        remark = "📈 Good job! You understood the questions well. Consider sharing more specific examples."
    elif final_score >= 4:
        remark = "📊 Good effort! Try to expand your answers and include more details."
    else:
        remark = "💪 Keep practicing! Try to write more detailed answers. Even simple experiences are valuable!"
    
    remark += "  |  " + " · ".join(per_question_remarks)
    return final_score, remark

# ---------------------- UI RENDER FUNCTIONS ----------------------
def render_auth():
    """Render Login/Register with persistent storage."""
    st.title("🎯 AI Interview Coach")
    st.markdown("*Your personal interview preparation assistant*")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔐 Login", type="primary" if st.session_state.auth_mode == "login" else "secondary", use_container_width=True):
            st.session_state.auth_mode = "login"
            st.rerun()
    with col2:
        if st.button("📝 Register", type="primary" if st.session_state.auth_mode == "register" else "secondary", use_container_width=True):
            st.session_state.auth_mode = "register"
            st.rerun()
    
    st.divider()
    
    if st.session_state.auth_mode == "login":
        with st.form("login_form"):
            email = st.text_input("📧 Email")
            password = st.text_input("🔒 Password", type="password")
            submitted = st.form_submit_button("🚀 Login", type="primary")
            
            if submitted:
                if email and password:
                    success, message = login_user(email, password)
                    if success:
                        st.session_state.logged_in = True
                        st.session_state.user_email = email
                        st.session_state.step = 2
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.error("Please enter both email and password.")
    
    else:
        with st.form("register_form"):
            email = st.text_input("📧 Email")
            password = st.text_input("🔒 Password", type="password")
            confirm_password = st.text_input("🔒 Confirm Password", type="password")
            submitted = st.form_submit_button("📝 Create Account", type="primary")
            
            if submitted:
                if not email or not password:
                    st.error("Please enter both email and password.")
                elif password != confirm_password:
                    st.error("Passwords do not match!")
                elif len(password) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    success, message = register_user(email, password)
                    if success:
                        st.success(message)
                        st.info("Please switch to Login to access your account.")
                        st.session_state.auth_mode = "login"
                        st.rerun()
                    else:
                        st.error(message)

def render_upload():
    """Render Upload Resume step with PDF support."""
    st.title("📄 Upload Your Resume")
    st.markdown(f"Welcome, **{st.session_state.user_email}**! 👋")
    st.markdown("Paste your resume text or upload a file.")
    
    if HAS_PDF:
        st.caption("✅ PDF support available - you can upload PDF files!")
    else:
        st.warning("⚠️ PyPDF2 not installed. PDF upload will not work. Please install: `pip install PyPDF2`")
        st.info("💡 For now, you can paste your resume text manually.")
    
    uploaded_file = st.file_uploader("Choose a file", type=["txt", "pdf", "md"])
    
    if uploaded_file is not None:
        try:
            file_type = uploaded_file.type
            file_bytes = uploaded_file.getvalue()
            
            if file_type == "application/pdf":
                with st.spinner("Extracting text from PDF..."):
                    text, error = extract_text_from_pdf(file_bytes)
                    if text:
                        st.session_state.resume_text = text
                        st.success(f"✅ PDF loaded! Extracted {len(text)} characters from the document.")
                        with st.expander("📄 Preview extracted text"):
                            st.text(text[:500] + "..." if len(text) > 500 else text)
                    else:
                        st.error(f"❌ {error}")
                        st.info("💡 Please paste your resume content manually in the text area below.")
            else:
                try:
                    content = uploaded_file.read().decode("utf-8")
                    st.session_state.resume_text = content
                    st.success(f"✅ File '{uploaded_file.name}' loaded successfully!")
                except Exception as e:
                    st.error(f"Error reading file: {e}")
                    st.info("💡 Please paste your resume content manually in the text area below.")
                    
        except Exception as e:
            st.error(f"Error processing file: {e}")
            st.info("💡 Please paste your resume content manually in the text area below.")
    
    resume_input = st.text_area(
        "✏️ Or paste your resume content",
        height=200,
        value=st.session_state.resume_text,
        key="resume_text_area",
        placeholder="Paste your resume content here..."
    )
    if resume_input:
        st.session_state.resume_text = resume_input
    
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("🚪 Logout", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
    
    with col2:
        if st.button("📋 Preview Resume", type="primary", use_container_width=True):
            if st.session_state.resume_text and len(st.session_state.resume_text.strip()) > 10:
                st.session_state.step = 3
                st.rerun()
            else:
                st.error("Please provide resume content (at least 10 characters).")

def render_preview():
    """Render Resume Preview step."""
    st.title("📋 Resume Preview")
    st.markdown("Review your resume before generating questions.")
    
    with st.container(border=True):
        st.text_area(
            "Resume Content",
            value=st.session_state.resume_text,
            height=250,
            key="preview_text",
            disabled=True
        )
    
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        if st.button("⬅️ Back", use_container_width=True):
            st.session_state.step = 2
            st.rerun()
    
    with col2:
        if st.button("🔄 Edit", use_container_width=True):
            st.session_state.step = 2
            st.rerun()
    
    with col3:
        if st.button("🎯 Generate 10 Questions", type="primary", use_container_width=True):
            if st.session_state.resume_text:
                questions = generate_questions_from_resume(st.session_state.resume_text)
                st.session_state.questions = [{"question": q, "answer": ""} for q in questions]
                st.session_state.current_question_index = 0
                st.session_state.voice_recordings = {}
                st.session_state.step = 4
                st.rerun()
            else:
                st.error("No resume text found.")

def render_questions():
    """Render Questions step with voice and typing options."""
    st.title("🎤 Interview Questions")
    st.markdown(f"Welcome, **{st.session_state.user_email}**! 👋")
    
    if not HAS_SPEECH:
        st.warning("⚠️ Speech recognition not available. Install it: `pip install SpeechRecognition`")
        st.info("💡 You can still type your answers below.")
    
    st.info("🎯 **Choose how you want to answer:** Speak (🎤) or Type (⌨️)")
    
    total_questions = len(st.session_state.questions)
    current_idx = st.session_state.current_question_index
    
    progress = (current_idx) / total_questions if total_questions > 0 else 0
    st.progress(progress)
    st.caption(f"Question {current_idx + 1} of {total_questions}")
    
    categories = ["Technical", "Technical", "Technical", "Coding", "Coding", "HR", "HR", "HR", "Personality", "Personality"]
    if current_idx < len(categories):
        st.caption(f"📌 Category: **{categories[current_idx]}**")
    
    if current_idx < total_questions:
        q = st.session_state.questions[current_idx]
        
        with st.container(border=True):
            st.markdown(f"### Question {current_idx + 1}:")
            st.markdown(f"**{q['question']}**")
            
            st.markdown("---")
            
            # Two columns for voice and typing
            col_voice, col_type = st.columns(2)
            
            # === VOICE COLUMN ===
            with col_voice:
                st.markdown("### 🎤 Speak Your Answer")
                st.caption("Click the microphone below and speak clearly")
                
                if HAS_SPEECH:
                    # Streamlit native audio input
                    audio_value = st.audio_input(
                        "Record your answer",
                        key=f"audio_input_{current_idx}",
                        label_visibility="collapsed"
                    )
                    
                    if audio_value:
                        with st.spinner("🔄 Transcribing your speech..."):
                            try:
                                with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp_file:
                                    tmp_file.write(audio_value.getvalue())
                                    tmp_path = tmp_file.name
                                
                                recognizer = sr.Recognizer()
                                with sr.AudioFile(tmp_path) as source:
                                    audio_data = recognizer.record(source)
                                    transcribed_text = recognizer.recognize_google(audio_data)
                                    
                                    st.session_state.questions[current_idx]["answer"] = transcribed_text
                                    st.session_state.voice_recordings[current_idx] = {
                                        "timestamp": datetime.now().strftime("%H:%M:%S"),
                                        "length": len(transcribed_text)
                                    }
                                    
                                    if os.path.exists(tmp_path):
                                        os.unlink(tmp_path)
                                    
                                    st.success(f"✅ Voice answer recorded!")
                                    st.rerun()
                                    
                            except sr.UnknownValueError:
                                st.error("❌ Could not understand audio. Please speak clearly and try again.")
                            except sr.RequestError:
                                st.error("❌ Internet connection required for speech recognition.")
                            except Exception as e:
                                st.error(f"❌ Error: {str(e)}")
                                if os.path.exists(tmp_path):
                                    os.unlink(tmp_path)
                else:
                    st.error("❌ SpeechRecognition not installed. Please run: pip install SpeechRecognition")
                    st.info("💡 Please use the typing option on the right.")
                
                # Show current voice answer
                current_answer = st.session_state.questions[current_idx].get("answer", "")
                if current_answer and current_idx in st.session_state.voice_recordings:
                    st.success(f"🎤 Voice answer: {current_answer}")
            
            # === TYPING COLUMN ===
            with col_type:
                st.markdown("### ⌨️ Type Your Answer")
                st.caption("Type your answer in the box below")
                
                answer = st.text_area(
                    "Type your answer:",
                    value=q.get("answer", "") if current_idx not in st.session_state.voice_recordings else "",
                    height=180,
                    key=f"type_answer_{current_idx}",
                    placeholder="Type your answer here...",
                    label_visibility="collapsed"
                )
                
                if answer and answer.strip():
                    st.session_state.questions[current_idx]["answer"] = answer
                    if current_idx in st.session_state.voice_recordings:
                        del st.session_state.voice_recordings[current_idx]
                    st.success("✅ Answer saved!")
        
        # Show current answer summary
        current_answer = st.session_state.questions[current_idx].get("answer", "")
        if current_answer:
            st.info(f"📝 Current answer: {current_answer[:100]}..." if len(current_answer) > 100 else f"📝 Current answer: {current_answer}")
        
        # Navigation buttons
        col1, col2 = st.columns(2)
        with col1:
            if current_idx > 0:
                if st.button("⬅️ Previous Question", use_container_width=True):
                    st.session_state.current_question_index -= 1
                    st.rerun()
        
        with col2:
            if current_idx < total_questions - 1:
                if st.button("Next Question ➡️", type="primary", use_container_width=True):
                    current_answer = st.session_state.questions[current_idx].get("answer", "").strip()
                    if current_answer and len(current_answer) > 3:
                        st.session_state.current_question_index += 1
                        st.rerun()
                    else:
                        st.error("⚠️ Please provide an answer before proceeding.")
            else:
                if st.button("✅ Submit All Answers", type="primary", use_container_width=True):
                    all_answered = all(q.get("answer", "").strip() for q in st.session_state.questions)
                    if all_answered:
                        st.session_state.step = 5
                        st.rerun()
                    else:
                        missing = sum(1 for q in st.session_state.questions if not q.get("answer", "").strip())
                        st.error(f"⚠️ Please answer {missing} question(s) before submitting.")
    else:
        if st.button("✅ Evaluate Answers", type="primary"):
            st.session_state.step = 5
            st.rerun()

def render_evaluate():
    """Render evaluation step."""
    st.title("⚡ Evaluating Your Answers...")
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    steps = ["Analyzing your answers...", "Checking technical depth...", "Evaluating responses...", "Generating feedback...", "Almost done!"]
    for i, text in enumerate(steps):
        status_text.text(text)
        progress_bar.progress((i + 1) * 20)
        time.sleep(0.4)
    
    questions = st.session_state.questions
    score, remark = evaluate_answers(questions)
    st.session_state.score = score
    st.session_state.remark = remark
    st.session_state.evaluated = True
    
    st.success("✅ Evaluation complete!")
    
    if st.button("📊 View Score & Remarks", type="primary"):
        st.session_state.step = 6
        st.rerun()

def render_score():
    """Render Score and Remarks step."""
    st.title("🏆 Interview Results")
    st.markdown(f"Thank you for completing the interview, **{st.session_state.user_email}**! 🎉")
    
    score = st.session_state.score
    remark = st.session_state.remark
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown(
            f"""
            <div style="text-align: center; padding: 2rem; border-radius: 1rem; background: #f0f8ff; border: 2px solid #1f5f9e;">
                <h1 style="font-size: 5rem; margin: 0; color: #1f5f9e;">{score}/10</h1>
                <p style="font-size: 1.2rem; color: #4a4a4a;">Overall Score</p>
            </div>
            """,
            unsafe_allow_html=True
        )
    
    if score >= 8:
        st.balloons()
        st.success("🌟 **Excellent!** You're well-prepared for real interviews!")
    elif score >= 6:
        st.success("👍 **Good job!** Keep practicing to reach excellence.")
    elif score >= 4:
        st.warning("📈 **Keep improving!** Review the feedback below.")
    else:
        st.error("💪 **Practice more!** Use the feedback to strengthen your answers.")
    
    st.markdown("### 📝 Detailed Feedback")
    st.info(remark)
    
    categories = ["Technical", "Technical", "Technical", "Coding", "Coding", "HR", "HR", "HR", "Personality", "Personality"]
    st.markdown("### 📊 Question-wise Analysis")
    
    for idx, q in enumerate(st.session_state.questions):
        ans = q.get("answer", "")
        category = categories[idx] if idx < len(categories) else "General"
        
        with st.expander(f"Q{idx+1} [{category}]: {q['question'][:80]}..."):
            if idx in st.session_state.voice_recordings:
                st.info(f"🎤 Answered via voice at {st.session_state.voice_recordings[idx]['timestamp']}")
            else:
                st.info("⌨️ Answered via typing")
            
            st.markdown(f"**Your answer:**")
            st.write(ans if ans else "(No answer provided)")
            
            match = re.search(f"Q{idx+1}: (\\d+\\.?\\d*)/10", remark)
            if match:
                score_val = float(match.group(1))
                if score_val >= 8:
                    st.success(f"✅ Score: {score_val}/10 - Excellent!")
                elif score_val >= 6:
                    st.info(f"📊 Score: {score_val}/10 - Good")
                elif score_val >= 4:
                    st.warning(f"📈 Score: {score_val}/10 - Needs Improvement")
                else:
                    st.error(f"💡 Score: {score_val}/10 - Try to add more detail")
    
    st.markdown("---")
    st.markdown("### ✅ Interview Completed Successfully!")
    st.markdown("""
    **🎉 Congratulations on completing the AI Interview Coach!**
    
    **Question Categories Covered:**
    - 🔧 **3 Technical Questions** - Your skills and experience
    - 💻 **2 Coding Questions** - Simple programming tasks
    - 📋 **3 HR Questions** - Career goals and work style
    - 🧠 **2 Personality Questions** - Your strengths and behavior
    
    **Tips for improvement:**
    - ✅ Review the feedback for each question
    - ✅ Practice both typing and speaking your answers
    - ✅ Use specific examples from your experience
    - ✅ Structure your answers clearly
    """)
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Start New Interview", type="primary", use_container_width=True):
            st.session_state.resume_text = ""
            st.session_state.questions = []
            st.session_state.score = None
            st.session_state.remark = ""
            st.session_state.evaluated = False
            st.session_state.current_question_index = 0
            st.session_state.voice_recordings = {}
            st.session_state.step = 2
            st.rerun()
    
    with col2:
        if st.button("🚪 Logout", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

def main():
    """Main app router."""
    init_session_state()
    step = st.session_state.step
    
    with st.sidebar:
        if st.session_state.logged_in:
            st.markdown(f"### 👤 Logged in as")
            st.markdown(f"**{st.session_state.user_email}**")
            st.divider()
        
        st.markdown("### 🚀 Progress")
        if st.session_state.logged_in:
            steps = ["Login", "Upload", "Preview", "Questions", "Evaluate", "Score"]
            current = step if step <= 6 else 6
            for i, name in enumerate(steps):
                if i < current:
                    st.markdown(f"✅ {name}")
                elif i == current:
                    st.markdown(f"🔵 **{name}**")
                else:
                    st.markdown(f"⬜ {name}")
        else:
            st.markdown("🔐 **Please login to start**")
        st.divider()
        st.caption("AI Interview Coach · v2.0")
    
    if not st.session_state.logged_in:
        render_auth()
    else:
        if step == 2:
            render_upload()
        elif step == 3:
            render_preview()
        elif step == 4:
            render_questions()
        elif step == 5:
            render_evaluate()
        elif step == 6:
            render_score()

if __name__ == "__main__":
    main()