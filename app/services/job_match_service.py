"""
Deterministic Job Description Matching Service for ResumeAI.

Compares extracted resume skills and content against a pasted job description
using transparent, explainable Python logic (no AI calls required, no invented
skills, and no claims about candidate experience not present in the resume).
"""

import re
from collections import Counter

from app.services.resume_service import (
    AMBIGUOUS_TECH_SKILLS,
    SOFT_SKILLS_CATALOG,
    TECHNICAL_SKILLS_CATALOG,
    _build_keyword_regex,
    _dedupe_preserve_order,
    parse_resume_text,
)

# Common English and HR/job-posting boilerplate words excluded from keyword matching
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by", "can",
    "could", "do", "does", "done", "each", "for", "from", "get", "had", "has", "have",
    "here", "how", "if", "in", "into", "is", "it", "its", "may", "more", "most", "must",
    "new", "not", "of", "on", "or", "other", "our", "out", "over", "own", "per", "same",
    "should", "so", "some", "such", "than", "that", "the", "their", "them", "then",
    "there", "these", "they", "this", "those", "through", "to", "too", "under", "up",
    "us", "use", "using", "used", "very", "was", "we", "well", "were", "what", "when",
    "where", "which", "who", "will", "with", "within", "without", "would", "you", "your",
    # Common non-discriminative job posting words
    "about", "ability", "able", "across", "along", "also", "apply", "applying", "area",
    "areas", "around", "based", "benefits", "best", "bonus", "both", "build", "building",
    "candidate", "candidates", "career", "company", "competitive", "create", "creating",
    "culture", "current", "day", "degree", "department", "description", "develop",
    "developing", "diverse", "dynamic", "education", "employee", "employees", "employer",
    "employment", "ensure", "environment", "equal", "etc", "excellent", "experience",
    "experienced", "fast", "field", "following", "full", "good", "great", "growing",
    "growth", "help", "hiring", "ideal", "including", "industry", "intern", "internship",
    "job", "join", "knowledge", "level", "like", "location", "looking", "make", "making",
    "minimum", "mission", "modern", "multiple", "need", "needs", "nice", "offer", "office",
    "one", "open", "opportunities", "opportunity", "organization", "paced", "part", "passionate",
    "people", "plus", "position", "preferred", "proficiency", "proficient", "proven", "qualifications",
    "qualification", "related", "relevant", "remote", "required", "requirement", "requirements",
    "responsibilities", "responsibility", "right", "role", "roles", "salary", "seeking", "self",
    "senior", "junior", "entry", "skill", "skills", "soft", "hard", "solid", "strong",
    "success", "successful", "support", "tasks", "team", "teams", "tech", "technical",
    "technology", "technologies", "things", "time", "title", "tools", "understanding",
    "want", "ways", "work", "working", "world", "write", "writing", "written", "clean",
    "perform", "performing", "year", "years",
}

EXPERIENCE_REQ_RE = re.compile(
    r"\b(\d+)\s*\+?\s*(?:to\s+\d+\s+)?years?\s+(?:of\s+)?(?:hands[\s-]?on\s+|relevant\s+|work\s+|professional\s+)?experience\b",
    re.IGNORECASE,
)

KEYWORD_TOKEN_RE = re.compile(r"\b[A-Za-z][A-Za-z0-9+#.\-]{2,}\b")

# Base weights for transparent weighted scoring (sum = 100)
BASE_WEIGHTS = {
    "technical_skills": 60,
    "soft_skills": 15,
    "keywords": 25,
}


def _match_label(percentage):
    """Map numeric match percentage to a clear, plain-language label."""
    if percentage >= 80:
        return "Strong Match"
    if percentage >= 60:
        return "Good Match"
    if percentage >= 40:
        return "Partial Match"
    return "Low Match"


def _flatten_resume_technical_skills(parsed_resume):
    """Collect deduplicated technical skills already extracted from the resume."""
    tech_map = parsed_resume.get("technical_skills") or {}
    collected = []
    if isinstance(tech_map, dict):
        for items in tech_map.values():
            if isinstance(items, list):
                collected.extend(item for item in items if isinstance(item, str))
    elif isinstance(tech_map, list):
        collected.extend(item for item in tech_map if isinstance(item, str))
    return _dedupe_preserve_order(collected)


