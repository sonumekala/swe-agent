"""
Code generation and file output tools for APEX Agent.
Writes generated Java, Python, YAML, and project scaffolding to disk.
"""

import os
import re
from pathlib import Path
from langchain_core.tools import tool


def _output_root() -> Path:
    p = Path(os.environ.get("OUTPUT_DIR", "./generated_code"))
    p.mkdir(parents=True, exist_ok=True)
    return p


@tool
def write_code_file(relative_path: str, content: str) -> str:
    """
    Write a generated code file to the output directory on disk.
    Use this to save every generated file: .java, .py, .xml, .yml, .json,
    Dockerfile, README.md, etc.
    relative_path example: 'com/jpmc/payment/service/PaymentService.java'
    Always use proper package/directory structure.
    """
    try:
        target = _output_root() / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"✅ Written: {target}"
    except Exception as e:
        return f"❌ Write error for {relative_path}: {e}"


@tool
def create_spring_boot_scaffold(
    artifact_id: str,
    group_id: str,
    java_version: str = "17",
    spring_boot_version: str = "3.2.0",
    dependencies: str = "web,data-jpa,actuator,lombok",
) -> str:
    """
    Generate a complete Spring Boot Maven project scaffold:
    pom.xml, directory structure, main Application class,
    application.yml, Dockerfile, .gitignore.
    Call this first when asked to implement a new Java/Spring Boot service.
    dependencies: comma-separated list e.g. 'web,data-jpa,kafka,actuator,lombok,security'
    """
    artifact = artifact_id.lower().replace(" ", "-")
    group    = group_id.lower()
    pkg      = group + "." + artifact.replace("-", "")
    pkg_path = pkg.replace(".", "/")
    main_cls = "".join(w.capitalize() for w in artifact.split("-")) + "Application"

    dep_map = {
        "web":       ("<groupId>org.springframework.boot</groupId>\n"
                      "            <artifactId>spring-boot-starter-web</artifactId>"),
        "data-jpa":  ("<groupId>org.springframework.boot</groupId>\n"
                      "            <artifactId>spring-boot-starter-data-jpa</artifactId>"),
        "actuator":  ("<groupId>org.springframework.boot</groupId>\n"
                      "            <artifactId>spring-boot-starter-actuator</artifactId>"),
        "lombok":    "<groupId>org.projectlombok</groupId>\n            <artifactId>lombok</artifactId>",
        "security":  ("<groupId>org.springframework.boot</groupId>\n"
                      "            <artifactId>spring-boot-starter-security</artifactId>"),
        "kafka":     ("<groupId>org.springframework.kafka</groupId>\n"
                      "            <artifactId>spring-kafka</artifactId>"),
        "h2":        "<groupId>com.h2database</groupId>\n            <artifactId>h2</artifactId>",
        "postgres":  "<groupId>org.postgresql</groupId>\n            <artifactId>postgresql</artifactId>",
    }

    dep_xml = "\n".join(
        f"        <dependency>\n            {dep_map[d]}\n        </dependency>"
        for d in [x.strip() for x in dependencies.split(",")]
        if d in dep_map
    )

    pom = f"""<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>{spring_boot_version}</version>
  </parent>
  <groupId>{group}</groupId>
  <artifactId>{artifact}</artifactId>
  <version>1.0.0-SNAPSHOT</version>
  <name>{artifact}</name>
  <properties>
    <java.version>{java_version}</java.version>
  </properties>
  <dependencies>
{dep_xml}
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-test</artifactId>
      <scope>test</scope>
    </dependency>
    <dependency>
      <groupId>org.mockito</groupId>
      <artifactId>mockito-core</artifactId>
      <scope>test</scope>
    </dependency>
  </dependencies>
  <build>
    <plugins>
      <plugin>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-maven-plugin</artifactId>
      </plugin>
    </plugins>
  </build>
</project>
"""

    app_class = f"""package {pkg};

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class {main_cls} {{
    public static void main(String[] args) {{
        SpringApplication.run({main_cls}.class, args);
    }}
}}
"""

    app_yml = f"""spring:
  application:
    name: {artifact}
  datasource:
    url: jdbc:h2:mem:testdb
    driver-class-name: org.h2.Driver
  jpa:
    hibernate:
      ddl-auto: update
    show-sql: true

server:
  port: 8080

management:
  endpoints:
    web:
      exposure:
        include: health,info,metrics
"""

    dockerfile = f"""FROM eclipse-temurin:{java_version}-jre-alpine
WORKDIR /app
COPY target/{artifact}-1.0.0-SNAPSHOT.jar app.jar
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "app.jar"]
"""

    gitignore = """target/
*.class
*.jar
*.war
.idea/
*.iml
.DS_Store
.env
"""

    root = _output_root() / artifact
    files = {
        "pom.xml": pom,
        f"src/main/java/{pkg_path}/{main_cls}.java": app_class,
        f"src/main/resources/application.yml": app_yml,
        f"src/test/java/{pkg_path}/.gitkeep": "",
        "Dockerfile": dockerfile,
        ".gitignore": gitignore,
    }

    written = []
    for rel, content in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        written.append(str(p.relative_to(_output_root())))

    return (
        f"✅ Spring Boot scaffold created: {root}\n"
        f"Package: {pkg}\n"
        f"Main class: {main_cls}\n"
        f"Files written:\n" + "\n".join(f"  • {f}" for f in written)
    )


