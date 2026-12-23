import pytest
import os
import sys
import io
import json
from pathlib import Path

# Add backend to sys.path
backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import brain_db
import tools
from app import app, PLANET_MODELS, route_model_for_query, APP_VERSION

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

# =====================================================================
# 1. Model Registry & Truthful Routing Tests
# =====================================================================

def test_app_version_upgrade(client):
    assert APP_VERSION == "v2.0"

def test_planet_models_have_distinct_ids():
    model_ids = [m["model_id"] for m in PLANET_MODELS.values()]
    assert len(model_ids) == len(set(model_ids)), "Every planet must have a distinct real model ID"
    assert PLANET_MODELS["Saturn"]["model_id"] == "openai/gpt-oss-20b"
    assert PLANET_MODELS["Uranus"]["model_id"] == "qwen/qwen3.8-27b"
    assert PLANET_MODELS["Neptune"]["model_id"] == "openai/gpt-oss-120b"
    assert PLANET_MODELS["Mars"]["model_id"] == "gemini-3.8-flash"

def test_planet_themes_match_section_6_spec():
    assert PLANET_MODELS["Neptune"]["accent"] == "#A855F7"
    assert PLANET_MODELS["Uranus"]["accent"] == "#06B6D4"
    assert PLANET_MODELS["Mars"]["accent"] == "#EF4444"
    assert PLANET_MODELS["Saturn"]["accent"] == "#FACC15"

def test_models_endpoint(client):
    res = client.get("/api/models")
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert "models" in data
    planet_ids = [m["id"] for m in data["models"]]
    assert "Saturn" in planet_ids
    assert "Uranus" in planet_ids
    assert "Neptune" in planet_ids
    assert "Mars" in planet_ids

    uranus_entry = next(m for m in data["models"] if m["id"] == "Uranus")
    assert uranus_entry["provider"] == "groq"
    assert uranus_entry["model_id"] == "qwen/qwen3.8-27b"

    mars_entry = next(m for m in data["models"] if m["id"] == "Mars")
    assert mars_entry["provider"] == "gemini"
    assert mars_entry["model_id"] == "gemini-3.8-flash"

def test_capability_based_query_routing():
    # Coding queries route to Uranus
    m_code, r_code = route_model_for_query("def fibonacci(n): return n if n<=1 else fibonacci(n-1)+fibonacci(n-2)", "Auto")
    assert m_code == "Uranus"
    assert "code" in r_code.lower()

    # Multimodal queries (with attachments) route to Mars
    m_vision, r_vision = route_model_for_query("What is inside this screenshot?", "Auto", has_media=True)
    assert m_vision == "Mars"
    assert "multimodal" in r_vision.lower() or "vision" in r_vision.lower()

    # Deep reasoning / frontier logic queries route to Neptune
    m_deep, r_deep = route_model_for_query("Conduct a step-by-step rigorous logical analysis of distributed consensus under Byzantine faults", "Auto")
    assert m_deep == "Neptune"
    assert "reasoning" in r_deep.lower()

    # General queries route to Saturn
    m_gen, r_gen = route_model_for_query("Good morning, what should I eat for breakfast?", "Auto")
    assert m_gen == "Saturn"

# =====================================================================
# 2. Coding Studio & Tools Engine Tests
# =====================================================================

def test_execute_sandboxed_code_success():
    code = "result = sum(range(1, 101))\nprint(f'Sum: {result}')"
    res = tools.execute_sandboxed_code(code, "python")
    assert res["ok"] is True
    assert res["returncode"] == 0
    assert "Sum: 5050" in res["stdout"]

def test_execute_sandboxed_code_blocks_dangerous_calls():
    malicious = "import os\nos.system('echo hacked')"
    res = tools.execute_sandboxed_code(malicious, "python")
    assert res["ok"] is False
    assert "Execution blocked" in res["error"]

def test_generate_code_diff():
    orig = "def greet(name):\n    print('Hello ' + name)\n"
    mod = "def greet(name: str) -> None:\n    print(f'Hello, {name}!')\n"
    diff = tools.generate_code_diff(orig, mod)
    assert diff["ok"] is True
    assert diff["additions"] > 0
    assert diff["deletions"] > 0
    assert "Hello," in diff["diff"]

def test_review_code_snippet_clean():
    clean_code = "def add(a: int, b: int) -> int:\n    return a + b\n"
    review = tools.review_code_snippet(clean_code)
    assert review["ok"] is True
    assert len(review["issues"]) == 0
    assert review["line_count"] == 2

def test_review_code_snippet_detects_bad_patterns():
    bad_code = "def run(x):\n    try:\n        print(x)\n    except:\n        pass\n"
    review = tools.review_code_snippet(bad_code)
    assert review["ok"] is True
    assert any("bare 'except:'" in i["message"].lower() for i in review["issues"])

# =====================================================================
# 3. Data Studio Profiler Tests
# =====================================================================

