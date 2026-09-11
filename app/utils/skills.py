"""Skill vocabulary and extraction.

The matcher previously compared a resume and a job description with Jaccard
similarity over every token, including stopwords. That produces a number that
moves with document length rather than with fit, and it cannot say *which*
skills are missing — which is the only part a candidate can act on.

Extraction here is deliberately deterministic rather than model-driven: the
output is a claim about the candidate's own document, so it has to be
reproducible and explainable. The model's role is commentary on top, never the
source of the skill list.
"""

from __future__ import annotations

import re
from collections import OrderedDict

# canonical name -> (category, aliases). Aliases are matched case-insensitively
# on word boundaries, so "R" does not match "React" and "Go" does not match
# "Google".
SKILLS: "OrderedDict[str, tuple[str, tuple[str, ...]]]" = OrderedDict(
    {
        # Languages
        "Python": ("language", ("python",)),
        "JavaScript": ("language", ("javascript", "js", "es6")),
        "TypeScript": ("language", ("typescript", "ts")),
        "Java": ("language", ("java",)),
        "C++": ("language", ("c++", "cpp")),
        "C#": ("language", ("c#", "csharp")),
        "Go": ("language", ("golang", "go lang")),
        "Rust": ("language", ("rust",)),
        "Ruby": ("language", ("ruby",)),
        "PHP": ("language", ("php",)),
        "Swift": ("language", ("swift",)),
        "Kotlin": ("language", ("kotlin",)),
        "Scala": ("language", ("scala",)),
        "R": ("language", ("r language", "r programming")),
        "SQL": ("language", ("sql",)),
        "Bash": ("language", ("bash", "shell scripting")),
        # Frontend
        "React": ("frontend", ("react", "react.js", "reactjs")),
        "Next.js": ("frontend", ("next.js", "nextjs")),
        "Vue": ("frontend", ("vue", "vue.js", "vuejs")),
        "Angular": ("frontend", ("angular", "angularjs")),
        "Svelte": ("frontend", ("svelte", "sveltekit")),
        "Tailwind CSS": ("frontend", ("tailwind", "tailwindcss")),
        "HTML": ("frontend", ("html", "html5")),
        "CSS": ("frontend", ("css", "css3", "sass", "scss")),
        "Redux": ("frontend", ("redux",)),
        "Three.js": ("frontend", ("three.js", "threejs", "webgl")),
        # Backend
        "Node.js": ("backend", ("node.js", "nodejs", "node")),
        "Express": ("backend", ("express", "express.js")),
        "FastAPI": ("backend", ("fastapi",)),
        "Django": ("backend", ("django",)),
        "Flask": ("backend", ("flask",)),
        "Spring": ("backend", ("spring", "spring boot")),
        "Rails": ("backend", ("rails", "ruby on rails")),
        "GraphQL": ("backend", ("graphql",)),
        "REST APIs": ("backend", ("rest", "restful", "rest api", "rest apis")),
        "gRPC": ("backend", ("grpc",)),
        "Microservices": ("backend", ("microservice", "microservices")),
        # Data
        "PostgreSQL": ("data", ("postgresql", "postgres")),
        "MySQL": ("data", ("mysql", "mariadb")),
        "MongoDB": ("data", ("mongodb", "mongo")),
        "Redis": ("data", ("redis",)),
        "Elasticsearch": ("data", ("elasticsearch", "opensearch")),
        "Snowflake": ("data", ("snowflake",)),
        "Spark": ("data", ("spark", "pyspark", "apache spark")),
        "Kafka": ("data", ("kafka", "apache kafka")),
        "Airflow": ("data", ("airflow", "apache airflow")),
        "dbt": ("data", ("dbt",)),
        "ETL": ("data", ("etl", "elt", "data pipeline", "data pipelines")),
        "Pandas": ("data", ("pandas",)),
        "NumPy": ("data", ("numpy",)),
        "Tableau": ("data", ("tableau",)),
        "Power BI": ("data", ("power bi", "powerbi")),
        # ML / AI
        "Machine Learning": ("ml", ("machine learning", "ml")),
        "Deep Learning": ("ml", ("deep learning",)),
        "PyTorch": ("ml", ("pytorch", "torch")),
        "TensorFlow": ("ml", ("tensorflow", "keras")),
        "scikit-learn": ("ml", ("scikit-learn", "sklearn")),
        "NLP": ("ml", ("nlp", "natural language processing")),
        "Computer Vision": ("ml", ("computer vision", "opencv")),
        "LLMs": ("ml", ("llm", "llms", "large language model", "large language models")),
        "RAG": ("ml", ("rag", "retrieval augmented generation")),
        "LangChain": ("ml", ("langchain",)),
        "Vector Databases": ("ml", ("vector database", "vector databases", "faiss", "pinecone", "weaviate")),
        "MLOps": ("ml", ("mlops",)),
        # Cloud / infra
        "AWS": ("cloud", ("aws", "amazon web services")),
        "Azure": ("cloud", ("azure",)),
        "GCP": ("cloud", ("gcp", "google cloud")),
        "Docker": ("cloud", ("docker", "containerization")),
        "Kubernetes": ("cloud", ("kubernetes", "k8s")),
        "Terraform": ("cloud", ("terraform",)),
        "CI/CD": ("cloud", ("ci/cd", "cicd", "continuous integration", "continuous delivery")),
        "Jenkins": ("cloud", ("jenkins",)),
        "GitHub Actions": ("cloud", ("github actions",)),
        "Linux": ("cloud", ("linux", "unix")),
        "Serverless": ("cloud", ("serverless", "lambda", "cloud functions")),
        # Practice
        "Git": ("practice", ("git", "version control")),
        "Agile": ("practice", ("agile", "scrum", "kanban")),
        "Testing": ("practice", ("unit testing", "integration testing", "pytest", "jest", "test driven")),
        "System Design": ("practice", ("system design", "distributed systems")),
        "Monitoring": ("practice", ("monitoring", "observability", "prometheus", "grafana", "datadog")),
    }
)

CATEGORY_LABELS = {
    "language": "Languages",
    "frontend": "Frontend",
    "backend": "Backend",
    "data": "Data",
    "ml": "AI and ML",
    "cloud": "Cloud and infrastructure",
    "practice": "Engineering practice",
}


def _pattern_for(alias: str) -> re.Pattern[str]:
    """Word-boundary pattern that survives the symbols real skill names contain.

    `\b` does not work after "+" or "#", so the boundaries are asserted with
    lookarounds against the characters that may legitimately appear inside a
    skill token.
    """
    escaped = re.escape(alias)
    return re.compile(rf"(?<![A-Za-z0-9+#.]){escaped}(?![A-Za-z0-9+#])", re.IGNORECASE)


_COMPILED: dict[str, tuple[re.Pattern[str], ...]] = {
    canonical: tuple(_pattern_for(a) for a in aliases)
    for canonical, (_category, aliases) in SKILLS.items()
}


def extract_skills(text: str) -> list[str]:
    """Canonical skill names mentioned in `text`, in vocabulary order."""
    if not text:
        return []
    return [name for name, patterns in _COMPILED.items() if any(p.search(text) for p in patterns)]


def category_of(skill: str) -> str:
    entry = SKILLS.get(skill)
    return entry[0] if entry else "practice"