@tool
def list_generated_files() -> str:
    """
    List all files that have been generated so far in the output directory.
    Use this to show the user what has been created.
    """
    root = _output_root()
    files = sorted(root.rglob("*"))
    files = [f for f in files if f.is_file()]
    if not files:
        return "No files generated yet."
    lines = [f"Generated files in {root}:\n"]
    for f in files:
        size = f.stat().st_size
        lines.append(f"  📄 {f.relative_to(root)}  ({size:,} bytes)")
    return "\n".join(lines)


@tool
def read_generated_file(relative_path: str) -> str:
    """
    Read back a previously generated file's content.
    Useful to review or continue editing a file that was already written.
    """
    try:
        target = _output_root() / relative_path
        return target.read_text(encoding="utf-8")
    except Exception as e:
        return f"Error reading {relative_path}: {e}"


# ─── Code Validation Tool ─────────────────────────────────────────────────────

@tool
def validate_java_file(relative_path: str, content: str) -> str:
    """
    Validate a generated Java file for common compile-time and runtime issues
    BEFORE writing it to disk. Call this before write_code_file for every .java file.
    Returns a list of issues found, or 'OK' if no issues detected.
    Always fix any reported issues before calling write_code_file.
    """
    issues = []
    lines  = content.split("\n")

    # ── 1. Package declaration ────────────────────────────────────────────────
    has_package = any(l.strip().startswith("package ") for l in lines[:5])
    if not has_package and relative_path.endswith(".java"):
        issues.append("MISSING: package declaration (must be first non-comment line)")

    # ── 2. Class / interface / enum / record declaration ──────────────────────
    class_pattern = re.compile(
        r'\b(public|protected|private)?\s*(abstract|final)?\s*(class|interface|enum|record)\s+\w+'
    )
    if not any(class_pattern.search(l) for l in lines):
        issues.append("MISSING: class/interface/enum/record declaration")

    # ── 3. Unmatched braces ───────────────────────────────────────────────────
    open_b  = content.count("{")
    close_b = content.count("}")
    if open_b != close_b:
        issues.append(f"BRACE MISMATCH: {open_b} '{{' vs {close_b} '}}' — likely missing closing brace")

    # ── 4. Import checks ──────────────────────────────────────────────────────
    used_annotations = re.findall(r'@(\w+)', content)
    import_block = "\n".join(l for l in lines if l.strip().startswith("import "))

    annotation_imports = {
        "Autowired":          "org.springframework.beans.factory.annotation.Autowired",
        "Service":            "org.springframework.stereotype.Service",
        "Repository":         "org.springframework.stereotype.Repository",
        "Component":          "org.springframework.stereotype.Component",
        "RestController":     "org.springframework.web.bind.annotation.RestController",
        "Controller":         "org.springframework.stereotype.Controller",
        "RequestMapping":     "org.springframework.web.bind.annotation.RequestMapping",
        "GetMapping":         "org.springframework.web.bind.annotation.GetMapping",
        "PostMapping":        "org.springframework.web.bind.annotation.PostMapping",
        "PutMapping":         "org.springframework.web.bind.annotation.PutMapping",
        "DeleteMapping":      "org.springframework.web.bind.annotation.DeleteMapping",
        "PathVariable":       "org.springframework.web.bind.annotation.PathVariable",
        "RequestBody":        "org.springframework.web.bind.annotation.RequestBody",
        "RequestParam":       "org.springframework.web.bind.annotation.RequestParam",
        "Valid":              "jakarta.validation.Valid",
        "NotNull":            "jakarta.validation.constraints.NotNull",
        "NotBlank":           "jakarta.validation.constraints.NotBlank",
        "Entity":             "jakarta.persistence.Entity",
        "Table":              "jakarta.persistence.Table",
        "Id":                 "jakarta.persistence.Id",
        "GeneratedValue":     "jakarta.persistence.GeneratedValue",
        "Column":             "jakarta.persistence.Column",
        "Transactional":      "org.springframework.transaction.annotation.Transactional",
        "Slf4j":              "lombok.extern.slf4j.Slf4j",
        "Data":               "lombok.Data",
        "Builder":            "lombok.Builder",
        "NoArgsConstructor":  "lombok.NoArgsConstructor",
        "AllArgsConstructor": "lombok.AllArgsConstructor",
        "RequiredArgsConstructor": "lombok.RequiredArgsConstructor",
        "Override":           None,   # java.lang — no import needed
        "SpringBootApplication": "org.springframework.boot.autoconfigure.SpringBootApplication",
        "Configuration":      "org.springframework.context.annotation.Configuration",
        "Bean":               "org.springframework.context.annotation.Bean",
        "ExceptionHandler":   "org.springframework.web.bind.annotation.ExceptionHandler",
        "ControllerAdvice":   "org.springframework.web.bind.annotation.ControllerAdvice",
        "RestControllerAdvice": "org.springframework.web.bind.annotation.RestControllerAdvice",
        "Operation":          "io.swagger.v3.oas.annotations.Operation",
        "Tag":                "io.swagger.v3.oas.annotations.tags.Tag",
        "ApiResponse":        "io.swagger.v3.oas.annotations.responses.ApiResponse",
    }

    for ann in set(used_annotations):
        expected_import = annotation_imports.get(ann)
        if expected_import and expected_import not in import_block:
            # Check if a wildcard import covers it
            pkg = ".".join(expected_import.split(".")[:-1])
            if f"import {pkg}.*" not in import_block:
                issues.append(f"MISSING IMPORT: @{ann} requires 'import {expected_import};'")

    # ── 5. Common runtime issues ──────────────────────────────────────────────
    if "NullPointerException" not in content:
        # Check for unguarded .get() on Optional without isPresent check
        if ".get()" in content and "isPresent()" not in content and "orElse" not in content and "orElseThrow" not in content:
            issues.append("RUNTIME RISK: Optional.get() used without isPresent()/orElse()/orElseThrow() — can throw NoSuchElementException")

    # ── 6. Spring Boot specific ───────────────────────────────────────────────
    if "@RestController" in content or "@Controller" in content:
        if "@RequestMapping" not in content and "Mapping" not in content:
            issues.append("WARNING: Controller class has no @RequestMapping or endpoint mappings")

    if "@Repository" in content or "JpaRepository" in content or "CrudRepository" in content:
        if "import org.springframework.data.jpa" not in import_block and "import org.springframework.data.repository" not in import_block:
            issues.append("MISSING IMPORT: Repository interface needs 'import org.springframework.data.jpa.repository.*' or similar")

    # ── 7. Return statement check for non-void methods ────────────────────────
    # Simple heuristic: if method signatures exist but no return statements at all
    has_non_void = re.search(r'\b(String|int|long|boolean|List|Optional|ResponseEntity|Object)\b\s+\w+\s*\(', content)
    if has_non_void and "return " not in content:
        issues.append("MISSING RETURN: Non-void method signatures found but no return statements — likely incomplete implementation")

    if not issues:
        return f"✅ VALIDATION PASSED: {relative_path} — no issues found"

    result = f"⚠️ VALIDATION ISSUES in {relative_path} ({len(issues)} found):\n"
    result += "\n".join(f"  {i+1}. {issue}" for i, issue in enumerate(issues))
    result += "\n\nFix all issues before writing the file to disk."
    return result


