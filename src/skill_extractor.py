"""Technical skill taxonomy and deterministic skill extraction."""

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
    # Web & Backend
    SkillSpec("Flask", "Web & Backend", ("flask",)),
    SkillSpec("Django", "Web & Backend", ("django", "drf", "django rest framework")),
    SkillSpec("FastAPI", "Web & Backend", ("fastapi",)),
    SkillSpec("HTML5", "Web & Backend", ("html", "html5")),
    SkillSpec("CSS3", "Web & Backend", ("css", "css3", "tailwind", "tailwindcss", "bootstrap")),
    SkillSpec("React", "Web & Backend", ("react", "reactjs", "react.js")),
    SkillSpec("Node.js", "Web & Backend", ("node.js", "nodejs", "express", "expressjs")),
    SkillSpec("REST APIs", "Web & Backend", ("rest api", "rest apis", "restful", "restful apis")),
    SkillSpec("GraphQL", "Web & Backend", ("graphql",)),
    SkillSpec("Microservices", "Web & Backend", ("microservices", "microservice")),
    # AI, ML & Data Science
    SkillSpec("Machine Learning", "AI & Data Science", ("machine learning", "ml")),
    SkillSpec("Deep Learning", "AI & Data Science", ("deep learning", "dl", "neural networks")),
    SkillSpec("NLP", "AI & Data Science", ("nlp", "natural language processing", "text mining")),
    SkillSpec("Scikit-learn", "AI & Data Science", ("scikit-learn", "sklearn")),
    SkillSpec("Pandas", "AI & Data Science", ("pandas",)),
    SkillSpec("NumPy", "AI & Data Science", ("numpy",)),
    SkillSpec("TensorFlow", "AI & Data Science", ("tensorflow", "tf")),
    SkillSpec("PyTorch", "AI & Data Science", ("pytorch",)),
    SkillSpec("TF-IDF", "AI & Data Science", ("tf-idf", "tfidf")),
    SkillSpec("Cosine Similarity", "AI & Data Science", ("cosine similarity",)),
    SkillSpec("Feature Engineering", "AI & Data Science", ("feature engineering",)),
    SkillSpec("Data Visualization", "AI & Data Science", ("data visualization", "matplotlib", "seaborn", "plotly", "chart.js", "power bi", "tableau")),
    SkillSpec("Statistics", "AI & Data Science", ("statistics", "statistical analysis", "hypothesis testing")),
    SkillSpec("Computer Vision", "AI & Data Science", ("computer vision", "opencv")),
    SkillSpec("LLMs", "AI & Data Science", ("llm", "llms", "large language models", "langchain", "rag")),
    SkillSpec("PyMuPDF", "AI & Data Science", ("pymupdf", "fitz")),
    # Databases
    SkillSpec("SQLite", "Databases", ("sqlite", "sqlite3")),
    SkillSpec("PostgreSQL", "Databases", ("postgresql", "postgres")),
    SkillSpec("MySQL", "Databases", ("mysql",)),
    SkillSpec("MongoDB", "Databases", ("mongodb", "mongo")),
    SkillSpec("Redis", "Databases", ("redis",)),
    # Cloud & DevOps
    SkillSpec("Git", "Cloud & DevOps", ("git", "github", "gitlab")),
    SkillSpec("Docker", "Cloud & DevOps", ("docker", "containerization")),
    SkillSpec("Kubernetes", "Cloud & DevOps", ("kubernetes", "k8s")),
    SkillSpec("AWS", "Cloud & DevOps", ("aws", "amazon web services", "ec2", "s3", "lambda")),
    SkillSpec("Azure", "Cloud & DevOps", ("azure", "microsoft azure")),
    SkillSpec("GCP", "Cloud & DevOps", ("gcp", "google cloud")),
    SkillSpec("CI/CD", "Cloud & DevOps", ("ci/cd", "github actions", "jenkins")),
    SkillSpec("Linux", "Cloud & DevOps", ("linux", "ubuntu")),
    # Testing & Engineering Practices
    SkillSpec("Pytest", "Testing & Practices", ("pytest", "unit testing", "unittest")),
    SkillSpec("Agile", "Testing & Practices", ("agile", "scrum", "kanban")),
    SkillSpec("Data Structures", "Testing & Practices", ("data structures", "algorithms", "dsa")),
    SkillSpec("OOP", "Testing & Practices", ("oop", "object-oriented programming", "object oriented")),
    SkillSpec("System Design", "Testing & Practices", ("system design", "software architecture")),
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
