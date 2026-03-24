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

    # ── 4b. Spring Data pagination check ─────────────────────────────────────
    if "Page<" in content or "Pageable" in content or "PageRequest" in content:
        pagination_imports = {
            "Page":        "org.springframework.data.domain.Page",
            "Pageable":    "org.springframework.data.domain.Pageable",
            "PageRequest": "org.springframework.data.domain.PageRequest",
            "Sort":        "org.springframework.data.domain.Sort",
            "Slice":       "org.springframework.data.domain.Slice",
        }
        for cls, imp in pagination_imports.items():
            if cls+"<" in content or cls+" " in content or cls+"," in content:
                if imp not in import_block and "org.springframework.data.domain.*" not in import_block:
                    issues.append(f"MISSING IMPORT: {cls} requires 'import {imp};' — ensure spring-boot-starter-data-jpa is in pom.xml")

    # ── 4c. CORS / WebMvcConfigurer checks ───────────────────────────────────
    if "addCorsMappings" in content or "CorsRegistry" in content:
        if "import org.springframework.web.servlet.config.annotation.CorsRegistry" not in import_block            and "import org.springframework.web.servlet.config.annotation.*" not in import_block:
            issues.append("MISSING IMPORT: CorsRegistry requires 'import org.springframework.web.servlet.config.annotation.CorsRegistry;'")
        if "WebMvcConfigurer" in content and            "import org.springframework.web.servlet.config.annotation.WebMvcConfigurer" not in import_block            and "import org.springframework.web.servlet.config.annotation.*" not in import_block:
            issues.append("MISSING IMPORT: WebMvcConfigurer requires 'import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;'")

    # ── 4d. Unquoted string literals check ────────────────────────────────────
    # Detect common patterns where strings are missing quotes
    bad_patterns = [
        (r'\.allowedMethods\((?!"|\*)[A-Z]', 'allowedMethods() args must be quoted e.g. "GET", "POST"'),
        (r'\.allowedOriginPatterns\((?!")[^"]', 'allowedOriginPatterns() arg must be quoted e.g. "*"'),
        (r'\.addMapping\((?!")[^"]', 'addMapping() arg must be quoted e.g. "/api/**"'),
        (r'log\.(info|debug|warn|error)\((?!")[^"]', 'log.info/debug/warn/error() arg must be a quoted string'),
    ]
    import re as _re
    for pattern, msg in bad_patterns:
        if _re.search(pattern, content):
            issues.append(f"UNQUOTED STRING: {msg}")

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

    # Check for pagination support
    if ("Page" in content or "Pageable" in content) and "data-jpa" not in content and "spring-data" not in content:
        issues.append("MISSING DEPENDENCY: Page/Pageable used but spring-boot-starter-data-jpa not in pom.xml")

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