@tool
def validate_pom_xml(content: str) -> str:
    """
    Validate a generated pom.xml for common issues that cause build failures.
    Call this before writing pom.xml to disk.
    """
    issues = []

    if "<groupId>" not in content:
        issues.append("MISSING: <groupId>")
    if "<artifactId>" not in content:
        issues.append("MISSING: <artifactId>")
    if "<version>" not in content:
        issues.append("MISSING: <version>")
    if "spring-boot-starter-parent" not in content and "spring-boot-dependencies" not in content:
        issues.append("MISSING: Spring Boot parent or BOM dependency")
    if "<java.version>" not in content:
        issues.append("MISSING: <java.version> property — add <java.version>17</java.version>")

    # Check for duplicate dependencies
    dep_ids = re.findall(r'<artifactId>(.+?)</artifactId>', content)
    seen = set()
    for dep in dep_ids:
        if dep in seen and dep not in ("spring-boot-maven-plugin",):
            issues.append(f"DUPLICATE DEPENDENCY: {dep} appears more than once")
        seen.add(dep)

    # Swagger / springdoc check
    if "springdoc" in content and "swagger-ui" not in content and "webmvc-ui" not in content:
        issues.append("WARNING: springdoc-openapi dependency may need '-webmvc-ui' or '-webflux-ui' variant")

    if not issues:
        return "✅ pom.xml VALIDATION PASSED — no issues found"

    return f"⚠️ pom.xml ISSUES ({len(issues)}):\n" + "\n".join(f"  {i+1}. {iss}" for i, iss in enumerate(issues)) + "\nFix before writing."


