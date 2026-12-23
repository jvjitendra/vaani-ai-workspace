"""
Vaani AI — Canonical Public Creator Profile & Deep Project Knowledge Base
Single source of truth extracted from https://jitendra-kumar-verma-portfolio.vercel.app/
and Jitendra_Kumar_Verma_Resume.pdf.
Provides section-aware retrieval + hierarchical Interactive Creator Explorer tree.
"""

from typing import Any, Dict, List, Optional, Tuple

CREATOR_SECTIONS: Dict[str, str] = {
    "identity": (
        "CREATOR IDENTITY:\n"
        "- Name: Jitendra Kumar Verma\n"
        "- Primary Role: Full-Stack Developer | Software Engineer\n"
        "- Degree Status: COMPLETED / GRADUATED in 2026 (B.E. in Computer Science & Engineering, Chandigarh University, 2023–2026, CGPA 7.32/10 — NOT a current student)\n"
        "- Location: Chandigarh, India (hometown: Bokaro, Jharkhand)\n"
        "- Rich Links (NEVER print raw URLs; always use these markdown links): "
        "[Visit Portfolio](https://jitendra-kumar-verma-portfolio.vercel.app/) | "
        "[View GitHub](https://github.com/jvjitendra) | "
        "[View LinkedIn Profile](https://www.linkedin.com/in/jvjitendra) | "
        "[View Resume PDF](https://jitendra-kumar-verma-portfolio.vercel.app/documents/Jitendra_Resume.pdf)\n"
        "- Summary: Jitendra Kumar Verma is a Full-Stack Developer and Software Engineer (B.E. in Computer Science & Engineering, "
        "Chandigarh University, 2023–2026) focused on clean architecture, deterministic developer tooling, scalable backend APIs, "
        "browser-native WebAssembly media utilities, and AI-powered workflows."
    ),
    "education": (
        "EDUCATION TIMELINE (Chronological: Bokaro -> Odisha -> Chandigarh University; no Class XII—entered B.E. via Lateral Entry/LEET after Diploma):\n"
        "1. Secondary School (Class X, CBSE) — Bharat Singh Public School, Bokaro, Jharkhand | CGPA: 8.2/10 (distinction in Mathematics & Science) | "
        "Leadership: Gandhi House Captain & Head; Top 5 academic standing (Class 6–10).\n"
        "2. Diploma in Engineering (CSE, 2020–2023) — Aryan Institute of Engineering & Technology (AIET), Bhubaneswar, Odisha | 71.81% | "
        "Leadership: Class Representative across all 6 semesters; Top 5 in cohort.\n"
        "3. B.E. in Computer Science & Engineering (LEET, 2023–2026) — COMPLETED / GRADUATED in 2026 | Chandigarh University, Gharuan, Punjab | CGPA: 7.32/10 | "
        "Leadership: Class Representative for 4 consecutive semesters (3rd–6th); Top 10 in university exams; Zero backlogs."
    ),
    "certifications": (
        "CERTIFICATIONS (6 Verified):\n"
        "1. Cloud Computing (Elite) — NPTEL, IIT Kharagpur\n"
        "2. Foundation of Cloud IoT & Edge Machine Learning (Elite) — NPTEL, IIT Kanpur\n"
        "3. Internet of Things: Design Concepts & Use Cases — NITTTR Chandigarh / SWAYAM\n"
        "4. Databases & SQL for Data Science with Python (Honours) — Coursera\n"
        "5. Introduction to Databases — Meta, Coursera\n"
        "6. Programming for Everybody (Python) — University of Michigan, Coursera"
    ),
    "achievements": (
        "ACHIEVEMENTS & RECOGNITION:\n"
        "- 10 Semesters Class Representative (CR) Leadership (4 semesters in B.E. CSE + 6 semesters in Diploma)\n"
        "- Zero Backlogs across the entire 3-year Lateral Entry B.E. CSE degree\n"
        "- Top 10 in university examinations (Chandigarh University) & Top 5 in Diploma (AIET) and Class X\n"
        "- Top 10 Hackathon & Technical Showcase Finalist\n"
        "- Gandhi House Captain & Head at Bharat Singh Public School, Bokaro"
    ),
    "experience": (
        "PROFESSIONAL EXPERIENCE — Marvedge (November 2026 – Present):\n"
        "- Role: Full-Stack Developer Intern ([Marvedge](https://marvedge.com/))\n"
        "- MP4 to GIF Converter & GIF Compressor: Engineered client-side media processing utilities using WebAssembly (FFmpeg.wasm), Web Workers, and Canvas APIs, achieving 450.4 KB -> 61.2 KB (~86% size reduction) in verified sample compression tests.\n"
        "- Favicon Generator: Built an in-browser multi-size favicon synthesis tool with image cropping, cross-size visual consistency checks, and instant preview.\n"
        "- Shared Video Core & QA: Contributed to reusable video-processing architecture, TypeScript typechecks, Vitest (JSDOM & Node) suites, and browser smoke testing.\n"
        "- Security & Workflow: Implemented per-request CSP nonce handling, strict-dynamic policies, security headers, and Git/PR workflows."
    ),
    "skills": (
        "CATEGORIZED TECHNICAL SKILLS:\n"
        "- Programming Languages: Python, JavaScript, TypeScript, Java, C++, SQL\n"
        "- Frontend Development: React, Next.js, Vite, HTML5, CSS3, Tailwind CSS, Web Workers, Canvas API, Web Audio API\n"
        "- Backend & APIs: FastAPI, Flask, Node.js, Express.js, REST APIs, SQLAlchemy, Pydantic\n"
        "- Databases: PostgreSQL, MySQL, SQLite (including FTS5)\n"
        "- AI & Intelligent Apps: Google Gemini API, Groq API, NVIDIA Nemotron NIM, AST Parsing, Prompt Engineering\n"
        "- Testing & QA: Vitest (JSDOM & Node), Pytest, Browser Smoke & Regression Testing\n"
        "- DevOps & Tools: Git, GitHub, Docker, Postman, Vercel\n"
        "- Security & Performance: CSP Nonces, strict-dynamic, JWT Auth, AES/Fernet Encryption, WebAssembly (FFmpeg.wasm)\n"
        "- Spoken Languages: Hindi (Native), English (Fluent), Punjabi (Conversational), Odia (Conversational), Bengali (Understands)"
    ),
    "interests_travel": (
        "INTERESTS, HOBBIES & TRAVEL (Beyond The Code — Mountain Roads & Clear Horizons):\n"
        "- Passionate about Royal Enfield motorcycle journeys across mountain passes, high ridges, and open highways to stay sharp and reset.\n"
        "- Documented Field Logs: Chandigarh (Midnight Monochrome, Rock Garden), Mussoorie (Uttarakhand), Barog Tunnel, Kasol (Parvati Valley off-road trails), Shimla, Chail, Jibhi, and Manali (Himachal Pradesh)."
    ),
    "project_devpilot": (
        "PROJECT 1: DevPilot — Deterministic AI Developer Workspace & Verification Engine (8th Sem Capstone, 2026, Production)\n"
        "- Links: [Explore DevPilot](https://dev-pilot-ten.vercel.app/) | [View GitHub Repository](https://github.com/jvjitendra/DevPilot)\n"
        "- Problem & Purpose: Replaces unguided, hallucination-prone AI code generation with a bounded, verifiable workflow so AI edits never break local repositories.\n"
        "- Features & Workflow: 9-stage deterministic pipeline (AST context extraction -> symbol table analysis -> diff planning -> sandboxed patch generation -> isolated Pytest verification gate -> mandatory human-in-the-loop approval). Zero code exfiltration; AES/Fernet encrypted multi-provider API keys.\n"
        "- Architecture & Stack: Dual-tier design with React/TypeScript/Vite client-side control hub and local Python/FastAPI orchestration engine, AST Parser, Pytest, AES/Fernet.\n"
        "- Jitendra's Contributions: Architected the 9-stage deterministic pipeline, AST-based code planning, Pytest verification gates, and encrypted credential storage."
    ),
    "project_vaani": (
        "PROJECT 2: Vaani AI Workspace — Calm, Multi-Modal Thought Canvas & Conversational Intelligence (7th Sem System, 2025, Deployed)\n"
        "- Links: [Explore Vaani AI Workspace](https://vaani-ai-workspace-frontend.vercel.app/) | [View GitHub Repository](https://github.com/jvjitendra/vaani-ai-workspace)\n"
        "- Problem & Purpose: Built to unify multi-model AI querying, document/Excel intelligence, voice interaction, and workspace tools in a calm, distraction-free interface.\n"
        "- Features & Workflow: Streaming chat, capability-based multi-provider routing (NVIDIA Nemotron, Groq, Gemini), full-screen Siri-style Voice Mode (Web Audio API), PDF/DOCX/XLSX/OCR document intelligence, SQLite FTS5 memory, and interactive seasonal canvas physics.\n"
        "- Architecture & Stack: Python (Flask) backend with SQLite/FTS5, PyMuPDF/Tesseract OCR, openpyxl/pandas; Frontend in JavaScript/React/Vite, HTML5/CSS3, Tailwind CSS, Canvas API, Web Audio API.\n"
        "- Jitendra's Contributions: Conceived, architected, and engineered the end-to-end platform, multi-provider router, document engine, voice pipeline, and interactive UI."
    ),
    "project_taskflow": (
        "PROJECT 3: TaskFlow — High-Focus Task Lifecycle & Priority Management Platform (6th Sem Product, 2025, Deployed)\n"
        "- Links: [View TaskFlow](https://task-manager-frontend-tau-lemon.vercel.app) | [View GitHub Repository](https://github.com/jvjitendra/task-manager)\n"
        "- Problem & Purpose: Eliminates workspace clutter by enforcing clear priority lanes, state persistence, and streamlined task lifecycle transitions.\n"
        "- Features & Workflow: Server-side password hashing, stateless JWT authentication with token renewal, optimistic UI updates for immediate priority reordering, and graceful offline fallbacks.\n"
        "- Architecture & Stack: Decoupled full-stack architecture with React frontend, Node.js & Express REST API backend, PostgreSQL relational database, and JWT Auth.\n"
        "- Jitendra's Contributions: Designed and built the full-stack architecture, PostgreSQL relational schema, JWT auth flow, REST endpoints, and React frontend."
    ),
    "project_flipkart": (
        "PROJECT 4: Flipkart Sales Intelligence Dashboard — Interactive Retail Analytics & Revenue Optimization Suite (5th Sem BI Suite, 2024)\n"
        "- Problem & Purpose: Models Flipkart e-commerce transactional data to uncover category-level profit margins, customer return behaviors, regional demand spikes, and sales velocity.\n"
        "- Features & Workflow: Multi-stage Power Query ETL pipeline, star schema data model (sales, logistics, returns, customers), custom DAX measures (moving averages, profit margin variances, YoY growth, churn, discount elasticity), and interactive geographic/brand drill-down.\n"
        "- Stack: Power BI, DAX, Power Query, Excel, Data Modeling, Exploratory Data Analysis.\n"
        "- Jitendra's Contributions: Built the ETL data sanitation pipeline (eliminating duplicate SKU identifiers), star schema, DAX measures, and interactive BI views."
    ),
    "project_idcard": (
        "PROJECT 5: AI-Driven ID Verification & Card Synthesis — Automated Identity Credential Synthesis & QR Checksum Verification (5th Sem Security, 2024)\n"
        "- Problem & Purpose: Generates standardized, tamper-evident institutional identity cards completely offline to preserve identity privacy.\n"
        "- Features & Workflow: Strict regex validation schemas (dates, contacts, postal codes), 300 DPI high-resolution ID card rasterization via Pillow (PIL), and high-density QR code generation with pipe-delimited multi-attribute payloads and BMP verification.\n"
        "- Stack: Python, Pillow (PIL), QR Code, Regex, Data Validation, CLI.\n"
        "- Jitendra's Contributions: Engineered the validation schemas, 300 DPI card rendering pipeline, and QR checksum payload synthesis."
    ),
    "project_attendance": (
        "PROJECT 6: Student Attendance & User Management REST API (4th Sem Backend, 2024)\n"
        "- Problem & Purpose: Provides a secure, layered backend service for user authentication, student attendance tracking, hierarchical role-based access control (RBAC), and session auditing.\n"
        "- Features & Workflow: Granular RBAC with role inheritance (Superadmin, Faculty, Auditor, Student), Argon2/bcrypt password hashing, declarative Pydantic validation, database transaction safety, and live OpenAPI (Swagger) documentation.\n"
        "- Architecture & Stack: Layered architecture (Controller -> Service -> DAO -> Database) using Python, FastAPI, PostgreSQL, SQLAlchemy, Pydantic, Pytest, Swagger UI.\n"
        "- Jitendra's Contributions: Designed the layered backend architecture, RBAC permission model, Pydantic schemas, and automated Pytest suite."
    ),
}