@tool
def auto_fix_pom_xml(project_path: str) -> str:
    """
    Automatically fix common pom.xml issues that cause build failures.
    Call this when mvn compile fails, BEFORE retrying the build.
    Fixes: missing Lombok annotation processor, missing data-jpa,
    missing compiler plugin, version mismatches.
    project_path: folder containing pom.xml
    """
    root = Path(project_path) if Path(project_path).is_absolute() else _output_root() / project_path
    pom_path = root / "pom.xml"
    if not pom_path.exists():
        return f"❌ No pom.xml at {root}"

    content = pom_path.read_text(encoding="utf-8")
    fixes = []

    # ── Fix 1: Add maven-compiler-plugin with Lombok annotation processor ──
    if "lombok" in content and "annotationProcessorPaths" not in content:
        # Insert before closing </plugins>
        lombok_processor = """
        <plugin>
            <groupId>org.apache.maven.plugins</groupId>
            <artifactId>maven-compiler-plugin</artifactId>
            <configuration>
                <annotationProcessorPaths>
                    <path>
                        <groupId>org.projectlombok</groupId>
                        <artifactId>lombok</artifactId>
                        <version>${lombok.version}</version>
                    </path>
                </annotationProcessorPaths>
            </configuration>
        </plugin>"""
        if "</plugins>" in content:
            content = content.replace("</plugins>", lombok_processor + "\n    </plugins>", 1)
            fixes.append("✅ Added maven-compiler-plugin with Lombok annotationProcessorPaths")

    # ── Fix 2: Add spring-boot-starter-data-jpa if Page/Pageable used but missing ──
    if "data-jpa" not in content and "spring-data" not in content:
        java_files = list(root.rglob("*.java"))
        needs_jpa = any(
            "Page<" in f.read_text(errors="ignore") or
            "Pageable" in f.read_text(errors="ignore") or
            "@Entity" in f.read_text(errors="ignore") or
            "JpaRepository" in f.read_text(errors="ignore")
            for f in java_files
        )
        if needs_jpa:
            jpa_dep = """
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-data-jpa</artifactId>
        </dependency>"""
            content = content.replace("</dependencies>", jpa_dep + "\n    </dependencies>", 1)
            fixes.append("✅ Added spring-boot-starter-data-jpa (needed for @Entity / Page / JpaRepository)")

    # ── Fix 3: Add java.version property if missing ──
    if "<java.version>" not in content:
        content = content.replace(
            "<properties>",
            "<properties>\n        <java.version>17</java.version>"
        )
        fixes.append("✅ Added <java.version>17</java.version> to properties")

    # ── Fix 4: Add lombok.version if using lombok without version ──
    if "lombok" in content and "<lombok.version>" not in content:
        content = content.replace(
            "<properties>",
            "<properties>\n        <lombok.version>1.18.30</lombok.version>"
        )
        fixes.append("✅ Added <lombok.version>1.18.30</lombok.version> to properties")

    if fixes:
        pom_path.write_text(content, encoding="utf-8")
        return "Auto-fix applied to pom.xml:\n" + "\n".join(fixes) + "\n\nNow retry mvn compile."
    else:
        return "ℹ️ No auto-fixable issues found in pom.xml. Review the compile error manually."


@tool
def auto_fix_java_file(relative_path: str) -> str:
    """
    Automatically fix common compile errors in a generated Java file.
    Call this when mvn compile reports errors for a specific .java file.
    Fixes: missing imports for @Slf4j, missing quotes in log/CORS methods,
    missing @Slf4j annotation when log is used.
    relative_path: path relative to generated_code output dir
    """
    target = _output_root() / relative_path
    if not target.exists():
        return f"❌ File not found: {target}"

    content = target.read_text(encoding="utf-8")
    original = content
    fixes = []

    # ── Fix 1: Missing @Slf4j import when log.* is used ──────────────────────
    if "log." in content:
        if "import lombok.extern.slf4j.Slf4j" not in content:
            # Add after package declaration
            content = re.sub(
                r'(package .*?;)',
                r'\1\nimport lombok.extern.slf4j.Slf4j;',
                content, count=1
            )
            fixes.append("✅ Added 'import lombok.extern.slf4j.Slf4j;'")

        if "@Slf4j" not in content:
            # Add before class/interface declaration
            content = re.sub(
                r'(public\s+(class|interface|enum|record)\s+)',
                r'@Slf4j\n\1',
                content, count=1
            )
            fixes.append("✅ Added @Slf4j annotation on class")

    # ── Fix 2: Unquoted strings in CORS/log methods ───────────────────────────
    # Fix: .allowedMethods(GET, POST, ...) → .allowedMethods("GET", "POST", ...)
    def quote_method_args(m):
        args = m.group(1)
        # Already has quotes
        if '"' in args: return m.group(0)
        quoted = ', '.join(f'"{a.strip()}"' for a in args.split(',') if a.strip())
        return m.group(0).replace(args, quoted)

    for method in ['allowedMethods', 'allowedHeaders', 'allowedOrigins', 'allowedOriginPatterns', 'exposedHeaders']:
        pattern = rf'\.{method}\(([^")\n]+)\)'
        new_content = re.sub(pattern, quote_method_args, content)
        if new_content != content:
            content = new_content
            fixes.append(f"✅ Fixed unquoted string args in .{method}()")

    # Fix: .addMapping(/api/**) → .addMapping("/api/**")
    content_new = re.sub(r'\.addMapping\((/[^")\n]+)\)', r'.addMapping("\1")', content)
    if content_new != content:
        content = content_new
        fixes.append('✅ Fixed unquoted path in .addMapping()')

    # Fix: log.info(Configuring...) → log.info("Configuring...")
    def quote_log(m):
        msg = m.group(2)
        if msg.startswith('"') or msg.startswith('+'): return m.group(0)
        return f'log.{m.group(1)}("{msg}")'
    content_new = re.sub(r'log\.(info|debug|warn|error)\(([^")\n][^)\n]*)\)', quote_log, content)
    if content_new != content:
        content = content_new
        fixes.append('✅ Fixed unquoted string in log.info/debug/warn/error()')

    # ── Fix 3: Missing CorsRegistry import ────────────────────────────────────
    if "CorsRegistry" in content and "import org.springframework.web.servlet.config.annotation.CorsRegistry" not in content:
        content = re.sub(r'(package .*?;)', r'\1\nimport org.springframework.web.servlet.config.annotation.CorsRegistry;\nimport org.springframework.web.servlet.config.annotation.WebMvcConfigurer;', content, count=1)
        fixes.append("✅ Added CorsRegistry + WebMvcConfigurer imports")

    if content != original:
        target.write_text(content, encoding="utf-8")
        return f"Auto-fix applied to {relative_path}:\n" + "\n".join(fixes) + "\n\nRetry mvn compile."
    elif fixes:
        target.write_text(content, encoding="utf-8")
        return f"Fixed {relative_path}:\n" + "\n".join(fixes)
    else:
        return f"ℹ️ No auto-fixable patterns found in {relative_path}. Review compile error manually."