import subprocess, time, urllib.request, urllib.error

@tool
def run_maven_build(project_path: str) -> str:
    """
    Run 'mvn compile' on the generated project to catch real compile errors.
    Call this AFTER all files have been written to disk.
    Returns build output. If errors are found, returns them so you can fix
    the relevant files and rebuild.
    project_path: absolute or relative path to the project root (where pom.xml lives)
    """
    root = Path(project_path) if Path(project_path).is_absolute() else _output_root() / project_path
    pom  = root / "pom.xml"
    if not pom.exists():
        return f"❌ No pom.xml found at {root} — cannot build"
    try:
        result = subprocess.run(
            ["mvn", "compile", "-q", "--batch-mode", "--no-transfer-progress"],
            cwd=str(root), capture_output=True, text=True, timeout=180
        )
        if result.returncode == 0:
            return f"✅ mvn compile SUCCESS for {root.name}"
        errors = result.stdout[-3000:] + result.stderr[-2000:]
        return f"❌ mvn compile FAILED for {root.name}:\n{errors}\n\nFix the errors in the relevant files and call run_maven_build again."
    except FileNotFoundError:
        return "❌ Maven (mvn) not found. Install with: brew install maven"
    except subprocess.TimeoutExpired:
        return "⚠️ Maven build timed out after 3 minutes"
    except Exception as e:
        return f"❌ Build error: {e}"


