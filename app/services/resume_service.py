"""
Rule-based resume information and skills extraction service for ResumeAI.

Uses Python regular expressions, section segmentation, and transparent
keyword matching (no AI APIs, no fake data, no fabricated defaults).

Design principles:
- Missing fields always return None or empty lists.
- Skills are deduplicated case-insensitively with canonical casing.
- Ambiguous words (e.g., "C", "R", "Go", "excel") are NOT blindly treated
  as confirmed skills outside clear technical/skills context.
- Clearly separates confident detections from uncertain/heuristic matches.
"""

import re

# ==================== Section Heading Detection ====================
SECTION_PATTERNS = {
    "summary": [
        r"summary",
        r"professional\s+summary",
        r"career\s+summary",
        r"objective",
        r"career\s+objective",
        r"profile",
        r"about\s+me",
    ],
    "education": [
        r"education",
        r"academic\s+background",
        r"academic\s+qualifications?",
        r"educational\s+qualifications?",
        r"qualifications?",
    ],
    "skills": [
        r"skills",
        r"technical\s+skills",
        r"core\s+competencies",
        r"key\s+skills",
        r"skills\s*(?:&|and)\s*tools",
        r"technologies",
        r"tech\s+stack",
        r"tools\s*(?:&|and)\s*technologies",
        r"soft\s+skills",
        r"interpersonal\s+skills",
    ],
    "experience": [
        r"experience",
        r"work\s+experience",
        r"professional\s+experience",
        r"employment\s+history",
        r"employment",
        r"work\s+history",
        r"internships?",
        r"internship\s+experience",
    ],
    "projects": [
        r"projects?",
        r"academic\s+projects?",
        r"personal\s+projects?",
        r"key\s+projects?",
        r"selected\s+projects?",
        r"notable\s+projects?",
        r"mini\s+projects?",
        r"major\s+projects?",
        r"college\s+projects?",
        r"software\s+projects?",
        r"technical\s+projects?",
        r"course\s+projects?",
    ],
    "certifications": [
        r"certifications?",
        r"certificates?",
        r"licenses?\s*(?:&|and)\s*certifications?",
        r"achievements?",
        r"awards?",
        r"honors?",
    ],
}

# ==================== Transparent Skill Dictionaries ====================
# Canonical display name -> list of regex keyword patterns (matched with safe boundaries)
TECHNICAL_SKILLS_CATALOG = {
    "programming_languages": {
        "Python": [r"python"],
        "Java": [r"java"],
        "JavaScript": [r"javascript", r"(?<![.\w])JS(?![.\w])"],
        "TypeScript": [r"typescript", r"(?<![.\w])TS(?![.\w])"],
        "C": [r"c"],  # Ambiguous single letter: extra context check applied
        "C++": [r"c\+\+", r"cpp"],
        "C#": [r"c#", r"csharp"],
        "SQL": [r"sql"],
        "R": [r"r"],  # Ambiguous single letter: extra context check applied
        "Go": [r"golang", r"go"],  # "go" is ambiguous outside skills section
        "Rust": [r"rust"],
        "Kotlin": [r"kotlin"],
        "Swift": [r"swift"],
        "PHP": [r"php"],
        "Ruby": [r"ruby"],
        "Dart": [r"dart"],
        "Scala": [r"scala"],
        "MATLAB": [r"matlab"],
        "Bash": [r"bash", r"shell\s+scripting"],
        "PowerShell": [r"powershell"],
    },
    "web_technologies": {
        "HTML": [r"html5?", r"html"],
        "CSS": [r"css3?", r"css"],
        "React": [r"react(?:\.js|js)?"],
        "Next.js": [r"next\.js", r"nextjs"],
        "Angular": [r"angular(?:\.js|js)?"],
        "Vue.js": [r"vue(?:\.js|js)?"],
        "Node.js": [r"node\.js", r"nodejs"],
        "Express.js": [r"express\.js", r"expressjs", r"express"],
        "REST API": [r"rest(?:ful)?\s*apis?", r"rest\s+api"],
        "GraphQL": [r"graphql"],
        "JSON": [r"json"],
        "XML": [r"xml"],
        "AJAX": [r"ajax"],
        "WebSockets": [r"websockets?"],
        "Bootstrap": [r"bootstrap"],
        "Tailwind CSS": [r"tailwind(?:\s+css)?"],
        "jQuery": [r"jquery"],
        "Sass": [r"sass", r"scss"],
    },
    "databases": {
        "MySQL": [r"mysql"],
        "PostgreSQL": [r"postgresql", r"postgres"],
        "SQLite": [r"sqlite3?"],
        "MongoDB": [r"mongodb", r"mongo"],
        "Redis": [r"redis"],
        "Oracle": [r"oracle(?:\s+db|\s+database)?"],
        "SQL Server": [r"sql\s+server", r"mssql"],
        "Firebase": [r"firebase"],
        "Firestore": [r"firestore"],
        "Supabase": [r"supabase"],
        "DynamoDB": [r"dynamodb"],
        "Cassandra": [r"cassandra"],
        "MariaDB": [r"mariadb"],
        "Elasticsearch": [r"elasticsearch"],
    },
    "frameworks_and_tools": {
        "Flask": [r"flask"],
        "Django": [r"django"],
        "FastAPI": [r"fastapi"],
        "Spring Boot": [r"spring\s+boot", r"spring"],
        ".NET": [r"\.net", r"asp\.net"],
        "TensorFlow": [r"tensorflow"],
        "PyTorch": [r"pytorch"],
        "Scikit-learn": [r"scikit-learn", r"sklearn"],
        "Pandas": [r"pandas"],
        "NumPy": [r"numpy"],
        "Matplotlib": [r"matplotlib"],
        "Seaborn": [r"seaborn"],
        "Keras": [r"keras"],
        "OpenCV": [r"opencv"],
        "PyMuPDF": [r"pymupdf", r"fitz"],
        "Git": [r"git"],
        "GitHub": [r"github"],
        "GitLab": [r"gitlab"],
        "Docker": [r"docker"],
        "Kubernetes": [r"kubernetes", r"k8s"],
        "AWS": [r"aws", r"amazon\s+web\s+services"],
        "Azure": [r"azure", r"microsoft\s+azure"],
        "GCP": [r"gcp", r"google\s+cloud(?:\s+platform)?"],
        "Linux": [r"linux"],
        "Postman": [r"postman"],
        "VS Code": [r"vs\s*code", r"visual\s+studio\s+code"],
        "Jupyter": [r"jupyter(?:\s+notebook)?"],
        "Microsoft Excel": [r"ms\s+excel", r"microsoft\s+excel", r"excel"],
        "Power BI": [r"power\s*bi"],
        "Tableau": [r"tableau"],
        "Figma": [r"figma"],
        "Jira": [r"jira"],
        "Jenkins": [r"jenkins"],
        "CI/CD": [r"ci\s*/\s*cd"],
        "Nginx": [r"nginx"],
    },
}

