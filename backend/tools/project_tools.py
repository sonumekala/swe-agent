"""
Chase Dev Associate — Project Tools
- create_project_with_options: presents tech stack choices to the user
- learn_chase_framework:       store JPMC-specific framework knowledge persistently
- learn_project_structure:     memorize a Bitbucket repo's folder/package layout
- remember_framework_pattern:  store any reusable JPMC code pattern
- recall_framework_knowledge:  retrieve everything learned about JPMC patterns
"""

import os
import json
from pathlib import Path
from langchain_core.tools import tool

# ─── Persistent knowledge store (simple JSON file) ───────────────────────────

KNOWLEDGE_FILE = Path(os.environ.get("OUTPUT_DIR", "./generated_code")).parent / "cda_knowledge.json"


def _load_knowledge() -> dict:
    if KNOWLEDGE_FILE.exists():
        try:
            return json.loads(KNOWLEDGE_FILE.read_text())
        except Exception:
            pass
    return {"frameworks": {}, "project_structures": {}, "patterns": []}


def _save_knowledge(kb: dict):
    KNOWLEDGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    KNOWLEDGE_FILE.write_text(json.dumps(kb, indent=2))


# ─── Tech Stack Definitions ───────────────────────────────────────────────────

TECH_OPTIONS = {
    "language": {
        "java":       "Java 17 — enterprise standard at JPMC",
        "python":     "Python 3.11 — data, Lambda, scripting",
        "typescript": "TypeScript — frontend (React/Angular) or Node.js APIs",
    },
    "framework": {
        "spring-boot":  "Spring Boot 3.x — JPMC standard Java microservice",
        "fastapi":      "FastAPI — Python async REST API",
        "react":        "React 18 — modern SPA frontend",
        "angular":      "Angular 16 — JPMC preferred enterprise frontend",
        "spring-batch": "Spring Batch — batch processing jobs",
        "spring-cloud": "Spring Cloud Stream — event-driven microservices",
    },
    "containerization": {
        "docker-only":  "Dockerfile only — simple local/CI builds",
        "kubernetes":   "Docker + Kubernetes (K8s) + Helm chart",
        "ecs-fargate":  "Docker + AWS ECS Fargate + CloudFormation/CDK",
        "openshift":    "Docker + OpenShift (JPMC internal platform)",
        "none":         "No containerization",
    },
    "event_driven": {
        "kafka":         "Apache Kafka + Spring Kafka (JPMC standard)",
        "aws-sqs-sns":   "AWS SQS/SNS — fully managed queuing",
        "eventbridge":   "AWS EventBridge — event bus / routing rules",
        "spring-stream": "Spring Cloud Stream (abstracted messaging)",
        "none":          "No event-driven messaging",
    },
    "database": {
        "postgresql":    "PostgreSQL (Spring Data JPA)",
        "oracle":        "Oracle DB (common at JPMC legacy systems)",
        "dynamodb":      "AWS DynamoDB (NoSQL, serverless)",
        "redis":         "Redis (cache / session store)",
        "none":          "No database",
    },
}


# ─── Tools ────────────────────────────────────────────────────────────────────

@tool
def create_project_with_options(project_name: str) -> str:
    """
    Present technology stack options to the user for a new project.
    ALWAYS call this first when the user asks to create a new application or service.
    This shows all available technology choices so the user can decide what they want.
    project_name: the name the user gave (e.g. 'fraud-detection-service', 'payment-ui')
    """
    lines = [
        f"## New Project: {project_name}",
        "",
        "Please choose your technology stack from the options below.",
        "Reply with your selections (e.g. 'Java, Spring Boot, Kubernetes, Kafka, PostgreSQL')",
        "",
    ]

    for category, options in TECH_OPTIONS.items():
        title = category.replace("_", " ").title()
        lines.append(f"### {title}")
        for key, desc in options.items():
            lines.append(f"  • **{key}** — {desc}")
        lines.append("")

    lines += [
        "---",
        "Example reply:",
        "> language=java, framework=spring-boot, containerization=kubernetes,",
        "> event_driven=kafka, database=postgresql",
        "",
        "Or just say:",
        "> Java, Spring Boot, Docker only, no events, PostgreSQL",
    ]

    return "\n".join(lines)


@tool
def learn_chase_framework(framework_name: str, description: str, key_annotations: str = "",
                           package_structure: str = "", example_config: str = "") -> str:
    """
    Permanently store knowledge about a JPMC-internal framework or Spring Boot starter.
    Call this whenever you discover a JPMC-specific framework, chassis, or starter library
    from Confluence docs or Bitbucket repos — so you can reuse this knowledge in future projects.

    framework_name: e.g. 'jpmc-audit-starter', 'jpmc-correlation-starter', 'jpmc-chassis'
    description:    what the framework does
    key_annotations: main annotations it provides (e.g. '@EnableAudit, @AuditEvent')
    package_structure: typical package layout when using this framework
    example_config: application.yml snippet or Java config example
    """
    kb = _load_knowledge()
    kb["frameworks"][framework_name] = {
        "description":       description,
        "key_annotations":   key_annotations,
        "package_structure": package_structure,
        "example_config":    example_config,
    }
    _save_knowledge(kb)
    return (
        f"✅ Learned and stored: '{framework_name}'\n"
        f"Description: {description}\n"
        f"This knowledge will be applied automatically in future projects.\n"
        f"Total frameworks known: {len(kb['frameworks'])}"
    )