_ALL_PROJECTS = (
    "project_devpilot",
    "project_vaani",
    "project_taskflow",
    "project_flipkart",
    "project_idcard",
    "project_attendance",
)

# Hierarchical tree for the Interactive Creator Knowledge Explorer (/api/creator/explore)
CREATOR_EXPLORER_TREE: Dict[str, Any] = {
    "title": "Explore More About My Creator",
    "categories": [
        {
            "id": "career_journey",
            "label": "Career Journey",
            "content": (
                "Jitendra Kumar Verma is a **Full-Stack Developer & Software Engineer** based in Chandigarh, India. "
                "Starting from Bharat Singh Public School in Bokaro, Jharkhand, he completed a Diploma in CSE at AIET Bhubaneswar, "
                "earned his B.E. in CSE (LEET) at Chandigarh University (2023–2026, 7.32 CGPA, zero backlogs), and is currently "
                "working as a Full-Stack Developer Intern at Marvedge while building deterministic AI and full-stack systems."
            ),
            "links": [
                {"label": "Visit Portfolio", "url": "https://jitendra-kumar-verma-portfolio.vercel.app/"},
                {"label": "View LinkedIn Profile", "url": "https://www.linkedin.com/in/jvjitendra"},
                {"label": "View GitHub", "url": "https://github.com/jvjitendra"},
            ],
        },
        {
            "id": "current_experience",
            "label": "Current Experience",
            "content": (
                "**Marvedge — Full-Stack Developer Intern** (Nov 2026 – Present)\n"
                "• **MP4 to GIF & GIF Compressor:** Client-side WebAssembly (FFmpeg.wasm) & Canvas API tools achieving ~86% size reduction (450.4 KB → 61.2 KB) in sample tests.\n"
                "• **Favicon Generator:** In-browser multi-size icon synthesis with cropping and cross-size consistency checks.\n"
                "• **Shared Video Core, QA & Security:** Reusable video-processing utilities, Vitest (JSDOM & Node) suites, TypeScript checks, and CSP nonce / strict-dynamic security."
            ),
            "links": [{"label": "Visit Marvedge", "url": "https://marvedge.com/"}],
        },
        {
            "id": "education",
            "label": "Education",
            "content": (
                "1. **B.E. in Computer Science & Engineering (LEET)** — Chandigarh University, Punjab (2023–2026, **Completed / Graduated 2026**) | CGPA: 7.32/10 | 4-semester Class Representative, Top 10, Zero Backlogs.\n"
                "2. **Diploma in Engineering (CSE)** — AIET, Bhubaneswar, Odisha (2020–2023) | 71.81% | 6-semester Class Representative, Top 5.\n"
                "3. **Class X (CBSE)** — Bharat Singh Public School, Bokaro, Jharkhand | CGPA: 8.2/10 | Gandhi House Captain & Head, Top 5."
            ),
            "links": [],
        },
        {
            "id": "certifications",
            "label": "Certifications",
            "content": (
                "• **Cloud Computing (Elite)** — NPTEL, IIT Kharagpur\n"
                "• **Foundation of Cloud IoT & Edge Machine Learning (Elite)** — NPTEL, IIT Kanpur\n"
                "• **Internet of Things: Design Concepts & Use Cases** — NITTTR Chandigarh / SWAYAM\n"
                "• **Databases & SQL for Data Science with Python (Honours)** — Coursera\n"
                "• **Introduction to Databases** — Meta, Coursera\n"
                "• **Programming for Everybody (Python)** — University of Michigan, Coursera"
            ),
            "links": [],
        },
        {
            "id": "projects",
            "label": "Projects",
            "is_projects_root": True,
            "projects": [
                {
                    "id": "devpilot",
                    "label": "DevPilot",
                    "sections": {
                        "Overview": "Deterministic AI Developer Workspace & Verification Engine (8th Sem Capstone, 2026). Replaces unguided AI code generation with a bounded, verifiable workflow.",
                        "What Makes It Special": "Zero code exfiltration, mandatory human-in-the-loop approval gate, and isolated Pytest verification before any patch touches the repository.",
                        "Features": "9-stage deterministic pipeline: AST context extraction → symbol table analysis → diff planning → sandboxed patch generation → Pytest validation → human approval.",
                        "Architecture": "Dual-tier architecture: React/TypeScript/Vite client-side control hub paired with a local Python/FastAPI orchestration engine.",
                        "Technology Stack": "Python, FastAPI, React, TypeScript, Vite, AST Parser, Pytest, AES/Fernet Encryption.",
                        "Jitendra's Contributions": "Architected the 9-stage deterministic pipeline, AST-based code planning, Pytest verification gates, and encrypted credential storage.",
                        "Technical Challenges": "Preventing hallucinated edits and securing multi-provider API keys locally—solved via bounded AST context and AES/Fernet symmetric encryption.",
                        "Repository & Demo": "Explore the live deployment and source code below.",
                    },
                    "links": [
                        {"label": "Explore DevPilot", "url": "https://dev-pilot-ten.vercel.app/"},
                        {"label": "View GitHub Repository", "url": "https://github.com/jvjitendra/DevPilot"},
                    ],
                },
                {
                    "id": "vaani",
                    "label": "Vaani AI Workspace",
                    "sections": {
                        "Overview": "Calm, Multi-Modal Thought Canvas & Conversational Intelligence (7th Sem System, 2025) unifying AI chat, document intelligence, and voice.",
                        "What Makes It Special": "Capability-based multi-provider failover (NVIDIA Nemotron, Groq, Gemini), full-screen Siri-style Voice Mode, and interactive seasonal canvas physics.",
                        "Features": "Streaming chat, PDF/DOCX/XLSX/OCR document intelligence, SQLite FTS5 memory, 10 cosmic themes, and intent presets (Plan, Learn, Build, Research).",
                        "Architecture": "Python (Flask) backend with SQLite/FTS5, PyMuPDF/Tesseract OCR, openpyxl/pandas; Frontend in JavaScript/React/Vite, Canvas API, Web Audio API.",
                        "Technology Stack": "Python, Flask, JavaScript, React, Tailwind CSS, SQLite FTS5, Web Audio API, NVIDIA/Groq/Gemini.",
                        "Jitendra's Contributions": "Conceived, architected, and engineered the end-to-end platform, multi-provider router, document engine, voice pipeline, and interactive UI.",
                        "Technical Challenges": "Eliminating provider lock-in and silent upload cancellations—solved via error-classified failover routing and isolated request controllers.",
                        "Repository & Demo": "Explore the live deployment and source code below.",
                    },
                    "links": [
                        {"label": "Explore Vaani AI Workspace", "url": "https://vaani-ai-workspace-frontend.vercel.app/"},
                        {"label": "View GitHub Repository", "url": "https://github.com/jvjitendra/vaani-ai-workspace"},
                    ],
                },
                {
                    "id": "taskflow",
                    "label": "TaskFlow",
                    "sections": {
                        "Overview": "High-Focus Task Lifecycle & Priority Management Platform (6th Sem Product, 2025) engineered for clarity and state persistence.",
                        "What Makes It Special": "Zero cognitive overload with optimistic UI updates for instant priority reordering and graceful offline fallbacks.",
                        "Features": "Server-side password hashing, stateless JWT authentication with token renewal, priority lanes, and relational task status mappings.",
                        "Architecture": "Decoupled full-stack system: React frontend communicating with a Node.js & Express REST API backed by PostgreSQL.",
                        "Technology Stack": "React, Node.js, Express, PostgreSQL, JWT Auth, REST API.",
                        "Jitendra's Contributions": "Designed and built the full-stack architecture, PostgreSQL relational schema, JWT auth flow, REST endpoints, and React frontend.",
                        "Technical Challenges": "Keeping priority reordering instantaneous while preserving relational consistency—solved with optimistic UI updates and clean REST state transitions.",
                        "Repository & Demo": "Explore the live deployment and source code below.",
                    },
                    "links": [
                        {"label": "View TaskFlow", "url": "https://task-manager-frontend-tau-lemon.vercel.app"},
                        {"label": "View GitHub Repository", "url": "https://github.com/jvjitendra/task-manager"},
                    ],
                },
                {
                    "id": "flipkart",
                    "label": "Flipkart Sales Intelligence",
                    "sections": {
                        "Overview": "Interactive Retail Analytics & Revenue Optimization Suite (5th Sem BI Suite, 2024) modeling e-commerce transactional data.",
                        "What Makes It Special": "Connects sales, logistics, returns, and customers in a unified star schema with advanced DAX profitability and churn measures.",
                        "Features": "Multi-stage Power Query ETL, moving averages, profit margin variances, YoY growth, return frequency, and geographic/brand drill-downs.",
                        "Architecture": "Power Query ETL pipeline -> Star Schema Data Model -> Custom DAX Measures -> Interactive Power BI Dashboard.",
                        "Technology Stack": "Power BI, DAX, Power Query, Excel, Data Modeling, EDA.",
                        "Jitendra's Contributions": "Built the ETL data sanitation pipeline, star schema, DAX measures, and interactive BI views.",
                        "Technical Challenges": "Duplicated SKU identifiers skewing return metrics—solved via Power Query deduplication and sanitation.",
                        "Repository & Demo": "Portfolio showcase project (no public repository linked).",
                    },
                    "links": [],
                },
                {
                    "id": "idcard",
                    "label": "AI-Driven ID Verification",
                    "sections": {
                        "Overview": "Automated Identity Credential Synthesis & QR Checksum Verification (5th Sem Security, 2024).",
                        "What Makes It Special": "Zero-dependency offline operation ensuring identity privacy with 300 DPI rasterization and tamper-resistant QR checksums.",
                        "Features": "Strict regex validation schemas, 300 DPI Pillow ID card rendering, and high-density pipe-delimited QR verification payloads.",
                        "Architecture": "Python CLI pipeline: Regex Validator -> Pillow 300 DPI Renderer -> QR Payload Encoder & BMP Verifier.",
                        "Technology Stack": "Python, Pillow (PIL), QR Code, Regex, Data Validation, CLI.",
                        "Jitendra's Contributions": "Engineered the validation schemas, 300 DPI card rendering pipeline, and QR checksum payload synthesis.",
                        "Technical Challenges": "Ensuring reliable offline verification without a central server—solved via deterministic pipe-delimited QR checksum payloads.",
                        "Repository & Demo": "Portfolio showcase project (no public repository linked).",
                    },
                    "links": [],
                },
                {
                    "id": "attendance",
                    "label": "Attendance & User REST API",
                    "sections": {
                        "Overview": "Student Attendance & User Management REST API (4th Sem Backend, 2024) for institutional auth and attendance tracking.",
                        "What Makes It Special": "Strict layered architecture with granular hierarchical RBAC (Superadmin, Faculty, Auditor, Student) and live Swagger UI.",
                        "Features": "Argon2/bcrypt password hashing, declarative Pydantic validation, transaction safety, and automated attendance logging.",
                        "Architecture": "Controller Layer -> Service Business Logic -> DAO Data Access -> PostgreSQL Database Engine.",
                        "Technology Stack": "Python, FastAPI, PostgreSQL, SQLAlchemy, Pydantic, Pytest, Swagger UI.",
                        "Jitendra's Contributions": "Designed the layered backend architecture, RBAC permission model, Pydantic schemas, and automated Pytest suite.",
                        "Technical Challenges": "Enforcing role inheritance safely across endpoints—solved with declarative Pydantic schemas and layered DAO/service isolation.",
                        "Repository & Demo": "Portfolio showcase project (no public repository linked).",
                    },
                    "links": [],
                },
            ],
        },
        {
            "id": "achievements",
            "label": "Achievements",
            "content": CREATOR_SECTIONS["achievements"],
            "links": [],
        },
        {
            "id": "skills",
            "label": "Technical Skills",
            "content": CREATOR_SECTIONS["skills"],
            "links": [],
        },
        {
            "id": "interests_travel",
            "label": "Interests & Travel",
            "content": CREATOR_SECTIONS["interests_travel"],
            "links": [],
        },
    ],
}


