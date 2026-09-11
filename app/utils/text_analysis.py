from collections import Counter
import re


SECTION_ALIASES = {
    "summary": ["summary", "profile", "about"],
    "skills": ["skills", "technical skills", "core skills"],
    "experience": ["experience", "work experience", "employment"],
    "education": ["education", "academic background"],
    "projects": ["projects", "project experience"],
}


def split_words(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]+", text.lower())


def keyword_counts(text: str) -> Counter[str]:
    return Counter(split_words(text))