def extract_jd_skills(job_description):
    """
    Extract technical and soft skills mentioned in a job description using
    the same transparent catalogs and anti-false-positive guards as Phase 5.
    """
    tech_found = []
    for _, catalog in TECHNICAL_SKILLS_CATALOG.items():
        for canonical, patterns in catalog.items():
            if canonical == "C":
                # Match standalone C only when clearly referencing the language (e.g., C/C++ or comma list)
                if re.search(
                    r"\bC\s*/\s*C\+\+|\bC\s+language\b|\bC\s+programming\b|(?:,\s*|\bprogramming\s+(?:in|languages?:?\s*))C(?![A-Za-z0-9_.+#])",
                    job_description,
                ):
                    tech_found.append(canonical)
                continue

            if canonical == "R":
                if re.search(
                    r"\bR\s+language\b|\bR\s+programming\b|\bRStudio\b|(?:,\s*|\blanguages?:?\s*)R(?![A-Za-z0-9_.&/])",
                    job_description,
                ):
                    tech_found.append(canonical)
                continue

            if canonical in AMBIGUOUS_TECH_SKILLS:
                if canonical == "Go":
                    matched = bool(
                        re.search(r"\bgolang\b", job_description, re.IGNORECASE)
                        or re.search(r"(?:,\s*|/\s*|\blanguages?:?\s*)Go(?![A-Za-z0-9_])", job_description)
                    )
                elif canonical == "Express.js":
                    matched = bool(re.search(r"\bexpress\.?js\b", job_description, re.IGNORECASE))
                elif canonical == "Spring Boot":
                    matched = bool(re.search(r"\bspring\s+boot\b", job_description, re.IGNORECASE))
                elif canonical == "Microsoft Excel":
                    matched = bool(re.search(r"\b(?:ms|microsoft)\s+excel\b", job_description, re.IGNORECASE))
                elif canonical == "Oracle":
                    matched = bool(re.search(r"\boracle\s+(?:db|database|sql)\b", job_description, re.IGNORECASE))
                else:
                    matched = any(_build_keyword_regex(pat).search(job_description) for pat in patterns)
                if matched:
                    tech_found.append(canonical)
                continue

            if any(_build_keyword_regex(pat).search(job_description) for pat in patterns):
                tech_found.append(canonical)

    soft_found = []
    for canonical, patterns in SOFT_SKILLS_CATALOG.items():
        if any(_build_keyword_regex(pat).search(job_description) for pat in patterns):
            soft_found.append(canonical)

    return _dedupe_preserve_order(tech_found), _dedupe_preserve_order(soft_found)


def extract_jd_keywords(job_description, excluded_terms=None, max_keywords=18):
    """
    Extract relevant non-boilerplate domain keywords from the job description,
    ordered deterministically by frequency, length, and alphabetical order.
    """
    excluded = {term.lower() for term in (excluded_terms or [])}
    # Also exclude individual word parts of multi-word skills already tracked
    for term in list(excluded):
        for part in re.split(r"[\s/\-]+", term):
            if part:
                excluded.add(part)

    counts = Counter()
    for match in KEYWORD_TOKEN_RE.finditer(job_description):
        token = match.group(0).strip(".-")
        lower = token.lower()
        if len(lower) < 3:
            continue
        if lower in STOPWORDS or lower in excluded:
            continue
        # Skip plain numeric-heavy tokens
        if re.search(r"\d", lower) and not re.match(r"^(?:html5|css3|es6|web3|aws|s3|ec2|k8s)$", lower):
            continue
        counts[lower] += 1

    ranked = sorted(counts.items(), key=lambda pair: (-pair[1], -len(pair[0]), pair[0]))
    return [word for word, _ in ranked[:max_keywords]]


def _compare_skills(jd_skills, resume_skills, resume_text):
    """
    Compare JD skills against extracted resume skills.
    Returns `(matching, missing)` without inventing skills not in the resume.
    """
    resume_skill_keys = {skill.lower() for skill in resume_skills}
    matching = []
    missing = []

    for skill in jd_skills:
        if skill.lower() in resume_skill_keys:
            matching.append(skill)
        elif skill not in ("C", "R", "Go") and _build_keyword_regex(re.escape(skill)).search(resume_text):
            # Fallback check strictly for exact unambiguous skill mentions in raw resume text
            matching.append(skill)
        else:
            missing.append(skill)

    return _dedupe_preserve_order(matching), _dedupe_preserve_order(missing)


def _build_suggestions(
    missing_tech,
    missing_soft,
    missing_keywords,
    matching_tech,
    parsed_resume,
    job_description,
):
    """Generate honest, actionable suggestions based strictly on real comparison gaps."""
    suggestions = []
    experience = parsed_resume.get("work_experience") or []
    fresher_status = parsed_resume.get("fresher_status") or {}

    if missing_tech:
        top_missing = ", ".join(missing_tech[:6])
        suggestions.append(
            f"Review missing technical skills from the job description ({top_missing}). "
            "Add them only if you genuinely have experience or completed coursework/projects using them."
        )

    if missing_soft:
        top_soft = ", ".join(missing_soft[:4])
        suggestions.append(
            f"Incorporate evidence of relevant soft skills ({top_soft}) inside your project or experience bullets rather than listing them without context."
        )

    if missing_keywords:
        top_kw = ", ".join(missing_keywords[:6])
        suggestions.append(
            f"Align your resume phrasing with key terms in the role description ({top_kw}) where they accurately reflect your real work."
        )

    if matching_tech:
        top_matched = ", ".join(matching_tech[:5])
        suggestions.append(
            f"Highlight your strongest overlapping skills ({top_matched}) near the top of your summary and inside concrete project/work bullets."
        )

    exp_match = EXPERIENCE_REQ_RE.search(job_description)
    experience_notice = None
    if exp_match:
        years_needed = exp_match.group(1)
        if not experience and fresher_status.get("is_fresher"):
            experience_notice = (
                f"The job description mentions {years_needed}+ year(s) of experience, "
                "while your resume indicates fresher / entry-level status."
            )
            suggestions.append(
                f"This role mentions {years_needed}+ year(s) of experience. Emphasize internships, academic projects, and measurable outcomes to demonstrate readiness."
            )
        elif not experience:
            experience_notice = (
                f"The job description mentions {years_needed}+ year(s) of experience, "
                "and no employment entries were detected in your resume."
            )
            suggestions.append(
                "No work experience entries were detected. If you have internships, freelance work, or relevant projects, place them clearly under standard headings."
            )

    if not suggestions:
        suggestions.append(
            "Your resume already covers the main skills and keywords extracted from this job description. "
            "Tailor bullet points with measurable outcomes for the target team."
        )

    return suggestions, experience_notice


