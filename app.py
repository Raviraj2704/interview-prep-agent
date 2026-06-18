import streamlit as st
from groq import Groq
import fitz
import os
import time
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")

def extract_text(uploaded_file):
    doc = fitz.open(stream=uploaded_file.read(), filetype="pdf")
    text = ""
    for page in doc:
        text += page.get_text()
    return text

def generate_questions(resume_text, job_description, question_type, difficulty):
    prompt = f"""You are an expert technical interviewer.
Generate exactly 10 interview questions based on resume and JD.
Question Type: {question_type}
Difficulty: {difficulty}
Resume: {resume_text}
Job Description: {job_description}
Return ONLY a numbered list of 10 questions.
Format:
1. [question]
2. [question]
...
10. [question]"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1000
    )
    return response.choices[0].message.content

def evaluate_answer(question, user_answer, resume_text, job_description):
    prompt = f"""You are an expert interviewer evaluating a fresher candidate's answer.
Question: {question}
Candidate's Answer: {user_answer}
Resume: {resume_text}
Job Description: {job_description}
Evaluate and provide:
**Score: [X/10]**
**Strengths:** [what was good]
**Weaknesses:** [what was missing]
**Better Answer:** [improved model answer]
**Tip:** [one specific tip]"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=800
    )
    return response.choices[0].message.content

def get_confidence_score(resume_text, job_description):
    prompt = f"""Analyze resume against job description.
Return ONLY this format:
**Overall Confidence Score: [X/100]**
**Technical Skills Match: [X/100]**
**Experience Match: [X/100]**
**Education Match: [X/100]**
**Soft Skills Match: [X/100]**
**Top 3 Strengths:**
1. [strength]
2. [strength]
3. [strength]
**Top 3 Weak Areas:**
1. [weakness]
2. [weakness]
3. [weakness]
**Preparation Priority:**
1. [what to study first]
2. [what to study second]
3. [what to study third]
Resume: {resume_text}
Job Description: {job_description}"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=800
    )
    return response.choices[0].message.content

def get_cheat_sheet(resume_text, job_description):
    prompt = f"""Create a one-page interview cheat sheet.
Resume: {resume_text}
Job Description: {job_description}
Format:
# Interview Cheat Sheet
## Top Skills to Highlight
- [skill]
- [skill]
- [skill]
## Key Projects to Mention
- [project with impact]
- [project with impact]
## Questions to Ask Interviewer
- [smart question]
- [smart question]
- [smart question]
## Weak Areas - Be Ready For
- [area + how to handle]
- [area + how to handle]
## Opening Statement (30 seconds)
[personalized self-introduction]
## Salary Negotiation Tip
[specific tip based on role]"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1000
    )
    return response.choices[0].message.content

def get_company_questions(resume_text, job_description, company_name):
    prompt = f"""Generate 5 company-specific interview questions for {company_name}.
Resume: {resume_text}
Job Description: {job_description}
Format each as:
**Q: [question]**
Model Answer: [answer]"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1000
    )
    return response.choices[0].message.content

def send_email_report(to_email, candidate_name, confidence, questions, cheat_sheet, company_q):
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"🎯 Your Interview Prep Report - {candidate_name}"
        msg["From"] = GMAIL_ADDRESS
        msg["To"] = to_email

        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 800px; margin: auto; padding: 20px;">
            <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; border-radius: 10px; text-align: center;">
                <h1 style="color: white; margin: 0;">🎯 Interview Prep Report</h1>
                <p style="color: white; font-size: 18px;">Prepared for: {candidate_name}</p>
            </div>

            <div style="background: #f8f9fa; padding: 20px; border-radius: 10px; margin-top: 20px;">
                <h2 style="color: #333;">📊 Confidence Score</h2>
                <pre style="white-space: pre-wrap; font-family: Arial;">{confidence}</pre>
            </div>

            <div style="background: #fff; padding: 20px; border-radius: 10px; margin-top: 20px; border: 1px solid #ddd;">
                <h2 style="color: #333;">❓ Interview Questions</h2>
                <pre style="white-space: pre-wrap; font-family: Arial;">{questions}</pre>
            </div>

            <div style="background: #f0fff4; padding: 20px; border-radius: 10px; margin-top: 20px;">
                <h2 style="color: #333;">📋 Cheat Sheet</h2>
                <pre style="white-space: pre-wrap; font-family: Arial;">{cheat_sheet}</pre>
            </div>

            <div style="background: #fff5f5; padding: 20px; border-radius: 10px; margin-top: 20px;">
                <h2 style="color: #333;">🏢 Company Specific Questions</h2>
                <pre style="white-space: pre-wrap; font-family: Arial;">{company_q}</pre>
            </div>

            <div style="text-align: center; margin-top: 30px; padding: 20px; background: #333; border-radius: 10px;">
                <p style="color: white;">Built with ❤️ by Interview Prep Agent</p>
                <p style="color: #aaa;">Good luck with your interview! 🚀</p>
            </div>
        </body>
        </html>
        """

        msg.attach(MIMEText(html, "html"))
        server = smtplib.SMTP_SSL("smtp.gmail.com", 465)
        server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_ADDRESS, to_email, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        st.error(f"Email error: {e}")
        return False

# --- UI ---
st.set_page_config(page_title="Interview Prep Agent", page_icon="🎯", layout="wide")
st.title("🎯 Interview Prep Agent")
st.markdown("Your complete AI-powered interview preparation system!")
st.divider()