# Skills that frequently appear as ordinary English words or initials
AMBIGUOUS_TECH_SKILLS = {"C", "R", "Go", "Express.js", "Microsoft Excel", "Spring Boot", "Oracle"}

SOFT_SKILLS_CATALOG = {
    "Communication": [r"communication(?:\s+skills)?", r"verbal\s+(?:and|&)\s+written\s+communication", r"written\s+communication"],
    "Leadership": [r"leadership(?:\s+skills)?", r"team\s+lead(?:ership)?", r"led\s+(?:a\s+)?team"],
    "Problem Solving": [r"problem[\s-]+solving", r"problem\s+solver", r"troubleshooting"],
    "Teamwork": [r"team\s*work", r"team\s+player", r"team\s+collaboration"],
    "Collaboration": [r"collaboration", r"collaborative", r"cross[\s-]+functional"],
    "Time Management": [r"time\s+management"],
    "Adaptability": [r"adaptability", r"adaptable", r"quick\s+learner", r"fast\s+learner"],
    "Critical Thinking": [r"critical\s+thinking"],
    "Analytical Thinking": [r"analytical\s+(?:thinking|skills)", r"analytical\s+mindset"],
    "Creativity": [r"creativity", r"creative\s+(?:thinking|problem)"],
    "Presentation Skills": [r"presentation\s+skills", r"public\s+speaking"],
    "Attention to Detail": [r"attention\s+to\s+detail", r"detail[\s-]+oriented"],
    "Organization": [r"organizational\s+skills", r"well[\s-]+organized"],
    "Self-Motivated": [r"self[\s-]+motivated", r"self[\s-]+starter"],
    "Conflict Resolution": [r"conflict\s+resolution"],
    "Decision Making": [r"decision[\s-]+making"],
    "Mentoring": [r"mentoring", r"mentorship"],
    "Project Management": [r"project\s+management"],
    "Stakeholder Management": [r"stakeholder\s+management"],
    "Active Listening": [r"active\s+listening"],
}

# Weak single-word soft skill terms that can be generic prose outside a Skills/Summary section
AMBIGUOUS_SOFT_SKILLS = {"Collaboration", "Creativity", "Mentoring", "Organization"}

# ==================== Regex Helpers ====================
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(
    r"(?<!\w)(?:\+?\d{1,3}[\s.\-]?)?(?:\(\d{2,5}\)|\d{2,5})[\s.\-]?\d{3,5}[\s.\-]?\d{3,5}(?!\w)"
)
LINKEDIN_RE = re.compile(
    r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+/?",
    re.IGNORECASE,
)
GITHUB_RE = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/(?!features\b|topics\b|explore\b|about\b|pricing\b)[A-Za-z0-9\-_]+(?:/[A-Za-z0-9\-_.]+)?/?",
    re.IGNORECASE,
)
LABELED_NAME_RE = re.compile(r"^\s*(?:full\s+)?name\s*[:\-]\s*(.+)$", re.IGNORECASE)
LABELED_LOCATION_RE = re.compile(r"^\s*(?:location|address|city)\s*[:\-]\s*(.+)$", re.IGNORECASE)
CITY_STATE_RE = re.compile(
    r"\b([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?,\s*(?:[A-Z]{2}|[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?))\b"
)