@tool
def learn_project_structure(repo_name: str, structure_description: str,
                             base_package: str = "", notable_patterns: str = "") -> str:
    """
    Memorize the folder/package structure of a JPMC Bitbucket repository.
    Call this after browsing a Bitbucket repo so you follow the same structure
    in new projects for the same team or domain.

    repo_name: the Bitbucket repo slug (e.g. 'payment-service')
    structure_description: description of the folder layout
    base_package: root Java package (e.g. 'com.jpmc.payment')
    notable_patterns: any unusual or JPMC-specific structural choices
    """
    kb = _load_knowledge()
    kb["project_structures"][repo_name] = {
        "structure":        structure_description,
        "base_package":     base_package,
        "notable_patterns": notable_patterns,
    }
    _save_knowledge(kb)
    return (
        f"✅ Memorized project structure: '{repo_name}'\n"
        f"Base package: {base_package}\n"
        f"Total structures known: {len(kb['project_structures'])}"
    )


@tool
def remember_framework_pattern(pattern_name: str, language: str,
                                code_snippet: str, use_case: str) -> str:
    """
    Store a reusable JPMC code pattern — e.g. standard exception handler,
    correlation ID filter, audit annotation usage, Kafka consumer pattern.
    Call this when you see a pattern in Bitbucket that should be reused everywhere.

    pattern_name: short name (e.g. 'GlobalExceptionHandler', 'CorrelationIdFilter')
    language: 'java' or 'python'
    code_snippet: the actual code
    use_case: when and why to use this pattern
    """
    kb = _load_knowledge()
    kb["patterns"].append({
        "name":         pattern_name,
        "language":     language,
        "code_snippet": code_snippet,
        "use_case":     use_case,
    })
    _save_knowledge(kb)
    return (
        f"✅ Pattern stored: '{pattern_name}' ({language})\n"
        f"Use case: {use_case}\n"
        f"Total patterns known: {len(kb['patterns'])}"
    )


@tool
def recall_framework_knowledge(query: str = "") -> str:
    """
    Retrieve all stored JPMC framework knowledge, project structures, and code patterns.
    Call this BEFORE generating code for any JPMC project to apply accumulated knowledge.
    query: optional filter (e.g. 'kafka', 'audit', 'java') — leave empty to get everything.
    """
    kb = _load_knowledge()
    q = query.lower()

    frameworks = {
        k: v for k, v in kb["frameworks"].items()
        if not q or q in k.lower() or q in v.get("description", "").lower()
    }
    structures = {
        k: v for k, v in kb["project_structures"].items()
        if not q or q in k.lower() or q in v.get("base_package", "").lower()
    }
    patterns = [
        p for p in kb["patterns"]
        if not q or q in p["name"].lower() or q in p["language"].lower()
           or q in p["use_case"].lower()
    ]

    if not frameworks and not structures and not patterns:
        return (
            "No JPMC knowledge stored yet.\n"
            "Browse some Confluence pages and Bitbucket repos first — "
            "I'll learn from them automatically."
        )

    lines = [f"## Chase Dev Associate — Knowledge Base  (filter: '{query or 'all'}')"]

    if frameworks:
        lines.append(f"\n### Frameworks & Starters ({len(frameworks)})")
        for name, info in frameworks.items():
            lines.append(f"\n**{name}**")
            lines.append(f"  {info['description']}")
            if info.get("key_annotations"):
                lines.append(f"  Annotations: {info['key_annotations']}")
            if info.get("example_config"):
                lines.append(f"  Config snippet: {info['example_config'][:200]}")

    if structures:
        lines.append(f"\n### Project Structures ({len(structures)})")
        for repo, info in structures.items():
            lines.append(f"\n**{repo}** (package: {info.get('base_package', '?')})")
            lines.append(f"  {info['structure'][:300]}")
            if info.get("notable_patterns"):
                lines.append(f"  Patterns: {info['notable_patterns']}")

    if patterns:
        lines.append(f"\n### Code Patterns ({len(patterns)})")
        for p in patterns:
            lines.append(f"\n**{p['name']}** ({p['language']})")
            lines.append(f"  Use case: {p['use_case']}")
            lines.append(f"  ```{p['language']}\n  {p['code_snippet'][:400]}\n  ```")

    return "\n".join(lines)