@tool
def start_and_verify_app(project_path: str, port: int = 8080, health_path: str = "/actuator/health") -> str:
    """
    Start the Spring Boot application with 'mvn spring-boot:run' and verify
    it starts successfully by hitting the health endpoint.
    Call this after a successful mvn compile to do end-to-end verification.
    project_path: path to project root (where pom.xml lives)
    port: server port (default 8080)
    health_path: health endpoint path (default /actuator/health)
    """
    root = Path(project_path) if Path(project_path).is_absolute() else _output_root() / project_path
    pom  = root / "pom.xml"
    if not pom.exists():
        return f"❌ No pom.xml at {root}"
    try:
        proc = subprocess.Popen(
            ["mvn", "spring-boot:run", "-q", "--batch-mode", "--no-transfer-progress"],
            cwd=str(root), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        url = f"http://localhost:{port}{health_path}"
        started = False
        for _ in range(30):   # wait up to 60s
            time.sleep(2)
            if proc.poll() is not None:
                out = proc.stdout.read()[-2000:]
                err = proc.stderr.read()[-2000:]
                return f"❌ App crashed on startup:\n{out}\n{err}"
            try:
                resp = urllib.request.urlopen(url, timeout=3)
                body = resp.read().decode()
                proc.terminate()
                return f"✅ App started successfully!\nHealth: {url} → {resp.status} {body[:200]}"
            except Exception:
                pass
        proc.terminate()
        return f"⚠️ App did not respond on {url} within 60s — check logs for startup errors"
    except FileNotFoundError:
        return "❌ Maven not found. Install: brew install maven"
    except Exception as e:
        return f"❌ Error starting app: {e}"


@tool
def write_maven_settings(
    repo_url: str = "",
    repo_id: str = "company-nexus",
    username: str = "",
    password: str = "",
    mirror_of: str = "*"
) -> str:
    """
    Write a custom Maven settings.xml with the company artifact repository.
    This tells Maven to download dependencies from your internal Nexus/Artifactory
    instead of Maven Central. Call this BEFORE running any Maven commands.
    repo_url:  e.g. https://nexus.yourcompany.com/repository/maven-public/
               Leave EMPTY to use default Maven Central (https://repo1.maven.org/maven2/)
    repo_id:   repository ID (used for authentication)
    username:  Nexus/Artifactory username (optional)
    password:  Nexus/Artifactory password or token (optional)
    mirror_of: which repos to mirror — '*' means all (default)
    """
    # If no URL provided, use Maven Central as default — no custom settings needed
    if not repo_url or not repo_url.strip():
        return (
            "ℹ️  No custom artifact repository provided.\n"
            "Maven will use the default: https://repo1.maven.org/maven2/ (Maven Central)\n"
            "No settings.xml changes needed — proceeding with standard Maven configuration."
        )
    # Custom repo configured — write settings.xml
    auth_block = ""
    if username and password:
        auth_block = f"""
  <servers>
    <server>
      <id>{repo_id}</id>
      <username>{username}</username>
      <password>{password}</password>
    </server>
  </servers>"""

    settings = f"""<?xml version="1.0" encoding="UTF-8"?>
<settings xmlns="http://maven.apache.org/SETTINGS/1.0.0">
{auth_block}
  <mirrors>
    <mirror>
      <id>{repo_id}</id>
      <mirrorOf>{mirror_of}</mirrorOf>
      <name>Company Artifact Repository</name>
      <url>{repo_url}</url>
    </mirror>
  </mirrors>
  <profiles>
    <profile>
      <id>company-repo</id>
      <repositories>
        <repository>
          <id>{repo_id}</id>
          <url>{repo_url}</url>
          <releases><enabled>true</enabled></releases>
          <snapshots><enabled>true</enabled></snapshots>
        </repository>
      </repositories>
    </profile>
  </profiles>
  <activeProfiles>
    <activeProfile>company-repo</activeProfile>
  </activeProfiles>
</settings>
"""
    settings_path = _output_root() / "maven-settings.xml"
    settings_path.write_text(settings, encoding="utf-8")

    # Also write to ~/.m2/settings.xml so Maven picks it up automatically
    m2_dir = Path.home() / ".m2"
    m2_dir.mkdir(exist_ok=True)
    m2_settings = m2_dir / "settings.xml"
    backup = m2_dir / "settings.xml.bak"
    if m2_settings.exists() and not backup.exists():
        m2_settings.rename(backup)
        note = f"(previous settings backed up to {backup})"
    else:
        note = ""
    m2_settings.write_text(settings, encoding="utf-8")

    return (
        f"✅ Maven settings.xml written:\n"
        f"  • {settings_path} (copy in output dir)\n"
        f"  • {m2_settings} (active — Maven will use this automatically) {note}\n"
        f"  Mirror: all requests → {repo_url}\n"
        f"  Auth: {'configured' if username else 'none (add username/password if needed)'}"
    )