@tool
def scan_existing_project(project_path: str) -> str:
    """
    Scan an already-generated project and return a full inventory of what exists.
    Call this FIRST when the user asks to update/add to an existing project.
    Returns: package structure, existing classes, endpoints, dependencies, and
    a summary of what is already implemented so DEV knows what NOT to duplicate.
    project_path: folder name under generated_code/
    """
    root = Path(project_path) if Path(project_path).is_absolute() else _output_root() / project_path
    if not root.exists():
        return f"❌ Project not found at {root}. Generate the project first."

    inventory = {
        "controllers": [],
        "services": [],
        "repositories": [],
        "entities": [],
        "dtos": [],
        "config_classes": [],
        "exceptions": [],
        "endpoints": [],
        "kafka": False,
        "security": False,
        "swagger": False,
        "dependencies": [],
    }

    # Scan Java files
    for f in root.rglob("*.java"):
        rel = str(f.relative_to(root))
        text = f.read_text(errors="ignore")

        if "@RestController" in text or "@Controller" in text:
            inventory["controllers"].append(rel)
            # Extract endpoints
            import re
            for m in re.finditer(r'@(Get|Post|Put|Delete|Patch)Mapping\("([^"]+)"\)', text):
                inventory["endpoints"].append(f"{m.group(1).upper()} {m.group(2)} ({f.name})")

        elif "@Service" in text:
            inventory["services"].append(rel)
        elif "@Repository" in text or "JpaRepository" in text or "CrudRepository" in text:
            inventory["repositories"].append(rel)
        elif "@Entity" in text:
            inventory["entities"].append(rel)
        elif "Request" in f.name or "Response" in f.name or "DTO" in f.name or "Dto" in f.name:
            inventory["dtos"].append(rel)
        elif "@Configuration" in text or "Config" in f.name:
            inventory["config_classes"].append(rel)
        elif "Exception" in f.name or "ExceptionHandler" in text:
            inventory["exceptions"].append(rel)

        if "KafkaTemplate" in text or "KafkaListener" in text or "@EnableKafka" in text:
            inventory["kafka"] = True
        if "SecurityConfig" in f.name or "SecurityFilterChain" in text:
            inventory["security"] = True
        if "swagger" in text.lower() or "springdoc" in text.lower() or "@OpenAPIDefinition" in text:
            inventory["swagger"] = True

    # Scan pom.xml for dependencies
    pom = root / "pom.xml"
    if pom.exists():
        pom_text = pom.read_text()
        import re
        deps = re.findall(r'<artifactId>([^<]+)</artifactId>', pom_text)
        inventory["dependencies"] = list(set(deps))

    lines = [
        f"=== Project Inventory: {root.name} ===",
        f"Controllers ({len(inventory['controllers'])}): {', '.join(f.split('/')[-1] for f in inventory['controllers']) or 'none'}",
        f"Services ({len(inventory['services'])}): {', '.join(f.split('/')[-1] for f in inventory['services']) or 'none'}",
        f"Repositories ({len(inventory['repositories'])}): {', '.join(f.split('/')[-1] for f in inventory['repositories']) or 'none'}",
        f"Entities ({len(inventory['entities'])}): {', '.join(f.split('/')[-1] for f in inventory['entities']) or 'none'}",
        f"DTOs ({len(inventory['dtos'])}): {', '.join(f.split('/')[-1] for f in inventory['dtos']) or 'none'}",
        f"Config classes: {', '.join(f.split('/')[-1] for f in inventory['config_classes']) or 'none'}",
        f"Exception classes: {', '.join(f.split('/')[-1] for f in inventory['exceptions']) or 'none'}",
        f"Existing endpoints: {chr(10).join('  • ' + e for e in inventory['endpoints']) if inventory['endpoints'] else '  none found'}",
        f"Kafka: {'✅ already configured' if inventory['kafka'] else '❌ not yet added'}",
        f"Security: {'✅ already configured' if inventory['security'] else '❌ not yet added'}",
        f"Swagger: {'✅ already configured' if inventory['swagger'] else '❌ not yet added'}",
        f"Dependencies in pom.xml: {', '.join(inventory['dependencies'][:15])}{'...' if len(inventory['dependencies']) > 15 else ''}",
        "",
        "Use this inventory to understand what already exists before making changes.",
        "Do NOT duplicate existing classes. ADD to them or create new ones alongside.",
    ]
    return "\n".join(lines)