with st.sidebar:
    st.header("⚙️ Setup")
    resume_file = st.file_uploader("📎 Upload Resume (PDF)", type=["pdf"])
    job_description = st.text_area("📋 Job Description", height=150, placeholder="Paste JD here...")
    company_name = st.text_input("🏢 Company Name", placeholder="e.g. TCS, Infosys...")
    candidate_name = st.text_input("👤 Your Name", placeholder="e.g. Ravi Raja")
    question_type = st.selectbox("Question Type", [
        "Mixed (Technical + HR)",
        "Technical Only",
        "HR & Behavioral Only",
        "Coding & Problem Solving"
    ])
    difficulty = st.selectbox("Difficulty", [
        "Fresher (0-1 year)",
        "Junior (1-2 years)",
        "Medium (2-4 years)"
    ])
    generate_btn = st.button("🚀 Generate All", use_container_width=True)

if generate_btn:
    if not resume_file or not job_description.strip():
        st.error("Please upload resume and paste job description!")
    else:
        resume_text = extract_text(resume_file)
        st.session_state.resume_text = resume_text
        st.session_state.job_description = job_description
        st.session_state.candidate_name = candidate_name

        tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
            "📊 Confidence Score",
            "❓ Questions",
            "🎤 Mock Interview",
            "📋 Cheat Sheet",
            "🏢 Company Questions",
            "📧 Email Report"
        ])

        with tab1:
            with st.spinner("Analyzing your profile..."):
                score = get_confidence_score(resume_text, job_description)
            st.session_state.confidence = score
            st.markdown(score)

        with tab2:
            with st.spinner("Generating questions..."):
                questions_text = generate_questions(resume_text, job_description, question_type, difficulty)
            st.session_state.questions_text = questions_text
            st.session_state.questions = [q for q in questions_text.strip().split("\n") if q.strip() and q[0].isdigit()]
            st.markdown(questions_text)
            st.download_button("📥 Download Questions", questions_text, "questions.txt")

        with tab3:
            st.markdown("### 🎤 Mock Interview Mode")
            st.info("Answer each question — AI scores and gives feedback!")
            if "questions" in st.session_state:
                if "mock_index" not in st.session_state:
                    st.session_state.mock_index = 0
                if "mock_scores" not in st.session_state:
                    st.session_state.mock_scores = []

                questions_list = st.session_state.questions

                if st.session_state.mock_index < len(questions_list):
                    current_q = questions_list[st.session_state.mock_index]
                    st.markdown(f"**Question {st.session_state.mock_index + 1}/{len(questions_list)}:**")
                    st.markdown(f"### {current_q}")

                    if st.button("⏱️ Start 2-Min Timer"):
                        with st.empty():
                            for i in range(120, 0, -1):
                                mins = i // 60
                                secs = i % 60
                                st.markdown(f"## ⏱️ {mins:02d}:{secs:02d}")
                                time.sleep(1)
                            st.markdown("## ⏰ Time's Up!")

                    user_answer = st.text_area("Your Answer:", height=150, key=f"answer_{st.session_state.mock_index}")

                    if st.button("Submit Answer ➡️"):
                        if user_answer.strip():
                            with st.spinner("Evaluating..."):
                                feedback = evaluate_answer(current_q, user_answer, resume_text, job_description)
                            st.markdown(feedback)
                            st.session_state.mock_scores.append(feedback)
                            st.session_state.mock_index += 1
                            st.rerun()
                else:
                    st.success("🎉 Mock Interview Complete!")
                    if st.button("🔄 Restart"):
                        st.session_state.mock_index = 0
                        st.session_state.mock_scores = []
                        st.rerun()

        with tab4:
            with st.spinner("Creating cheat sheet..."):
                cheat_sheet = get_cheat_sheet(resume_text, job_description)
            st.session_state.cheat_sheet = cheat_sheet
            st.markdown(cheat_sheet)
            st.download_button("📥 Download Cheat Sheet", cheat_sheet, "cheat_sheet.txt")

        with tab5:
            if company_name:
                with st.spinner(f"Getting {company_name} specific questions..."):
                    company_q = get_company_questions(resume_text, job_description, company_name)
                st.session_state.company_q = company_q
                st.markdown(company_q)
            else:
                st.info("Enter company name in sidebar!")
                st.session_state.company_q = "No company specified."

        with tab6:
            st.markdown("### 📧 Send Full Report to Email")
            st.info("Get your complete interview prep report delivered to your inbox!")
            to_email = st.text_input("📬 Your Email Address", placeholder="yourname@gmail.com")

            if st.button("📨 Send Report to My Email", use_container_width=True):
                if not to_email.strip():
                    st.error("Please enter your email!")
                else:
                    with st.spinner("Sending email..."):
                        success = send_email_report(
                            to_email,
                            candidate_name or "Candidate",
                            st.session_state.get("confidence", ""),
                            st.session_state.get("questions_text", ""),
                            st.session_state.get("cheat_sheet", ""),
                            st.session_state.get("company_q", "")
                        )
                    if success:
                        st.success(f"✅ Report sent to {to_email}!")
                        st.balloons()
                    else:
                        st.error("Failed to send email. Check your Gmail credentials in .env file.")

else:
    st.info("👈 Upload resume + paste JD in sidebar → Click Generate All!")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Features", "8")
    with col2:
        st.metric("Question Types", "4")
    with col3:
        st.metric("AI Model", "LLaMA 3.3")
    with col4:
        st.metric("Email Report", "✅ Yes")