# Bullet characters commonly emitted by PDF extractors (including middle dot `·`)
BULLET_PREFIX_RE = re.compile(r"^\s*(?:[•·▪◦●■►▸*\-–—])\s+")

# Short degree abbreviations require exact uppercase OR explicit dots so ordinary words
# like "Be" (in Bengaluru), "me", "ba", "ma" never false-match!
SHORT_DEGREE_PATTERN = (
    r"(?<![A-Za-z])(?:"
    r"B\.?\s*C\.?\s*A\.?|M\.?\s*C\.?\s*A\.?|"
    r"B\.?\s*Tech\.?|M\.?\s*Tech\.?|"
    r"B\.\s*E\.?|M\.\s*E\.?|BE|ME|"
    r"B\.?\s*Sc\.?|M\.?\s*Sc\.?|"
    r"B\.?\s*Com\.?|M\.?\s*Com\.?|"
    r"B\.?\s*B\.?\s*A\.?|M\.?\s*B\.?\s*A\.?|"
    r"B\.\s*A\.?|M\.\s*A\.?|"
    r"Ph\.?\s*D\.?|HSC|SSC|CBSE|ICSE"
    r")(?![A-Za-z])"
)
LONG_DEGREE_PATTERN = (
    r"(?i:\b(?:"
    r"Doctor\s+of\s+[A-Za-z\s]+|"
    r"Bachelor(?:'s)?\s+(?:of|in)\s+[A-Za-z\s&(),/]+|"
    r"Master(?:'s)?\s+(?:of|in)\s+[A-Za-z\s&(),/]+|"
    r"Associate(?:'s)?\s+(?:of|in)\s+[A-Za-z\s&(),/]+|"
    r"Diploma\s+in\s+[A-Za-z\s&(),/]+|"
    r"Higher\s+Secondary"
    r")\b)"
)
DEGREE_RE = re.compile(rf"(?:{SHORT_DEGREE_PATTERN})|(?:{LONG_DEGREE_PATTERN})")
INSTITUTION_RE = re.compile(
    r"\b(university|college|institute|polytechnic|academy|school\s+of|vidyalaya|"
    r"iit|nit|iiit|bits|vit|mit)\b",
    re.IGNORECASE,
)
MONTH_WORD = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
DATE_RANGE_RE = re.compile(
    rf"(?:"
    rf"(?:{MONTH_WORD}\.?\s+)?(?:19|20)\d{{2}}\s*(?:[-–—]|to)\s*(?:(?:{MONTH_WORD}\.?\s+)?(?:19|20)\d{{2}}|Present|Current|Ongoing)"
    rf"|\b(?:0?[1-9]|1[0-2])/(?:19|20)\d{{2}}\s*(?:[-–—]|to)\s*(?:(?:0?[1-9]|1[0-2])/(?:19|20)\d{{2}}|Present|Current|Ongoing)"
    rf"|\b(?:Summer|Winter|Spring|Fall)\s+(?:19|20)\d{{2}}"
    rf")",
    re.IGNORECASE,
)
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
GRAD_YEAR_RE = re.compile(
    r"(?:expected\s+|class\s+of\s+|graduat(?:ed|ion)\s*:?\s*)?((?:19|20)\d{2})\s*(?:[-–—]\s*((?:19|20)\d{2}|present|expected))?",
    re.IGNORECASE,
)

JOB_TITLE_RE = re.compile(
    r"\b("
    r"software\s+(?:engineer|developer|intern)|"
    r"(?:full[\s-]?stack|front[\s-]?end|back[\s-]?end|web|python|java|data|ml|ai|cloud|mobile|android|ios)\s+"
    r"(?:engineer|developer|intern|analyst|scientist|specialist)|"
    r"data\s+(?:analyst|scientist|engineer|intern)|"
    r"machine\s+learning\s+(?:engineer|intern)|"
    r"business\s+analyst|system\s+administrator|devops\s+engineer|"
    r"qa\s+(?:engineer|tester)|ui\s*/\s*ux\s+designer|product\s+manager|"
    r"project\s+manager|technical\s+lead|team\s+lead|research\s+assistant|"
    r"teaching\s+assistant|freelancer|trainee|intern|developer|engineer|analyst|designer|consultant"
    r")\b",
    re.IGNORECASE,
)

# Phrases indicating fresher / entry-level candidate status (NOT employment experience)
FRESHER_STATUS_RE = re.compile(
    r"\b("
    r"fresher|"
    r"seeking\s+(?:an?\s+)?(?:entry[\s\-]+level\s+|full[\s\-]+time\s+|junior\s+)?(?:opportunit(?:y|ies)|position|role|job|internship|career)|"
    r"looking\s+for\s+(?:an?\s+)?(?:entry[\s\-]+level\s+|full[\s\-]+time\s+|junior\s+)?(?:opportunit(?:y|ies)|position|role|job|internship|career)|"
    r"open\s+to\s+(?:work|opportunities|internships|roles)|"
    r"no\s+(?:prior\s+|formal\s+)?(?:work\s+)?experience|"
    r"entry[\s\-]+level\s+candidate|"
    r"recent\s+graduate|"
    r"new\s+graduate|"
    r"aspiring\s+(?:developer|engineer|analyst|data\s+scientist)"
    r")\b",
    re.IGNORECASE,
)

