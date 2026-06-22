import PyPDF2
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import PyPDF2
import pytesseract

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)
skills_db = [

# Programming Languages
"python","java","c","c++","c#","javascript","typescript","go","rust",
"php","ruby","kotlin","swift","r","matlab","scala","perl","dart",

# Frontend
"html","css","bootstrap","tailwind","react","angular","vue","next.js",
"redux","jquery","sass",

# Backend
"node.js","express","django","flask","spring boot","laravel","fastapi",
"asp.net","hibernate",

# Databases
"sql","mysql","postgresql","mongodb","sqlite","oracle","redis",
"firebase","cassandra","dynamodb",

# Data Science
"data science","data analysis","data visualization","statistics",
"pandas","numpy","matplotlib","seaborn","tableau","power bi",
"excel","business intelligence",

# Machine Learning
"machine learning","deep learning","artificial intelligence",
"tensorflow","keras","pytorch","scikit-learn","xgboost",
"computer vision","nlp","neural networks","opencv",
"feature engineering","data preprocessing",

# Cloud
"aws","azure","gcp","cloud computing","ec2","s3","lambda",
"cloud storage","cloud security",

# DevOps
"docker","kubernetes","jenkins","git","github","gitlab",
"ci/cd","terraform","ansible",

# Mobile Development
"android","android studio","flutter","react native",
"ios","swiftui","jetpack compose",

# Cyber Security
"cybersecurity","ethical hacking","penetration testing",
"network security","cryptography","wireshark","kali linux",
"owasp","vulnerability assessment",

# Networking
"computer networks","tcp/ip","dns","http","https","routing",
"switching","network troubleshooting",

# Operating Systems
"linux","unix","windows","shell scripting","bash",

# Software Engineering
"object oriented programming","oop","data structures",
"algorithms","design patterns","software development",
"system design","microservices","api development",

# Testing
"unit testing","selenium","pytest","junit","manual testing",
"automation testing","test cases","quality assurance",

# Soft Skills
"communication","leadership","problem solving","teamwork",
"time management","critical thinking","adaptability",
"project management","presentation skills",

# Tools
"vscode","eclipse","intellij","postman","jira","figma",
"canva","trello",

# Emerging Technologies
"blockchain","internet of things","iot","generative ai",
"chatgpt","llm","prompt engineering","rag","agentic ai"
]
def calculate_match(resume_text, jd_text):

    documents = [
        resume_text,
        jd_text
    ]

    tfidf = TfidfVectorizer()

    matrix = tfidf.fit_transform(documents)

    similarity = cosine_similarity(
        matrix[0:1],
        matrix[1:2]
    )

    score = round(
        similarity[0][0] * 100,
        2
    )

    return score
def find_missing_skills(
        resume_text,
        jd_text):

    jd_words = set(
        jd_text.lower().split()
    )

    resume_words = set(
        resume_text.lower().split()
    )

    missing = list(
        jd_words - resume_words
    )

    return missing[:20]
def extract_text(pdf_path):

    text = ""

    try:
        with open(pdf_path, "rb") as file:

            reader = PyPDF2.PdfReader(file)

            for page in reader.pages:

                page_text = page.extract_text()

                if page_text:
                    text += page_text

    except Exception as e:
        print("PyPDF Error:", e)

    if len(text.strip()) > 50:
        print("Using PyPDF2")
        return text.lower()

    print("Using OCR...")

    try:

        images = convert_from_path(
            pdf_path,
            poppler_path=r"C:\Users\anush\Downloads\Release-26.02.0-0\poppler-26.02.0\Library\bin"
        )

        for image in images:
            text += pytesseract.image_to_string(image)

    except Exception as e:
        print("OCR Error:", e)

    print("TEXT LENGTH =", len(text))

    return text.lower()
def analyze_resume(
        pdf_path,
        job_description):

    text = extract_text(pdf_path)

    found_skills = []

    for skill in skills_db:

        if skill.lower() in text.lower():
           {
               print("Found Skills:", found_skills)
           }

    score = len(found_skills) * 10

    if score > 100:
        score = 100

    match_score = calculate_match(
        text,
        job_description
    )

    missing_keywords = find_missing_skills(
        text,
        job_description
    )

    return {
        "score": score,
        "skills": found_skills,
        "match_score": match_score,
        "missing_keywords": missing_keywords
    }
