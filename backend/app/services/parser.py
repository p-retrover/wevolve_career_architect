import re
import shutil
from typing import Dict, List, Any
from pypdf import PdfReader
from io import BytesIO

# --- FAIL-SAFE IMPORTS ---
try:
    from PIL import Image
    import pytesseract
    OCR_LIBRARIES_INSTALLED = True
except ImportError:
    OCR_LIBRARIES_INSTALLED = False
    print("⚠️ WARNING: 'pytesseract' or 'Pillow' not installed. Image OCR will be disabled.")

# --- NEW: DOCX SUPPORT ---
try:
    import docx # pip install python-docx
    DOCX_INSTALLED = True
except ImportError:
    DOCX_INSTALLED = False
    print("⚠️ WARNING: 'python-docx' not installed. Word document parsing will be disabled.")

class ResumeParser:
    """
    Advanced Resume Parser supporting PDF, Images (OCR), and DOCX.
    """
    
    KNOWN_SKILLS = {
        # Programming Languages
        "python", "java", "c++", "c", "c#", "javascript", "typescript", "ruby", "php", "swift", "kotlin", "go", "rust", "scala", "r", "dart", "matlab", "perl", "shell", "bash",
        # Frontend
        "react", "angular", "vue", "vue.js", "next.js", "nuxt.js", "svelte", "jquery", "html", "css", "sass", "less", "tailwind", "bootstrap", "material ui", "redux", "webpack", "vite", "graphql",
        # Backend
        "node.js", "express", "fastapi", "django", "flask", "spring", "spring boot", "ruby on rails", "laravel", "asp.net", ".net core", "rest api", "grpc", "microservices",
        # Databases
        "sql", "mysql", "postgresql", "sqlite", "oracle", "sql server", "mongodb", "cassandra", "redis", "elasticsearch", "dynamodb", "firebase", "mariadb",
        # DevOps & Cloud
        "aws", "azure", "google cloud", "gcp", "docker", "kubernetes", "jenkins", "gitlab ci", "github actions", "circleci", "terraform", "ansible", "chef", "puppet", "linux", "unix", "nginx", "apache", "ci/cd",
        # Data Science & ML
        "machine learning", "deep learning", "artificial intelligence", "data science", "tensorflow", "pytorch", "keras", "scikit-learn", "pandas", "numpy", "matplotlib", "seaborn", "opencv", "nlp", "computer vision", "hugging face", "llm", "generative ai", "spark", "hadoop", "tableau", "power bi",
        # Tools & Others
        "git", "github", "gitlab", "bitbucket", "jira", "confluence", "trello", "slack", "agile", "scrum", "kanban", "figma", "postman", "swagger", "react native", "flutter", "android", "ios"
    }

    DEGREE_PATTERNS = [
        r'B\.?Tech', r'B\.?E\.?', r'Bachelor', r'M\.?Tech', r'M\.?E\.?',
        r'Master', r'PhD', r'MBA', r'BCA', r'MCA', r'B\.?S\.?', r'M\.?S\.?'
    ]

    # --- EXTRACTION ENGINES ---

    @staticmethod
    def extract_text_from_pdf(file_content: bytes) -> str:
        try:
            reader = PdfReader(BytesIO(file_content))
            text = ""
            for page in reader.pages:
                text += (page.extract_text() or "") + "\n"
            return text
        except Exception as e:
            print(f"⚠️ Error reading PDF: {e}")
            return ""

    @staticmethod
    def extract_text_from_docx(file_content: bytes) -> str:
        """
        Extract text from DOCX files using python-docx.
        """
        if not DOCX_INSTALLED:
            return "[SYSTEM NOTE: DOCX parsing skipped. 'python-docx' library not installed.]"
            
        try:
            doc = docx.Document(BytesIO(file_content))
            full_text = []
            for para in doc.paragraphs:
                full_text.append(para.text)
            return '\n'.join(full_text)
        except Exception as e:
            print(f"⚠️ Error reading DOCX: {e}")
            return ""

    @staticmethod
    def extract_text_from_image(file_content: bytes) -> str:
        if not OCR_LIBRARIES_INSTALLED:
            return "[SYSTEM NOTE: Image parsing failed. Missing 'pytesseract' or 'Pillow'.]"
        if not shutil.which("tesseract"):
            return "[SYSTEM NOTE: Image parsing skipped. Tesseract-OCR not installed.]"

        try:
            image = Image.open(BytesIO(file_content))
            text = pytesseract.image_to_string(image)
            return text
        except Exception as e:
            print(f"Error reading Image: {e}")
            return ""

    # --- DATA MINERS (Same as before) ---

    @staticmethod
    def extract_name(text: str) -> str:
        lines = text.split('\n')
        for line in lines[:20]: # Check first 20 lines (DOCX adds extra newlines)
            line = line.strip()
            if not line: continue
            words = line.split()
            if 2 <= len(words) <= 4:
                if all(word.replace('.', '').isalpha() for word in words):
                    if any(word[0].isupper() for word in words if word):
                        return line
        return "Candidate Name"

    @staticmethod
    def extract_emails(text: str) -> List[str]:
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        return list(set(re.findall(email_pattern, text)))

    @staticmethod
    def extract_phone(text: str) -> str:
        phone_patterns = [
            r'\+?\d{1,4}[-.\s]?\(?\d{1,3}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}',
            r'\(\d{3}\)\s*\d{3}[-.\s]?\d{4}',
            r'\d{3}[-.\s]\d{3}[-.\s]\d{4}'
        ]
        for pattern in phone_patterns:
            matches = re.findall(pattern, text)
            valid_matches = [m for m in matches if len(re.sub(r'\D', '', m)) >= 10]
            if valid_matches:
                return valid_matches[0]
        return None

    @staticmethod
    def extract_skills(text: str) -> List[str]:
        text_lower = text.lower()
        found_skills = set()
        for skill in ResumeParser.KNOWN_SKILLS:
            pattern = r'\b' + re.escape(skill) + r'\b'
            if re.search(pattern, text_lower):
                found_skills.add(skill.title())
        return sorted(list(found_skills))

    @staticmethod
    def extract_experience(text: str) -> float:
        patterns = [
            r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s*)?(?:experience|exp)',
            r'(?:experience|exp).*?(\d+)\+?\s*(?:years?|yrs?)',
        ]
        for pattern in patterns:
            matches = re.findall(pattern, text.lower())
            if matches:
                try:
                    return float(matches[0])
                except:
                    continue
        return 1.0

    @staticmethod
    def extract_education(text: str) -> Dict[str, str]:
        degree = "Not specified"
        field = "Not specified"
        
        degree_patterns = [
            r'\bB\.?Tech\b', r'\bB\.?E\b', r'\bM\.?Tech\b', r'\bM\.?E\b', 
            r'\bB\.?C\.?A\b', r'\bM\.?C\.?A\b', r'\bB\.?Sc\b', r'\bM\.?Sc\b', 
            r'\bPh\.?D\b', r'\bMBA\b',
            r'\bBachelor\s+of\s+[A-Za-z\s]+\b', 
            r'\bMaster\s+of\s+[A-Za-z\s]+\b'
        ]

        section_pattern = r'(?i)(education|academic|qualification|scholastic)'
        match = re.search(section_pattern, text)
        
        if match:
            start = match.end()
            target_text = text[start : start + 600] 
        else:
            target_text = text

        for pattern in degree_patterns:
            found = re.search(pattern, target_text, re.IGNORECASE)
            if found:
                degree = found.group(0).strip()
                break

        fields = ["computer science", "information technology", "data science", "artificial intelligence", "cyber security", "electronics", "electrical", "mechanical", "civil", "chemical", "biotech"]
        target_lower = target_text.lower()
        for f in fields:
            if f in target_lower:
                field = f.title()
                break
        
        if degree.lower() == "be": degree = "B.E."
        if degree.lower() == "btech": degree = "B.Tech"

        return {"degree": degree, "field": field}

    @staticmethod
    def calculate_confidence_scores(email, phone, skills, name):
        conf_email = 100.0 if email else 0.0
        conf_phone = 90.0 if phone else 0.0
        conf_name = 80.0 if name != "Candidate Name" else 50.0
        if not skills: conf_skills = 0.0
        elif len(skills) <= 3: conf_skills = 50.0
        elif len(skills) <= 6: conf_skills = 75.0
        else: conf_skills = min(95.0, 60.0 + (len(skills) * 2))
        return {"email": conf_email, "phone": conf_phone, "name": conf_name, "skills": conf_skills, "overall": round((conf_email + conf_phone + conf_name + conf_skills) / 4, 1)}

    # --- MAIN ENTRY POINT ---
    
    @staticmethod
    def parse(file_content: bytes, filename: str) -> Dict[str, Any]:
        filename = filename.lower()
        text = ""
        
        # 1. Choose Engine
        if filename.endswith('.pdf'):
            text = ResumeParser.extract_text_from_pdf(file_content)
        elif filename.endswith('.docx'):
            text = ResumeParser.extract_text_from_docx(file_content) # <--- NEW
        elif filename.endswith(('.jpg', '.jpeg', '.png')):
            text = ResumeParser.extract_text_from_image(file_content)
        else:
            return {"error": "Unsupported file format. Please upload PDF, DOCX, JPG, or PNG."}
        
        if not text or len(text.strip()) < 10:
            return {"error": "Could not extract text from file.", "confidence_scores": {"overall": 0.0}}

        # 2. Extract Data
        name = ResumeParser.extract_name(text)
        emails = ResumeParser.extract_emails(text)
        phone = ResumeParser.extract_phone(text)
        skills = ResumeParser.extract_skills(text)
        experience_years = ResumeParser.extract_experience(text)
        education = ResumeParser.extract_education(text)
        
        confidence_scores = ResumeParser.calculate_confidence_scores(emails[0] if emails else None, phone, skills, name)
        
        return {
            "name": name,
            "email": emails[0] if emails else None,
            "phone": phone,
            "skills": skills,
            "experience_years": experience_years,
            "education": education,
            "confidence_scores": confidence_scores,
            "raw_text": text[:500] + "...",
            "parsing_metadata": {
                "total_text_length": len(text),
                "skills_found": len(skills),
                "contact_info_found": bool(emails or phone)
            }
        }