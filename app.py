from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.utils import secure_filename
from PyPDF2 import PdfReader
import io
import re

app = Flask(__name__)
app.secret_key = "change-me"  # needed for flash messages

# -------- PDF Extraction --------
def extract_text_from_pdf(file_storage):
    file_bytes = file_storage.read()
    reader = PdfReader(io.BytesIO(file_bytes))
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text.strip()

# -------- Domain Classification (simple heuristic AI) --------
def classify_domain(text):
    t = text.lower()

    it_keywords = [
        "python", "java", "javascript", "react", "node", "docker", "kubernetes",
        "devops", "software engineer", "frontend", "backend", "full stack",
        "data scientist", "machine learning", "ai", "cloud", "aws", "azure"
    ]
    medical_keywords = [
        "nurse", "doctor", "physician", "clinic", "hospital", "patient care",
        "mbbs", "md", "surgery", "cardiology", "pharmacy", "pharmacist",
        "diagnosis", "icu", "ot", "lab technician"
    ]

    if any(k in t for k in it_keywords):
        return "IT"
    if any(k in t for k in medical_keywords):
        return "Medical"
    return "Non-tech"

# -------- Skill Extraction (keyword-based AI) --------
SKILL_KEYWORDS = [
    # IT
    "python", "java", "c++", "c#", "javascript", "typescript", "react",
    "angular", "node.js", "django", "flask", "sql", "nosql", "mongodb",
    "postgresql", "mysql", "git", "docker", "kubernetes", "aws", "azure",
    "gcp", "machine learning", "deep learning", "data analysis",
    "html", "css",
    # Medical
    "patient care", "clinical assessment", "phlebotomy", "ecg",
    "emergency care", "icu", "ot", "pharmacology", "medical coding",
    # Generic
    "communication", "teamwork", "leadership", "problem solving",
    "project management", "time management"
]


def extract_skills(text):
    t = text.lower()
    found = set()
    for skill in SKILL_KEYWORDS:
        # simple substring match
        if skill.lower() in t:
            found.add(skill)
    # also capture uppercase acronyms like SQL, ICU more robustly
    acronyms = ["SQL", "ICU", "OT", "ECG", "AWS", "GCP"]
    for ac in acronyms:
        if re.search(r"\\b" + re.escape(ac) + r"\\b", text):
            found.add(ac)
    return sorted(found, key=lambda s: s.lower())


# -------- Feedback Generation (simple heuristic AI) --------
def generate_feedback(text, domain, skills):
    words = re.findall(r"\w+", text)
    word_count = len(words)

    strengths = []
    weaknesses = []
    improvements = []

    # Strengths
    if word_count > 300:
        strengths.append("Detailed resume with enough content to assess your profile.")
    else:
        weaknesses.append("Resume looks a bit short; consider adding more details about experience and achievements.")

    if len(skills) >= 5:
        strengths.append("Good variety of skills mentioned.")
    else:
        weaknesses.append("Skill section could be expanded with more relevant tools/technologies.")

    if re.search(r"\d+\s*(%|percent|years?|yrs)", text.lower()):
        strengths.append("Uses numbers/metrics to quantify impact or experience, which is highly effective.")

    # Domain-specific hints
    if domain == "IT":
        improvements += [
            "Add links to GitHub, portfolio, or live projects.",
            "Highlight specific technologies, frameworks, and tools used in each project.",
            "Include clear bullet points with action verbs (e.g., 'Implemented', 'Optimized', 'Designed')."
        ]
    elif domain == "Medical":
        improvements += [
            "Detail your clinical experience, including departments and responsibilities.",
            "Highlight certifications, registrations, and licenses clearly.",
            "Include any research, publications, or conference participation if applicable."
        ]
    else:  # Non-tech
        improvements += [
            "Emphasize achievements, not just responsibilities, in each role.",
            "Showcase soft skills with concrete examples (e.g., 'Led a team of 5 to...').",
            "Tailor the resume to a target role with relevant keywords."
        ]

    # Generic improvements
    improvements += [
        "Use a clean, consistent format with clear section headings (Summary, Skills, Experience, Education).",
        "Limit the resume to 1–2 pages, focusing on the most relevant experience.",
        "Ensure there are no spelling or grammatical mistakes."
    ]

    # Remove duplicates while keeping order
    def dedup(seq):
        seen = set()
        out = []
        for x in seq:
            if x not in seen:
                seen.add(x)
                out.append(x)
        return out

    return {
        "strengths": dedup(strengths),
        "weaknesses": dedup(weaknesses),
        "improvements": dedup(improvements),
    }


# -------- Routes --------
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if "resume" not in request.files:
            flash("Please upload a PDF file.")
            return redirect(url_for("index"))

        file = request.files["resume"]
        if file.filename == "":
            flash("No file selected.")
            return redirect(url_for("index"))

        if not file.filename.lower().endswith(".pdf"):
            flash("Only PDF files are supported.")
            return redirect(url_for("index"))

        filename = secure_filename(file.filename)

        try:
            text = extract_text_from_pdf(file)
        except Exception as e:
            print(e)
            flash("Could not read PDF. Please upload a valid resume PDF.")
            return redirect(url_for("index"))

        if not text:
            flash("The PDF appears to be empty or not text-based.")
            return redirect(url_for("index"))

        domain = classify_domain(text)
        skills = extract_skills(text)
        feedback = generate_feedback(text, domain, skills)

        report = {
            "filename": filename,
            "domain": domain,
            "skills": skills,
            "strengths": feedback["strengths"],
            "weaknesses": feedback["weaknesses"],
            "improvements": feedback["improvements"],
        }

        return render_template("index.html", report=report)

    return render_template("index.html", report=None)


if __name__ == "__main__":
    app.run(debug=True)