def test_profile_dataset_csv():
    csv_bytes = b"id,name,score,active\n1,Alice,95.5,True\n2,Bob,88.0,True\n3,Charlie,,False\n4,David,72.3,True\n"
    profile = tools.profile_dataset(csv_bytes, "test_users.csv")
    assert profile["ok"] is True
    assert profile["total_rows"] == 4
    assert profile["total_cols"] == 4
    assert any(c["name"] == "score" for c in profile["columns"])
    score_col = next(c for c in profile["columns"] if c["name"] == "score")
    assert score_col["null_count"] == 1
    assert len(profile["sample_rows"]) == 4

# =====================================================================
# 4. Mission Control & Task Lifecycle Tests
# =====================================================================

def test_task_lifecycle_brain_db():
    steps = [
        {"title": "Audit security configs", "requires_approval": False},
        {"title": "Apply database migration", "requires_approval": True},
        {"title": "Verify system health", "requires_approval": False}
    ]
    task = brain_db.create_task(
        objective="Security & Migration Mission",
        acceptance_criteria="All checks passed",
        workspace="TestWorkspace",
        steps=steps
    )
    assert task is not None
    task_id = task["id"]
    assert task["objective"] == "Security & Migration Mission"
    assert task["state"] == "Queued"
    assert len(task["steps"]) == 3
    assert task["steps"][1]["requires_approval"] == 1

    # Step 1 update
    brain_db.update_task_step(task_id, 1, status="Completed", output_data="Audit passed")

    # Step 2 needs approval
    brain_db.update_task_step(task_id, 2, status="Waiting for Approval")
    brain_db.update_task_state(task_id, state="Waiting for Approval")

    updated = brain_db.get_task(task_id)
    assert updated["state"] == "Waiting for Approval"
    assert updated["steps"][1]["status"] == "Waiting for Approval"

    # Step 2 approved
    brain_db.update_task_step(task_id, 2, status="Completed", output_data="Migration applied", approved=True)
    brain_db.update_task_state(task_id, state="Running")

    # Step 3 completed
    brain_db.update_task_step(task_id, 3, status="Completed", output_data="All services online")
    brain_db.update_task_state(task_id, state="Completed", progress=100, result="Mission Accomplished")

    final = brain_db.get_task(task_id)
    assert final["state"] == "Completed"
    assert final["progress"] == 100

    # Delete task
    del_ok = brain_db.delete_task(task_id)
    assert del_ok is True
    assert brain_db.get_task(task_id) is None

# =====================================================================
# 5. Vaani Private Secure Vault Tests
# =====================================================================

def test_private_vault_auth_and_encryption():
    # Setup PIN
    setup_ok = brain_db.setup_vault_pin("987654")
    assert setup_ok is True
    assert brain_db.has_vault_pin() is True

    # Verify PIN
    assert brain_db.verify_vault_pin("987654") is True
    assert brain_db.verify_vault_pin("000000") is False

    # Store encrypted item
    saved = brain_db.save_vault_item(
        title="Prod API Secret",
        content="sk-antigravity-private-vault-token-xyz99",
        category="secret"
    )
    assert saved is not None
    item_id = saved["id"]

    # Retrieve items
    items = brain_db.list_vault_items()
    assert len(items) >= 1
    found = next((x for x in items if x["id"] == item_id), None)
    assert found is not None
    assert found["title"] == "Prod API Secret"
    assert found["content"] == "sk-antigravity-private-vault-token-xyz99"

    # Delete item
    del_ok = brain_db.delete_vault_item(item_id)
    assert del_ok is True

# =====================================================================
# 6. REST API Endpoints Verification
# =====================================================================

def test_code_run_api(client):
    res = client.post("/api/code/run", json={"code": "print(2 ** 10)", "language": "python"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert "1024" in data["stdout"]

def test_code_diff_api(client):
    res = client.post("/api/code/diff", json={"original": "a = 1", "modified": "a = 2"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert data["additions"] == 1
    assert data["deletions"] == 1

def test_tasks_api_lifecycle(client):
    # Create task
    create_res = client.post("/api/tasks/create", json={
        "title": "API Test Task",
        "description": "Integration test task",
        "steps": [{"title": "Step 1", "requires_approval": False}]
    })
    assert create_res.status_code == 200
    t_data = create_res.get_json()
    assert t_data["ok"] is True
    task_id = t_data["task_id"]

    # List tasks
    list_res = client.get("/api/tasks")
    assert list_res.status_code == 200
    tasks = list_res.get_json()["tasks"]
    assert any(t["id"] == task_id for t in tasks)

    # Action run
    action_res = client.post(f"/api/tasks/{task_id}/action", json={"action": "run"})
    assert action_res.status_code == 200
    assert action_res.get_json()["ok"] is True

    # Delete
    del_res = client.post(f"/api/tasks/{task_id}/action", json={"action": "delete"})
    assert del_res.status_code == 200
    assert del_res.get_json()["ok"] is True