def retrieve_creator_context_with_diagnostics(
    query: str, history: Optional[List[Dict[str, Any]]] = None
) -> Tuple[str, Dict[str, Any]]:
    """Return (context_str, diagnostics_dict) for creator/portfolio queries."""
    q = (query or "").lower()
    creator_triggers = (
        "jitendra", "creator", "who made you", "who built you", "who created",
        "marvedge", "devpilot", "taskflow", "vaani", "flipkart", "attendance",
        "resume", "education", "certif", "achiev", "skill", "tech", "technolog",
        "stack", "project", "career", "intern", "chandigarh university", "bokaro",
        "odisha", "bhubaneswar", "portfolio", "interest", "hobby", "hobbies",
        "travel", "royal enfield", "his ", "him ", "he ",
    )
    has_direct_trigger = any(t in q for t in creator_triggers)

    has_history_context = False
    if not has_direct_trigger and history:
        recent_text = " ".join(str(m.get("content", "")).lower() for m in history[-4:])
        if any(k in recent_text for k in ("jitendra", "devpilot", "taskflow", "marvedge", "vaani")):
            has_history_context = True

    if not has_direct_trigger and not has_history_context:
        return "", {
            "creator_intent_detected": False,
            "knowledge_source_selected": "none",
            "records_retrieved": 0,
            "projects_retrieved": [],
            "context_chars": 0,
            "truncated": False,
        }

    selected_keys: List[str] = ["identity"]
    is_broad_bio = any(
        k in q for k in (
            "everything", "who is", "who created", "who made", "who built",
            "tell me about", "creator", "career", "timeline", "journey", "portfolio",
        )
    )

    if is_broad_bio or any(k in q for k in ("educat", "study", "college", "university", "diploma", "school", "bokaro", "odisha", "bhubaneswar")):
        selected_keys.append("education")
    if is_broad_bio or any(k in q for k in ("certif", "nptel", "coursera", "swayam")):
        selected_keys.append("certifications")
    if is_broad_bio or any(k in q for k in ("achiev", "recognit", "award", "hackathon", "backlog", "representative")):
        selected_keys.append("achievements")
    if is_broad_bio or any(k in q for k in ("experi", "marvedge", "work", "current", "intern", "built at")):
        selected_keys.append("experience")
    if is_broad_bio or any(k in q for k in ("skill", "tech", "technolog", "stack", "language", "know")):
        selected_keys.append("skills")
    if is_broad_bio or any(k in q for k in ("interest", "hobby", "hobbies", "travel", "bike", "ride", "mountain", "manali", "shimla", "kasol")):
        selected_keys.append("interests_travel")

    specific_proj: List[str] = []
    if "devpilot" in q:
        specific_proj.append("project_devpilot")
    if "vaani" in q and any(k in q for k in ("project", "explain", "built", "stack", "architect", "workspace")):
        specific_proj.append("project_vaani")
    if "taskflow" in q:
        specific_proj.append("project_taskflow")
    if "flipkart" in q or "sales" in q or "dashboard" in q:
        specific_proj.append("project_flipkart")
    if "id " in q or "qr" in q or "card" in q or "verification" in q:
        specific_proj.append("project_idcard")
    if "attendance" in q or "rest api" in q or "user management" in q:
        specific_proj.append("project_attendance")

    if specific_proj:
        selected_keys.extend(specific_proj)
    elif is_broad_bio or any(k in q for k in ("project", "built", "build", "made")):
        selected_keys.extend(_ALL_PROJECTS)

    seen = set()
    ordered_keys = [k for k in selected_keys if not (k in seen or seen.add(k))]
    context_str = (
        "STRICT RICH-LINK RULE: NEVER output raw URLs (like https://...) in your response. "
        "Always format links as clean clickable markdown links, e.g. [Visit Portfolio](https://jitendra-kumar-verma-portfolio.vercel.app/) "
        "or [Explore DevPilot](https://dev-pilot-ten.vercel.app/).\n\n"
        + "\n\n".join(CREATOR_SECTIONS[k] for k in ordered_keys)
    )

    diag = {
        "creator_intent_detected": True,
        "knowledge_source_selected": "creator_profile.CREATOR_SECTIONS",
        "records_retrieved": len(ordered_keys),
        "sections_retrieved": ordered_keys,
        "projects_retrieved": [k for k in ordered_keys if k.startswith("project_")],
        "context_chars": len(context_str),
        "truncated": False,
    }
    return context_str, diag


def retrieve_creator_context(query: str) -> str:
    """Backward-compatible helper returning only the retrieved context string."""
    ctx, _ = retrieve_creator_context_with_diagnostics(query)
    return ctx
