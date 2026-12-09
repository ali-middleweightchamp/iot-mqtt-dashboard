"""RAG-enabled coding agent for the IoT MQTT dashboard.

Workflow: retrieve docs -> Aider generates code -> automated tests ->
error-correction loop -> human approval -> git commit/push.

Usage:
    python agent.py --index            rebuild the knowledge base
    python agent.py --search "query"   demonstrate retrieval
    python agent.py                    run the development workflow
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import requests
from bs4 import BeautifulSoup

import config

# ---------------- Configuration ----------------

OLLAMA_URL = "http://127.0.0.1:11434"
EMBED_MODEL = "nomic-embed-text"
CODING_MODEL = "ollama_chat/qwen2.5-coder:3b"

DATABASE = Path("knowledge.json")
CONTEXT = Path("rag_context.md")
DEV_PROMPT = Path("prompts/dev_prompt.md")

CHUNK_SIZE = 1200
TOP_K = 4
MAX_ATTEMPTS = 3

# Files the agent may edit; tests are read-only for the model.
SOURCE_FILES = ["app.py", "sensor_store.py", "mqtt_service.py"]
TEST_FILES = ["test_app.py", "test_sensor_store.py", "test_mqtt_service.py"]
GIT_BRANCH = "main"

DOCUMENTATION = {
    "MQTT (Python)": [
        "https://pypi.org/project/paho-mqtt/",
        "https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html",
    ],
    "Flask": [
        "https://flask.palletsprojects.com/en/stable/quickstart/",
        "https://flask.palletsprojects.com/en/stable/testing/",
    ],
    "JSON": [
        "https://docs.python.org/3.12/library/json.html",
    ],
    "Concurrency / thread safety": [
        "https://docs.python.org/3.12/library/threading.html",
    ],
    "Real-time visualization": [
        "https://flask.palletsprojects.com/en/stable/patterns/javascript/",
        "https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch",
        "https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events",
    ],
    "Automated testing": [
        "https://docs.pytest.org/en/stable/how-to/fixtures.html",
        "https://docs.pytest.org/en/stable/how-to/monkeypatch.html",
        "https://docs.python.org/3.12/library/unittest.mock.html",
    ],
}

os.chdir(Path(__file__).resolve().parent)
os.environ["OLLAMA_API_BASE"] = OLLAMA_URL


# ---------------- RAG ----------------

def embed(texts):
    response = requests.post(
        OLLAMA_URL + "/api/embed",
        json={"model": EMBED_MODEL, "input": texts},
        timeout=300,
    )
    response.raise_for_status()
    return response.json()["embeddings"]


def build_knowledge():
    records = []
    for topic, urls in DOCUMENTATION.items():
        for url in urls:
            print(f"Downloading [{topic}]: {url}")
            response = requests.get(url, timeout=60)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            for tag in soup.select("script, style, nav, header, footer"):
                tag.decompose()
            main = soup.find("main") or soup.body
            text = main.get_text(" ", strip=True)
            chunks = [
                text[i:i + CHUNK_SIZE]
                for i in range(0, len(text), CHUNK_SIZE - 200)
            ]
            for start in range(0, len(chunks), 16):
                batch = chunks[start:start + 16]
                vectors = embed(["search_document: " + c for c in batch])
                for chunk, vector in zip(batch, vectors):
                    records.append({
                        "topic": topic,
                        "source": url,
                        "text": chunk,
                        "embedding": vector,
                    })
    DATABASE.write_text(json.dumps(records), encoding="utf-8")
    print("Indexed chunks:", len(records))


def search(query, top_k=TOP_K):
    records = json.loads(DATABASE.read_text(encoding="utf-8"))
    q = np.array(embed(["search_query: " + query])[0])
    vectors = np.array([r["embedding"] for r in records])
    scores = (vectors @ q) / (
        np.linalg.norm(vectors, axis=1) * np.linalg.norm(q) + 1e-12
    )
    indexes = np.argsort(scores)[-top_k:][::-1]
    return [(float(scores[i]), records[i]) for i in indexes]


def retrieve(task):
    sections = ["# Retrieved Technical Documentation"]
    for score, record in search(task):
        print(f"Retrieved ({score:.3f}) [{record['topic']}]: {record['source']}")
        sections.append(
            f"Source: {record['source']}\n\n{record['text']}"
        )
    CONTEXT.write_text("\n\n---\n\n".join(sections), encoding="utf-8")


def demo_search(query):
    for score, record in search(query):
        print(f"{score:.3f}  [{record['topic']}]  {record['source']}")
        print("    " + record["text"][:200].replace("\n", " ") + "...\n")


# ---------------- Commands ----------------

def run(command):
    result = subprocess.run(
        command, capture_output=True, text=True, errors="replace"
    )
    output = result.stdout + result.stderr
    print(output)
    return result.returncode, output


def existing(files):
    return [f for f in files if Path(f).exists()]


def test_project():
    """Automated testing commands: syntax check, unit tests, Flask smoke test."""
    code, output = run([sys.executable, "-m", "py_compile", *sorted(str(p) for p in Path(".").glob("*.py"))])
    if code != 0:
        return code, output
    code, output = run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"])
    if code != 0:
        return code, output
    return run([
        sys.executable, "-c",
        "from app import app; "
        "assert app.test_client().get('/').status_code == 200",
    ])


def generate_code(task):
    read_only = ["--read", str(CONTEXT), "--read", "config.py", "--read", str(DEV_PROMPT)]
    for t in existing(TEST_FILES):
        read_only += ["--read", t]
    return subprocess.run([
        "aider",
        "--model", CODING_MODEL,
        "--edit-format", "whole",
        "--map-tokens", "0",
        "--no-analytics",
        "--no-auto-commits",
        "--no-dirty-commits",
        "--yes-always",
        *read_only,
        "--message", task,
        *SOURCE_FILES,
    ]).returncode


def publish(task):
    """Git publication procedure (runs only after human approval)."""
    files = existing(SOURCE_FILES)
    for command in (
        ["git", "add", *files],
        ["git", "commit", "-m", "RAG agent: " + task],
    ):
        code, _ = run(command)
        if code != 0:
            print("Git operation failed.")
            return
    # Local mirror (used by the offline Jenkins job) always; GitHub when online.
    run(["git", "push", "local", GIT_BRANCH])
    code, _ = run(["git", "push", "origin", GIT_BRANCH])
    if code != 0:
        print("GitHub push failed (offline?). Pushed to the local mirror only.")
        return
    print("Code pushed. Jenkins will detect the repository update.")


# ---------------- Main workflow ----------------

def main():
    if "--index" in sys.argv:
        build_knowledge()
        return
    if "--search" in sys.argv:
        demo_search(" ".join(sys.argv[sys.argv.index("--search") + 1:]))
        return

    code, status = run(["git", "status", "--porcelain"])
    if code != 0 or status.strip():
        print("Start with a clean Git working tree.")
        return
    if not DATABASE.exists():
        build_knowledge()

    print("\nChecking existing project...")
    code, _ = test_project()
    if code != 0:
        print("Fix existing errors before starting.")
        return

    task = input("\nEnter development task: ")
    if not task.strip():
        return

    print("\nRetrieving documentation...")
    retrieve(task)

    context = (
        f"\nMQTT broker: {config.MQTT_HOST}:{config.MQTT_PORT}"
        f"\nTopics: {', '.join(config.TOPICS)}"
        "\nFollow prompts/dev_prompt.md and use the retrieved documentation."
        "\nPreserve existing functionality. Do not modify the existing tests."
    )
    prompt = task + context

    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(f"\nAttempt {attempt}/{MAX_ATTEMPTS}")
        if generate_code(prompt) != 0:
            print("Aider execution failed.")
            return
        code, output = test_project()
        if code == 0:
            print("\nAll automated checks passed.")
            break
        prompt = (
            task + context
            + "\nCorrect the following errors:\n" + output[-4000:]
        )
    else:
        print("Maximum correction attempts reached. Nothing was pushed.")
        return

    run(["git", "diff", "--", *existing(SOURCE_FILES)])
    code, changes = run(["git", "status", "--porcelain"])
    if code != 0 or not changes.strip():
        print("No changes to publish.")
        return

    if input("\nCommit and push changes to GitHub? (y/n): ").lower() != "y":
        print("Changes remain local.")
        return
    publish(task)


if __name__ == "__main__":
    main()