# Common words that indicate a line is a heading/label/role, NOT a candidate name
NON_NAME_WORDS = {
    "resume",
    "curriculum",
    "vitae",
    "cv",
    "profile",
    "summary",
    "objective",
    "career",
    "personal",
    "details",
    "information",
    "info",
    "contact",
    "skills",
    "technical",
    "soft",
    "education",
    "academic",
    "qualifications",
    "experience",
    "employment",
    "work",
    "history",
    "projects",
    "certifications",
    "achievements",
    "awards",
    "references",
    "declaration",
    "hobbies",
    "interests",
    "languages",
    "about",
    "developer",
    "engineer",
    "analyst",
    "scientist",
    "designer",
    "student",
    "intern",
    "fresher",
    "candidate",
    "seeking",
    "looking",
    "india",
    "usa",
    "uk",
    "bengaluru",
    "bangalore",
    "mumbai",
    "delhi",
    "pune",
    "hyderabad",
    "chennai",
    "kolkata",
}

NON_LOCATION_WORDS = {
    "python", "java", "javascript", "sql", "html", "css", "react", "flask", "django",
    "skills", "summary", "education", "experience", "projects", "university", "college",
    "institute", "bachelor", "master", "diploma", "communication", "leadership",
    "teamwork", "developer", "engineer", "analyst", "intern", "fresher", "seeking",
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december", "present", "current",
}