@tool
def patch_existing_file(relative_path: str, instruction: str, new_content: str) -> str:
    """
    Update an existing generated file with new content.
    Use this when MODIFYING an existing file (e.g. adding a new endpoint to a controller,
    adding Kafka config to application.yml, adding a new dependency to pom.xml).
    Always read the file first with read_generated_file, understand its content,
    then produce the complete updated version.

    relative_path: path to the existing file relative to generated_code/
    instruction: brief description of what changed (for logging)
    new_content: the COMPLETE updated file content (not a diff — the full file)
    """
    target = _output_root() / relative_path
    if not target.exists():
        return f"❌ File not found: {target}. Use write_code_file to create new files."

    # Backup original
    backup = target.with_suffix(target.suffix + ".bak")
    backup.write_text(target.read_text(encoding="utf-8"), encoding="utf-8")

    target.write_text(new_content, encoding="utf-8")
    return (
        f"✅ Updated: {relative_path}\n"
        f"Change: {instruction}\n"
        f"Backup saved: {backup.name}\n"
        f"Run mvn compile to verify the change compiles."
    )


import shutil, datetime, json as _json

def _versions_dir() -> Path:
    p = _output_root().parent / "versions"
    p.mkdir(parents=True, exist_ok=True)
    return p

def _version_index_path() -> Path:
    return _versions_dir() / "index.json"

def _load_index() -> list:
    idx = _version_index_path()
    if idx.exists():
        try: return _json.loads(idx.read_text())
        except: pass
    return []

def _save_index(data: list):
    _version_index_path().write_text(_json.dumps(data, indent=2))