def match_resume_to_job(resume_text, job_description, parsed_resume=None):
    """
    Compare extracted resume text/data against a job description and return
    an explainable, deterministic match report.

    Raises:
        ValueError: if resume_text or job_description is empty or invalid.
    """
    if not isinstance(resume_text, str) or not resume_text.strip():
        raise ValueError("Extracted resume text must be a non-empty string.")
    if not isinstance(job_description, str) or not job_description.strip():
        raise ValueError("Job description must be a non-empty string.")

    # Reuse caller-provided parsed resume data (Phase 5) or parse directly
    if not isinstance(parsed_resume, dict) or not parsed_resume:
        parsed_resume = parse_resume_text(resume_text)

    resume_tech = _flatten_resume_technical_skills(parsed_resume)
    resume_soft = [
        item for item in (parsed_resume.get("soft_skills") or []) if isinstance(item, str)
    ]

    jd_tech, jd_soft = extract_jd_skills(job_description)
    matching_tech, missing_tech = _compare_skills(jd_tech, resume_tech, resume_text)
    matching_soft, missing_soft = _compare_skills(jd_soft, resume_soft, resume_text)

    jd_keywords = extract_jd_keywords(job_description, excluded_terms=jd_tech + jd_soft)
    matched_keywords = []
    missing_keywords = []
    for kw in jd_keywords:
        if _build_keyword_regex(re.escape(kw)).search(resume_text):
            matched_keywords.append(kw)
        else:
            missing_keywords.append(kw)

    # Calculate transparent weighted match score (redistribute weight if a JD category has 0 items)
    category_ratios = {}
    if jd_tech:
        category_ratios["technical_skills"] = (len(matching_tech), len(jd_tech))
    if jd_soft:
        category_ratios["soft_skills"] = (len(matching_soft), len(jd_soft))
    if jd_keywords:
        category_ratios["keywords"] = (len(matched_keywords), len(jd_keywords))

    total_active_weight = sum(BASE_WEIGHTS[k] for k in category_ratios)
    score_breakdown = {}
    weighted_sum = 0.0

    for key, label in (
        ("technical_skills", "Technical Skills"),
        ("soft_skills", "Soft Skills"),
        ("keywords", "Keywords"),
    ):
        if key in category_ratios and total_active_weight > 0:
            matched_count, total_count = category_ratios[key]
            pct = (matched_count / total_count) * 100.0
            effective_weight = round((BASE_WEIGHTS[key] / total_active_weight) * 100.0, 1)
            weighted_contribution = (pct / 100.0) * effective_weight
            weighted_sum += weighted_contribution
            score_breakdown[key] = {
                "label": label,
                "matched": matched_count,
                "total": total_count,
                "percentage": round(pct, 1),
                "weight": effective_weight,
                "weighted_score": round(weighted_contribution, 1),
            }
        else:
            score_breakdown[key] = {
                "label": label,
                "matched": 0,
                "total": 0,
                "percentage": None,
                "weight": 0.0,
                "weighted_score": 0.0,
            }

    match_percentage = int(round(max(0.0, min(100.0, weighted_sum))))

    suggestions, experience_notice = _build_suggestions(
        missing_tech=missing_tech,
        missing_soft=missing_soft,
        missing_keywords=missing_keywords,
        matching_tech=matching_tech,
        parsed_resume=parsed_resume,
        job_description=job_description,
    )

    return {
        "match_percentage": match_percentage,
        "match_label": _match_label(match_percentage),
        "matching_method": "deterministic_rule_based",
        "matching_skills": {
            "technical": matching_tech,
            "soft": matching_soft,
            "all": _dedupe_preserve_order(matching_tech + matching_soft),
        },
        "missing_skills": {
            "technical": missing_tech,
            "soft": missing_soft,
            "all": _dedupe_preserve_order(missing_tech + missing_soft),
        },
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "improvement_suggestions": suggestions,
        "score_breakdown": score_breakdown,
        "notes": {
            "jd_technical_skills_count": len(jd_tech),
            "jd_soft_skills_count": len(jd_soft),
            "jd_keywords_count": len(jd_keywords),
            "experience_notice": experience_notice,
            "disclaimer": (
                "Transparent deterministic comparison based strictly on extracted resume skills "
                "and text versus the job description. It does not invent candidate qualifications "
                "or guarantee employer screening outcomes."
            ),
        },
    }
