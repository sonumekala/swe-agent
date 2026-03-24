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