@tool
def snapshot_project(project_path: str, label: str = "") -> str:
    """
    Save a versioned snapshot of the current generated project.
    Call this automatically after every successful mvn compile,
    and whenever the user asks to save/checkpoint the project.
    Users can roll back to any snapshot at any time.
    project_path: folder under generated_code/
    label: short description e.g. 'initial generation', 'added kafka', 'added security'
    """
    root = Path(project_path) if Path(project_path).is_absolute() else _output_root() / project_path
    if not root.exists():
        return f"❌ Project not found: {root}"

    ts        = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    snap_name = f"{root.name}__{ts}"
    snap_dir  = _versions_dir() / snap_name

    shutil.copytree(str(root), str(snap_dir))

    index = _load_index()
    entry = {
        "id":           len(index) + 1,
        "project":      root.name,
        "snapshot_dir": snap_name,
        "label":        label or "snapshot",
        "timestamp":    datetime.datetime.now().isoformat(),
    }
    index.append(entry)
    _save_index(index)

    return (
        f"✅ Snapshot #{entry['id']} saved: '{label or 'snapshot'}'\n"
        f"Timestamp: {entry['timestamp']}\n"
        f"Location: {snap_dir}\n"
        f"Total snapshots for {root.name}: {sum(1 for e in index if e['project']==root.name)}\n"
        f"Use list_snapshots or restore_snapshot to manage versions."
    )


@tool
def list_snapshots(project_name: str = "") -> str:
    """
    List all saved snapshots (versions) of generated projects.
    Shows snapshot ID, label, and timestamp for each version.
    Use restore_snapshot to roll back to any of these.
    project_name: filter by project name (optional — leave empty to show all)
    """
    index = _load_index()
    if not index:
        return "No snapshots saved yet. Snapshots are created automatically after each successful build."

    filtered = [e for e in index if not project_name or e["project"] == project_name]
    if not filtered:
        return f"No snapshots found for project '{project_name}'."

    lines = [f"=== Snapshots{' for ' + project_name if project_name else ''} ===\n"]
    for e in reversed(filtered):  # newest first
        lines.append(
            f"  #{e['id']:3d} | {e['timestamp'][:16].replace('T',' ')} | "
            f"{e['project']:30s} | {e['label']}"
        )
    lines.append(f"\nTotal: {len(filtered)} snapshot(s)")
    lines.append("Use restore_snapshot(snapshot_id) to roll back to any version.")
    return "\n".join(lines)


@tool
def restore_snapshot(snapshot_id: int, project_path: str = "") -> str:
    """
    Restore a project to a previously saved snapshot (roll back to previous version).
    The current state is automatically backed up before restoring.
    snapshot_id: the ID shown in list_snapshots
    project_path: override destination (optional — uses original project path by default)
    """
    index = _load_index()
    entry = next((e for e in index if e["id"] == snapshot_id), None)
    if not entry:
        return f"❌ Snapshot #{snapshot_id} not found. Use list_snapshots to see available versions."

    snap_dir = _versions_dir() / entry["snapshot_dir"]
    if not snap_dir.exists():
        return f"❌ Snapshot directory missing: {snap_dir}"

    # Determine destination
    dest_name = project_path.strip() or entry["project"]
    dest = _output_root() / dest_name

    # Backup current state before overwriting
    if dest.exists():
        backup_label = f"pre-restore-from-#{snapshot_id}"
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = _versions_dir() / f"{dest_name}__backup_{ts}"
        shutil.copytree(str(dest), str(backup_dir))
        # Record backup in index
        bk_entry = {
            "id":           len(index) + 1,
            "project":      dest_name,
            "snapshot_dir": f"{dest_name}__backup_{ts}",
            "label":        backup_label,
            "timestamp":    datetime.datetime.now().isoformat(),
        }
        index.append(bk_entry)
        _save_index(index)
        # Remove current
        shutil.rmtree(str(dest))

    # Restore snapshot
    shutil.copytree(str(snap_dir), str(dest))

    return (
        f"✅ Rolled back to snapshot #{snapshot_id}: '{entry['label']}'\n"
        f"Snapshot timestamp: {entry['timestamp'][:16].replace('T',' ')}\n"
        f"Restored to: {dest}\n"
        f"Your previous state was backed up automatically (snapshot #{bk_entry['id'] if dest.exists() else 'N/A'})\n"
        f"Run mvn compile to verify the restored code builds correctly."
    )
