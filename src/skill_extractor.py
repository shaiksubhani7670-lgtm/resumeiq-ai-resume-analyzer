"""Configurable technical skill dictionary and boundary-safe skill extraction."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SkillSpec:
    """Canonical skill definition with category and matching aliases."""

    name: str
    category: str
    aliases: tuple[str, ...]


SKILL_TAXONOMY: tuple[SkillSpec, ...] = (
    # Programming Languages
    SkillSpec("Python", "Programming Languages", ("python", "py")),
    SkillSpec("Java", "Programming Languages", ("java",)),
    SkillSpec("JavaScript", "Programming Languages", ("javascript", "js", "ecmascript")),
    SkillSpec("TypeScript", "Programming Languages", ("typescript", "ts")),
    SkillSpec("C++", "Programming Languages", ("c++", "cpp")),
    SkillSpec("C#", "Programming Languages", ("c#", "csharp")),
    SkillSpec("C", "Programming Languages", ("c language", "c programming")),
    SkillSpec("Go", "Programming Languages", ("golang", "go language")),
    SkillSpec("Rust", "Programming Languages", ("rust",)),
    SkillSpec("SQL", "Programming Languages", ("sql", "t-sql", "pl/sql")),
    SkillSpec("R", "Programming Languages", ("r programming", "r language", "rstudio")),
    SkillSpec("Bash", "Programming Languages", ("bash", "shell scripting", "shell")),
    # Frameworks
    SkillSpec("Flask", "Frameworks", ("flask",)),
    SkillSpec("Django", "Frameworks", ("django", "drf", "django rest framework")),
    SkillSpec("FastAPI", "Frameworks", ("fastapi",)),
    SkillSpec("React", "Frameworks", ("react", "reactjs", "react.js")),
    SkillSpec("Node.js", "Frameworks", ("node.js", "nodejs", "express", "expressjs")),
    SkillSpec("HTML5", "Frameworks", ("html", "html5")),
    SkillSpec("CSS3", "Frameworks", ("css", "css3", "tailwind", "tailwindcss", "bootstrap")),
    SkillSpec("REST APIs", "Frameworks", ("rest api", "rest apis", "restful", "restful apis")),
    SkillSpec("GraphQL", "Frameworks", ("graphql",)),
    SkillSpec("Microservices", "Frameworks", ("microservices", "microservice")),
    # AI & Machine Learning
    SkillSpec("Machine Learning", "AI & Machine Learning", ("machine learning", "ml")),
    SkillSpec("Deep Learning", "AI & Machine Learning", ("deep learning", "dl", "neural networks")),
    SkillSpec("NLP", "AI & Machine Learning", ("nlp", "natural language processing", "text mining")),
    SkillSpec("Scikit-learn", "AI & Machine Learning", ("scikit-learn", "sklearn")),
    SkillSpec("TensorFlow", "AI & Machine Learning", ("tensorflow", "tf")),
    SkillSpec("PyTorch", "AI & Machine Learning", ("pytorch",)),
    SkillSpec("TF-IDF", "AI & Machine Learning", ("tf-idf", "tfidf")),
    SkillSpec("Cosine Similarity", "AI & Machine Learning", ("cosine similarity",)),
    SkillSpec("Feature Engineering", "AI & Machine Learning", ("feature engineering",)),
    SkillSpec("Computer Vision", "AI & Machine Learning", ("computer vision", "opencv")),
    SkillSpec("LLMs", "AI & Machine Learning", ("llm", "llms", "large language models", "langchain", "rag")),
    # Data Analysis
    SkillSpec("Pandas", "Data Analysis", ("pandas",)),
    SkillSpec("NumPy", "Data Analysis", ("numpy",)),
    SkillSpec("Data Visualization", "Data Analysis", ("data visualization", "matplotlib", "seaborn", "plotly", "chart.js", "power bi", "tableau")),
    SkillSpec("Statistics", "Data Analysis", ("statistics", "statistical analysis", "hypothesis testing")),
    SkillSpec("PyMuPDF", "Data Analysis", ("pymupdf", "fitz")),
    # Databases
    SkillSpec("SQLite", "Databases", ("sqlite", "sqlite3")),
    SkillSpec("PostgreSQL", "Databases", ("postgresql", "postgres")),
    SkillSpec("MySQL", "Databases", ("mysql",)),
    SkillSpec("MongoDB", "Databases", ("mongodb", "mongo")),
    SkillSpec("Redis", "Databases", ("redis",)),
    # Cloud Platforms
    SkillSpec("AWS", "Cloud Platforms", ("aws", "amazon web services", "ec2", "s3", "lambda")),
    SkillSpec("Azure", "Cloud Platforms", ("azure", "microsoft azure")),
    SkillSpec("GCP", "Cloud Platforms", ("gcp", "google cloud")),
    # Tools
    SkillSpec("Git", "Tools", ("git", "github", "gitlab")),
    SkillSpec("Docker", "Tools", ("docker", "containerization")),
    SkillSpec("Kubernetes", "Tools", ("kubernetes", "k8s")),
    SkillSpec("CI/CD", "Tools", ("ci/cd", "github actions", "jenkins")),
    SkillSpec("Linux", "Tools", ("linux", "ubuntu")),
    SkillSpec("Pytest", "Tools", ("pytest", "unit testing", "unittest")),
    SkillSpec("Agile", "Tools", ("agile", "scrum", "kanban")),
    SkillSpec("Data Structures", "Tools", ("data structures", "algorithms", "dsa")),
    SkillSpec("OOP", "Tools", ("oop", "object-oriented programming", "object oriented")),
    SkillSpec("System Design", "Tools", ("system design", "software architecture")),
)


def _compile_alias_pattern(alias: str) -> re.Pattern[str]:
    """Build a boundary-aware regex pattern that handles symbols like C++ and C#."""
    escaped = re.escape(alias)
    return re.compile(rf"(?<![A-Za-z0-9_]){escaped}(?![A-Za-z0-9_+#])", re.IGNORECASE)


_COMPILED_TAXONOMY: list[tuple[SkillSpec, list[re.Pattern[str]]]] = [
    (spec, [_compile_alias_pattern(alias) for alias in spec.aliases])
    for spec in SKILL_TAXONOMY
]


def extract_skills(text: str) -> list[dict[str, str]]:
    """Extract canonical technical skills and their categories from free text."""
    if not text or not text.strip():
        return []

    found: list[dict[str, str]] = []
    for spec, patterns in _COMPILED_TAXONOMY:
        if any(pattern.search(text) for pattern in patterns):
            found.append({"name": spec.name, "category": spec.category})

    return sorted(found, key=lambda item: (item["category"], item["name"]))


def get_taxonomy_summary() -> dict[str, list[str]]:
    """Return all supported canonical skills grouped by category."""
    grouped: dict[str, list[str]] = {}
    for spec in SKILL_TAXONOMY:
        grouped.setdefault(spec.category, []).append(spec.name)
    return grouped