# ==================== Helper Functions ====================
def _normalize_lines(text):
    """Split extracted text into clean non-empty lines."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = []
    for raw_line in text.split("\n"):
        cleaned = re.sub(r"[ \t]+", " ", raw_line).strip()
        if cleaned:
            lines.append(cleaned)
    return lines


def _match_heading(line):
    """Return canonical section name if `line` looks like a standalone heading."""
    # Ignore long sentences or bullet lines
    if len(line) > 48 or BULLET_PREFIX_RE.match(line):
        return None
    stripped = line.strip(" :|-–—•").lower()
    for section_name, patterns in SECTION_PATTERNS.items():
        for pattern in patterns:
            if re.fullmatch(pattern, stripped):
                return section_name
    return None


def split_into_sections(text):
    """
    Divide raw resume text into labeled sections plus `header` lines
    appearing before the first recognized heading.
    """
    lines = _normalize_lines(text)
    sections = {"header": []}
    current_section = "header"

    for line in lines:
        heading = _match_heading(line)
        if heading:
            current_section = heading
            sections.setdefault(current_section, [])
            continue
        sections.setdefault(current_section, []).append(line)

    return sections


def _build_keyword_regex(pattern):
    """
    Build a case-insensitive regex safe for symbols like `+`, `#`, and `.`
    (Python's `\\b` fails around `C++`, `C#`, and `.NET`).
    """
    return re.compile(rf"(?<![A-Za-z0-9_]){pattern}(?![A-Za-z0-9_])", re.IGNORECASE)


def _normalize_url(url):
    """Ensure extracted LinkedIn/GitHub URLs have an https:// prefix."""
    cleaned = url.rstrip(".,;)")
    if not cleaned.lower().startswith(("http://", "https://")):
        return f"https://{cleaned}"
    return cleaned


def _dedupe_preserve_order(items):
    """Remove duplicate strings case-insensitively while preserving order."""
    seen = set()
    result = []
    for item in items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def _strip_dates_and_years(text):
    """Remove date ranges, standalone years, and leftover punctuation/parens from a label."""
    if not text:
        return None
    cleaned = DATE_RANGE_RE.sub("", text)
    cleaned = re.sub(
        r"\b(?:expected|graduat(?:ed|ion)|class\s+of|passing\s+year)\s*[:\-]?\s*(?:19|20)\d{2}\b",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\b(?:19|20)\d{2}\b", "", cleaned)
    cleaned = re.sub(r"\(\s*\)", "", cleaned)
    cleaned = re.sub(r"\[\s*\]", "", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,|–—-:/()")
    return cleaned or None


def _is_likely_person_name(line):
    """Check whether a header line looks like a real candidate name (not a heading/role)."""
    if (
        _match_heading(line)
        or EMAIL_RE.search(line)
        or LINKEDIN_RE.search(line)
        or GITHUB_RE.search(line)
        or PHONE_RE.search(line)
        or DEGREE_RE.search(line)
        or INSTITUTION_RE.search(line)
        or JOB_TITLE_RE.search(line)
        or FRESHER_STATUS_RE.search(line)
        or "http" in line.lower()
        or any(ch.isdigit() for ch in line)
        or any(sep in line for sep in ("|", ":", "/", ",", "@"))
    ):
        return False

    words = re.findall(r"[A-Za-z][A-Za-z'.\-]*", line)
    if not (2 <= len(words) <= 4):
        return False
    # Reject lines where the reconstructed words differ wildly from line content
    if any(w.lower().strip(".") in NON_NAME_WORDS for w in words):
        return False
    # Expect Title Case or ALL CAPS words (reject lowercase sentence fragments)
    if not all(w[0].isupper() for w in words):
        return False
    return True


def _extract_location_from_segments(lines):
    """Search contact-line segments for a valid `City, State/Country` pattern."""
    for line in lines:
        if DEGREE_RE.search(line) or INSTITUTION_RE.search(line):
            continue
        cleaned_line = EMAIL_RE.sub("", line)
        cleaned_line = LINKEDIN_RE.sub("", cleaned_line)
        cleaned_line = GITHUB_RE.sub("", cleaned_line)
        cleaned_line = PHONE_RE.sub("", cleaned_line)

        for segment in re.split(r"[|•·;]", cleaned_line):
            segment = segment.strip()
            if not segment:
                continue
            loc_match = CITY_STATE_RE.search(segment)
            if loc_match:
                candidate = loc_match.group(1).strip()
                tokens = [t.lower() for t in re.findall(r"[A-Za-z]+", candidate)]
                if any(t in NON_LOCATION_WORDS for t in tokens):
                    continue
                return candidate
    return None


# ==================== 1. Personal Information ====================
def extract_personal_info(full_text, header_lines):
    """Extract contact details and candidate name while flagging uncertain guesses."""
    uncertain_fields = []

    # Email (high confidence)
    email_match = EMAIL_RE.search(full_text)
    email = email_match.group(0) if email_match else None

    # Phone (validate digit count to skip dates and short IDs)
    phone = None
    for match in PHONE_RE.finditer(full_text):
        candidate = match.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        # Skip plain 4-digit year ranges like "2022 - 2026"
        if re.fullmatch(r"(?:19|20)\d{2}[\s.\-]+(?:19|20)\d{2}", candidate):
            continue
        if 10 <= len(digits) <= 15:
            phone = candidate
            break

    # LinkedIn URL
    linkedin_match = LINKEDIN_RE.search(full_text)
    linkedin_url = _normalize_url(linkedin_match.group(0)) if linkedin_match else None

    # GitHub URL
    github_match = GITHUB_RE.search(full_text)
    github_url = _normalize_url(github_match.group(0)) if github_match else None

    # Search header lines (lines before the first section heading)
    search_top = header_lines[:8] if header_lines else _normalize_lines(full_text)[:6]
    has_contact_context = any([email, phone, linkedin_url, github_url])

    # Name: prefer explicit "Name: ...", otherwise validate top header lines
    name = None
    for line in search_top:
        labeled = LABELED_NAME_RE.match(line)
        if labeled:
            candidate = labeled.group(1).strip(" |")
            if _is_likely_person_name(candidate):
                name = candidate
                break

    if name is None:
        for idx, line in enumerate(search_top[:3]):
            if _is_likely_person_name(line):
                name = line.strip()
                # Treat top line right above contact info as reasonably detected;
                # otherwise keep it marked uncertain.
                if not (idx == 0 and has_contact_context):
                    uncertain_fields.append("name")
                break

    # Location: prefer explicit label (high confidence), otherwise heuristic contact scan
    location = None
    for line in search_top:
        labeled_loc = LABELED_LOCATION_RE.match(line)
        if labeled_loc:
            val = labeled_loc.group(1).strip(" |")
            if val:
                location = val
                break

    if location is None:
        location = _extract_location_from_segments(search_top)
        if location:
            uncertain_fields.append("location")

    return {
        "name": name,
        "email": email,
        "phone": phone,
        "location": location,
        "linkedin_url": linkedin_url,
        "github_url": github_url,
        "uncertain_fields": uncertain_fields,
    }


# ==================== 2. Education ====================
def _extract_grad_year(text):
    """Extract the most likely graduation year (end year if a range is given)."""
    range_match = DATE_RANGE_RE.search(text)
    if range_match:
        span = range_match.group(0)
        if re.search(r"present|current|ongoing", span, re.IGNORECASE):
            years = YEAR_RE.findall(span)
            return f"{years[0]} - Present" if years else "Present"
        years = YEAR_RE.findall(span)
        if len(years) >= 2:
            return years[-1]

    expected = re.search(r"expected\s+((?:19|20)\d{2})", text, re.IGNORECASE)
    if expected:
        return f"Expected {expected.group(1)}"

    years = YEAR_RE.findall(text)
    return years[-1] if years else None


def extract_education(education_lines):
    """Parse structured education entries from the Education section."""
    if not education_lines:
        return []

    entries = []
    current = None

    for line in education_lines:
        cleaned = BULLET_PREFIX_RE.sub("", line).strip()
        degree_match = DEGREE_RE.search(cleaned)
        inst_match = INSTITUTION_RE.search(cleaned)
        year = _extract_grad_year(cleaned)

        # Start a new entry whenever a new degree line appears
        if degree_match:
            if current:
                entries.append(current)
            if re.match(r"^(?:in|of)\b", cleaned[degree_match.end():].lstrip(), re.IGNORECASE):
                degree_text = _strip_dates_and_years(re.split(r"\s*[|–—]\s*", cleaned)[0])
            else:
                degree_text = _strip_dates_and_years(degree_match.group(0))
            # Try extracting institution from same line if present
            institution = None
            if inst_match:
                parts = re.split(r"\s*[|–—]\s*|\s+-\s+", cleaned)
                for part in parts:
                    if INSTITUTION_RE.search(part) and not DEGREE_RE.search(part):
                        institution = _strip_dates_and_years(part)
                        break
                if institution is None and len(parts) == 1:
                    after_degree = cleaned[degree_match.end():].strip(" ,|-–—at")
                    if after_degree and INSTITUTION_RE.search(after_degree):
                        institution = _strip_dates_and_years(after_degree)

            current = {
                "degree": degree_text,
                "institution": institution,
                "graduation_year": year,
                "confidence": "high" if (institution or year) else "medium",
            }
            continue

        if current:
            # Attach institution or year from subsequent lines of the same entry
            if not current["institution"] and inst_match:
                current["institution"] = _strip_dates_and_years(cleaned)
                current["confidence"] = "high"
            if not current["graduation_year"] and year:
                current["graduation_year"] = year
                current["confidence"] = "high"
        elif inst_match:
            # Institution line appeared before degree line
            current = {
                "degree": None,
                "institution": _strip_dates_and_years(cleaned),
                "graduation_year": year,
                "confidence": "medium",
            }

    if current:
        entries.append(current)

    return entries


# ==================== 3. Technical Skills ====================
def _extract_skills_from_text(text, catalog):
    """Return list of canonical skill names matched in `text`."""
    found = []
    for canonical, patterns in catalog.items():
        for pat in patterns:
            if _build_keyword_regex(pat).search(text):
                found.append(canonical)
                break
    return _dedupe_preserve_order(found)


def _has_special_single_letter_context(skill_name, full_text, skills_text):
    """
    Validate ambiguous 1-letter languages ("C", "R") so initials or typos
    are not falsely flagged as programming skills.
    """
    if skill_name == "C":
        # Exclude dotted abbreviations like "B.C.A." and lowercase prose
        if skills_text and re.search(r"(?<![A-Za-z0-9_.])C(?![A-Za-z0-9_.+#])", skills_text):
            return True
        if re.search(r"\bC\s*/\s*C\+\+|\bC\s+language\b|\bC\s+programming\b", full_text, re.IGNORECASE):
            return True
        return False

    if skill_name == "R":
        # Exclude dotted initials like "R. Smith"
        if skills_text and re.search(r"(?<![A-Za-z0-9_.])R(?![A-Za-z0-9_.&/])", skills_text):
            return True
        if re.search(r"\bR\s+language\b|\bR\s+programming\b|\bRStudio\b", full_text, re.IGNORECASE):
            return True
        return False

    return True


def extract_technical_skills(sections, full_text):
    """
    Extract categorized technical skills while separating confident detections
    from uncertain matches (e.g., ambiguous terms found outside technical sections).
    """
    skills_text = "\n".join(sections.get("skills", []))
    tech_context_text = "\n".join(
        sections.get("skills", [])
        + sections.get("projects", [])
        + sections.get("experience", [])
        + sections.get("summary", [])
        + sections.get("certifications", [])
    )

    # If the resume had no recognizable section headings at all, fall back to full text
    has_structured_sections = any(k != "header" for k in sections.keys())
    primary_text = tech_context_text if has_structured_sections else full_text

    categorized = {}
    uncertain = []

    for category, catalog in TECHNICAL_SKILLS_CATALOG.items():
        confident_matches = []
        for canonical, patterns in catalog.items():
            matched_in_skills = any(
                _build_keyword_regex(pat).search(skills_text) for pat in patterns
            )
            matched_in_primary = any(
                _build_keyword_regex(pat).search(primary_text) for pat in patterns
            )
            matched_anywhere = any(
                _build_keyword_regex(pat).search(full_text) for pat in patterns
            )

            if canonical in ("C", "R"):
                # Case-sensitive check inside technical context to avoid lowercase "c" / "r"
                if _has_special_single_letter_context(canonical, full_text, skills_text):
                    confident_matches.append(canonical)
                continue

            if matched_in_skills:
                confident_matches.append(canonical)
            elif matched_in_primary:
                if canonical in AMBIGUOUS_TECH_SKILLS:
                    # Only promote ambiguous terms if matched with strong casing/qualifier
                    strong_match = False
                    if canonical == "Go" and re.search(r"\bgolang\b", primary_text, re.IGNORECASE):
                        strong_match = True
                    elif canonical == "Express.js" and re.search(r"express\.?js", primary_text, re.IGNORECASE):
                        strong_match = True
                    elif canonical == "Spring Boot" and re.search(r"spring\s+boot", primary_text, re.IGNORECASE):
                        strong_match = True
                    elif canonical == "Microsoft Excel" and re.search(r"(?:ms|microsoft)\s+excel", primary_text, re.IGNORECASE):
                        strong_match = True
                    elif canonical == "Oracle" and re.search(r"oracle\s+(?:db|database|sql)", primary_text, re.IGNORECASE):
                        strong_match = True

                    if strong_match:
                        confident_matches.append(canonical)
                    else:
                        uncertain.append(canonical)
                else:
                    confident_matches.append(canonical)
            elif matched_anywhere and canonical not in AMBIGUOUS_TECH_SKILLS:
                uncertain.append(canonical)

        categorized[category] = _dedupe_preserve_order(confident_matches)

    return categorized, _dedupe_preserve_order(uncertain)


# ==================== 4. Soft Skills ====================
def extract_soft_skills(sections, full_text):
    """Extract soft skills with a distinction between confident and uncertain hits."""
    strong_text = "\n".join(
        sections.get("skills", [])
        + sections.get("summary", [])
        + sections.get("experience", [])
    )
    has_structured_sections = any(k != "header" for k in sections.keys())
    primary_text = strong_text if has_structured_sections else full_text

    confirmed = []
    uncertain = []

    for canonical, patterns in SOFT_SKILLS_CATALOG.items():
        in_skills_or_summary = any(
            _build_keyword_regex(pat).search(
                "\n".join(sections.get("skills", []) + sections.get("summary", []))
            )
            for pat in patterns
        )
        in_primary = any(_build_keyword_regex(pat).search(primary_text) for pat in patterns)

        if in_skills_or_summary or (in_primary and canonical not in AMBIGUOUS_SOFT_SKILLS):
            confirmed.append(canonical)
        elif in_primary and canonical in AMBIGUOUS_SOFT_SKILLS:
            uncertain.append(canonical)

    return _dedupe_preserve_order(confirmed), _dedupe_preserve_order(uncertain)


# ==================== 5. Work Experience & Fresher Status ====================
def detect_fresher_status(sections, full_text):
    """
    Detect explicit fresher / entry-level / seeking-opportunity statements
    so they are reported separately instead of being misclassified as jobs.
    """
    evidence = []
    search_lines = (
        sections.get("experience", [])
        + sections.get("summary", [])
        + sections.get("header", [])
    )
    if not search_lines:
        search_lines = _normalize_lines(full_text)

    for line in search_lines:
        cleaned = BULLET_PREFIX_RE.sub("", line).strip()
        if FRESHER_STATUS_RE.search(cleaned):
            evidence.append(cleaned)

    evidence = _dedupe_preserve_order(evidence)
    return {
        "is_fresher": len(evidence) > 0,
        "evidence": evidence,
    }


def _parse_title_and_company(header_line):
    """Split a job header line into `(title, company)` when clearly structured."""
    line_without_date = DATE_RANGE_RE.sub("", header_line)
    # Clean up empty parentheses left after removing a date like "(Jan 2022 - Present)"
    line_without_date = re.sub(r"\(\s*\)", "", line_without_date).strip(" |,–—-")

    # Pattern: "Title at Company"
    at_match = re.split(r"\s+at\s+", line_without_date, maxsplit=1, flags=re.IGNORECASE)
    if len(at_match) == 2:
        return at_match[0].strip(" ,|-–—"), at_match[1].strip(" ,|-–—")

    # Pattern: "Title | Company" or "Title - Company"
    parts = [p.strip(" ,") for p in re.split(r"\s*[|–—]\s*|\s+-\s+", line_without_date) if p.strip()]
    if len(parts) >= 2:
        if JOB_TITLE_RE.search(parts[0]):
            return parts[0], parts[1]
        if JOB_TITLE_RE.search(parts[1]):
            return parts[1], parts[0]
        return parts[0], parts[1]

    if JOB_TITLE_RE.search(line_without_date):
        return line_without_date, None

    return None, None


def extract_work_experience(experience_lines):
    """
    Extract real employment entries (title, company, dates, descriptions).
    Skips fresher / job-seeking phrases so they are never treated as jobs.
    """
    if not experience_lines:
        return []

    entries = []
    current = None

    for line in experience_lines:
        is_bullet = bool(BULLET_PREFIX_RE.match(line))
        cleaned = BULLET_PREFIX_RE.sub("", line).strip()

        # Skip empty placeholder lines or fresher / seeking-opportunity statements
        if (
            not cleaned
            or re.fullmatch(r"(?:none|n/?a|nil|not\s+applicable|-+)", cleaned, re.IGNORECASE)
            or (FRESHER_STATUS_RE.search(cleaned) and not DATE_RANGE_RE.search(cleaned))
        ):
            continue

        date_match = DATE_RANGE_RE.search(cleaned)
        title_match = JOB_TITLE_RE.search(cleaned)

        starts_new_entry = not is_bullet and len(cleaned) <= 110 and (date_match or title_match)

        if starts_new_entry:
            # Attach standalone date/company line to the just-started entry
            if current and not current["dates"] and date_match and not title_match:
                current["dates"] = date_match.group(0).strip()
                leftover = DATE_RANGE_RE.sub("", cleaned).strip(" |,–—-")
                if leftover and not current["company"]:
                    current["company"] = leftover
                current["confidence"] = "high"
                continue

            if current:
                entries.append(current)

            title, company = _parse_title_and_company(cleaned)
            dates = date_match.group(0).strip() if date_match else None
            current = {
                "title": title or (cleaned if not date_match else None),
                "company": company,
                "dates": dates,
                "descriptions": [],
                "confidence": "high" if (title and (company or dates)) else "medium",
            }
            continue

        if current:
            current["descriptions"].append(cleaned)

    if current:
        entries.append(current)

    # Keep only entries with real employment evidence (title, company, or date range)
    return [e for e in entries if e["title"] or e["company"] or e["dates"]]


# ==================== 6. Projects ====================
def _extract_project_technologies(text):
    """Identify technical skills mentioned inside a project entry."""
    found = []
    for _, catalog in TECHNICAL_SKILLS_CATALOG.items():
        for canonical, patterns in catalog.items():
            if canonical in ("C", "R"):
                if re.search(rf"\b{canonical}\s+(?:language|programming)\b", text, re.IGNORECASE):
                    found.append(canonical)
                continue
            if canonical in ("Go", "Microsoft Excel") and not re.search(
                r"\bgolang\b|(?:ms|microsoft)\s+excel", text, re.IGNORECASE
            ):
                continue
            if any(_build_keyword_regex(pat).search(text) for pat in patterns):
                found.append(canonical)
    return _dedupe_preserve_order(found)


def extract_projects(project_lines):
    """Extract project names, descriptions, and mentioned technologies."""
    if not project_lines:
        return []

    projects = []
    current = None

    for line in project_lines:
        is_bullet = bool(BULLET_PREFIX_RE.match(line))
        cleaned = BULLET_PREFIX_RE.sub("", line).strip()

        if (
            not cleaned
            or re.fullmatch(r"(?:none|n/?a|nil|not\s+applicable|-+)", cleaned, re.IGNORECASE)
            or FRESHER_STATUS_RE.search(cleaned)
        ):
            continue

        # Detect "Project Name: description sentence." cleanly (excluding labels like "Tech:" / "Tools:")
        inline_colon_title = False
        if not is_bullet and ":" in cleaned:
            left_part, right_part = cleaned.split(":", 1)
            left_clean = left_part.strip()
            if (
                2 <= len(left_clean) <= 50
                and len(left_clean.split()) <= 6
                and right_part.strip()
                and not re.fullmatch(
                    r"(?:tech(?:nologies)?|tools?|stack|skills?|description|summary|role|note|link|github|url)",
                    left_clean,
                    re.IGNORECASE,
                )
            ):
                inline_colon_title = True

        # Project titles are typically short non-bullet lines (optionally "Name | Tech" or "Name: Desc")
        is_likely_title = inline_colon_title or (
            not is_bullet
            and len(cleaned) <= 95
            and not cleaned.endswith(".")
            and not re.match(
                r"^(?:built|developed|implemented|created|designed|used|using|worked|integrated|deployed)\b",
                cleaned,
                re.IGNORECASE,
            )
        )

        if is_likely_title:
            if current:
                combined = f"{current['name'] or ''} " + " ".join(current["descriptions"])
                current["technologies"] = _extract_project_technologies(combined)
                projects.append(current)

            # Separate optional inline tech/subtitle ("ResumeAI | Python, Flask")
            parts = [p.strip() for p in re.split(r"\s*[|–—]\s*", cleaned, maxsplit=1)]
            name = parts[0].rstrip(":")
            descriptions = []
            if len(parts) > 1 and parts[1]:
                descriptions.append(parts[1])
            elif ":" in parts[0]:
                left, right = parts[0].split(":", 1)
                if right.strip() and len(left.strip()) <= 50:
                    name = left.strip()
                    descriptions.append(right.strip())

            current = {
                "name": name,
                "descriptions": descriptions,
                "technologies": [],
            }
            continue

        if current:
            current["descriptions"].append(cleaned)

    if current:
        combined = f"{current['name'] or ''} " + " ".join(current["descriptions"])
        current["technologies"] = _extract_project_technologies(combined)
        projects.append(current)

    return [p for p in projects if p["name"]]


# ==================== Main Public API ====================
def parse_resume_text(text):
    """
    Parse extracted resume text into structured JSON-ready sections.

    Raises:
        ValueError: if `text` is empty or not a string.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Resume text must be a non-empty string.")

    sections = split_into_sections(text)

    personal_info = extract_personal_info(text, sections.get("header", []))
    education = extract_education(sections.get("education", []))
    technical_skills, uncertain_tech_skills = extract_technical_skills(sections, text)
    soft_skills, uncertain_soft_skills = extract_soft_skills(sections, text)
    fresher_status = detect_fresher_status(sections, text)
    work_experience = extract_work_experience(sections.get("experience", []))
    projects = extract_projects(sections.get("projects", []))

    expected_sections = ["education", "skills", "experience", "projects"]
    detected_sections = [name for name in sections.keys() if name != "header" and sections[name]]
    missing_sections = [name for name in expected_sections if name not in detected_sections]

    return {
        "personal_info": personal_info,
        "education": education,
        "technical_skills": technical_skills,
        "soft_skills": soft_skills,
        "fresher_status": fresher_status,
        "work_experience": work_experience,
        "projects": projects,
        "extraction_notes": {
            "method": "Rule-based extraction (Python regex & keyword matching)",
            "sections_detected": detected_sections,
            "missing_sections": missing_sections,
            "uncertain_technical_skills": uncertain_tech_skills,
            "uncertain_soft_skills": uncertain_soft_skills,
            "is_fresher": fresher_status["is_fresher"],
        },
    }
