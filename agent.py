import streamlit as st
import os
import re
from pypdf import PdfReader

# --- Page Page Settings ---
st.set_page_config(page_title="Offline AI Resume Matcher", layout="wide", page_icon="💼")

st.title("🤖 Offline AI Resume Screening Agent")
st.write("Apne PDF Resumes ko Job Description ke saath match karein bina internet aur bina kisi paid API ke.")

# --- System Directories ---
DOCS_FOLDER = "docs"
os.makedirs(DOCS_FOLDER, exist_ok=True)

# --- Background Processing Functions ---
def extract_text_from_pdf(file_path):
    """PDF file se saari text offline nikaalta hai."""
    text = ""
    try:
        reader = PdfReader(file_path)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    except Exception as e:
        st.error(f"Error reading file {file_path}: {e}")
    return text

def parse_skills(text_content):
    """Job Description se skills ko list mein convert karta hai."""
    skills_match = re.search(r'(?:Skills|Required Skills|Key Skills):\s*(.*)', text_content, re.IGNORECASE)
    if skills_match:
        skills_raw = skills_match.group(1)
    else:
        skills_raw = text_content
    
    # Comma, semi-colon ya new line se split karein
    skills = [s.strip() for s in re.split(r'[,;\.\n]', skills_raw) if s.strip()]
    return list(set(skills))

def match_skills(resume_text, jd_skills):
    """Resume ke andar skills dhoondhta hai bina galat matching ke."""
    matched = []
    not_matched = []
    
    for skill in jd_skills:
        escaped_skill = re.escape(skill)
        # Safe boundary checking (Taki Java, JavaScript ke andar galat match na ho)
        if '++' in skill or '#' in skill:
            pattern = rf'(?:^|[\s,;:\.()\-]){escaped_skill}(?:$|[\s,;:\.()\-])'
        else:
            pattern = rf'\b{escaped_skill}\b'
            
        if re.search(pattern, resume_text, re.IGNORECASE):
            matched.append(skill)
        else:
            not_matched.append(skill)
            
    return matched, not_matched

# --- UI Setup: Left Sidebar (Inputs) ---
st.sidebar.header("📥 Ingestion Dashboard")

# 1. Job Description Area
st.sidebar.subheader("1. Job Description Settings")
default_jd = "Job Title: Senior Backend Developer\nRequired Skills: Python, Docker, Kubernetes, AWS, PostgreSQL, CI/CD, Redis, Go"
jd_input = st.sidebar.text_area("Job Description Requirements:", value=default_jd, height=200)

# 2. File Upload Area
st.sidebar.subheader("2. Upload New Resumes (.pdf)")
uploaded_files = st.sidebar.file_uploader("Choose PDF files", type=["pdf"], accept_multiple_files=True)

if uploaded_files:
    for uploaded_file in uploaded_files:
        file_path = os.path.join(DOCS_FOLDER, uploaded_file.name)
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
    st.sidebar.success(f"{len(uploaded_files)} Resumes successfully saved to /{DOCS_FOLDER}!")

# --- Main Window Area (Processing & Output) ---
existing_resumes = [f for f in os.listdir(DOCS_FOLDER) if f.lower().endswith('.pdf')]

if not existing_resumes:
    st.info("👈 Shuru karne ke liye baayein (left) side se kuch PDF resumes upload karein.")
else:
    st.write(f"📁 **Active Document Database:** `{len(existing_resumes)}` files found in local `/docs` folder.")
    
    # Main action trigger button
    if st.button("🚀 Match Skills & Generate Report", type="primary"):
        target_skills = parse_skills(jd_input)
        
        if not target_skills:
            st.warning("⚠️ Kripya Job Description mein kuch skills zarur dalein.")
        else:
            st.write("### 📊 Live Screening Metrics")
            
            report_text = []
            report_text.append("==================================================")
            report_text.append("          OFFLINE AGENT SKILLS MATCH REPORT        ")
            report_text.append("==================================================\n")
            report_text.append(f"Target Requirements: {', '.join(target_skills)}\n")
            report_text.append("-" * 50 + "\n")
            
            # Loop through each resume and render UI component cards
            for resume_file in existing_resumes:
                path = os.path.join(DOCS_FOLDER, resume_file)
                resume_raw_text = extract_text_from_pdf(path)
                
                # Extract Candidate Name (First non-empty line fallback)
                lines = [l.strip() for l in resume_raw_text.split('\n') if l.strip()]
                candidate_name = lines[0] if lines else resume_file.replace(".pdf", "")
                
                matched, missing = match_skills(resume_raw_text, target_skills)
                score = (len(matched) / len(target_skills)) * 100 if target_skills else 0
                
                # Append to txt background file list
                report_text.append(f"CANDIDATE: {candidate_name}\nFile: {resume_file}\n✅ MATCHED: {', '.join(matched)}\n❌ MISSING: {', '.join(missing)}\nScore: {score:.1f}%\n" + "-"*50)
                
                # Display dynamic UI Cards
                with st.expander(f"👤 {candidate_name} — Match Score: {score:.1f}%"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.success(f"**✅ Matched Skills ({len(matched)}):**")
                        if matched:
                            st.write(", ".join([f"`{m}`" for m in matched]))
                        else:
                            st.caption("No matches found.")
                    with col2:
                        st.error(f"**❌ Missing Skills ({len(missing)}):**")
                        if missing:
                            st.write(", ".join([f"`{ms}`" for ms in missing]))
                        else:
                            st.caption("Perfect alignment! No skills missing.")
                            
                    st.progress(score / 100)
            
            # Save final data safely to result.txt
            with open("result.txt", "w", encoding="utf-8") as f:
                f.write("\n".join(report_text))
            
            st.success("🎉 Process Complete! Clean records have been successfully saved into your local **`result.txt`** file.")