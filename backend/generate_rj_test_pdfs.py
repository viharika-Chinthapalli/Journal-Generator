"""Generate Reflective Journal sample PDFs for all modules of all subjects."""

from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

BASE_DIR = Path(__file__).resolve().parent / "test_samples"
SYLLABUS_DIR = Path(__file__).resolve().parent / "Syllabus"
RJ_FORMAT_URL = (
    "https://nxtwave-website-media-files.s3.ap-south-1.amazonaws.com/"
    "placement-happenings/Reflective+Journal+Format.docx"
)

ROMAN = {
    1: "I", 2: "II", 3: "III", 4: "IV", 5: "V",
    6: "VI", 7: "VII", 8: "VIII", 9: "IX", 10: "X",
}

DEFAULT_PARTIAL = {
    80: ("experience", "feelings", "learning", "application"),
    60: ("experience", "feelings", "learning"),
    40: ("experience", "feelings"),
    20: ("experience",),
}


def _topics_phrase(topics: list[str]) -> str:
    if not topics:
        return "the key concepts of this module"
    if len(topics) == 1:
        return topics[0]
    if len(topics) == 2:
        return f"{topics[0]} and {topics[1]}"
    return ", ".join(topics[:-1]) + ", and " + topics[-1]


def _topic_bullets(topics: list[str]) -> str:
    if not topics:
        return "the main concepts taught in class"
    return "; ".join(topics)


def _build_sections(module_name: str, topics: list[str]) -> dict[str, str]:
    """Standard concise reflection used for model answer and 100% sample."""
    phrase = _topics_phrase(topics)
    short_phrase = _topics_phrase(topics[:3])
    return {
        "experience": (
            f"In this module we studied {module_name}. The instructor covered {phrase}. "
            f"Class examples and discussions helped connect these ideas to practical problem-solving."
        ),
        "feelings": (
            f"At first some parts of {module_name} felt challenging, especially when connecting "
            f"{topics[0] if topics else 'the concepts'} with later topics. After practice problems "
            f"and classroom discussion I felt more confident and curious to apply what I learned."
        ),
        "learning": (
            f"I learned the core ideas behind {module_name}, including {phrase}. "
            f"Understanding how these concepts relate to each other improved my ability to explain "
            f"the module clearly and avoid mixing it with unrelated topics."
        ),
        "application": (
            f"I can apply {short_phrase} in academic projects and real-world scenarios related to "
            f"{module_name}. For example, I would use these concepts when analysing problems, "
            f"designing solutions, and verifying results in this subject area."
        ),
        "conclusion": (
            f"This module strengthened my understanding of {module_name} and prepared me for later topics."
        ),
    }


def _build_lengthy_sections(module_name: str, topics: list[str]) -> dict[str, str]:
    """Elaborative full reflection for the extra 100% lengthy sample."""
    phrase = _topics_phrase(topics)
    short_phrase = _topics_phrase(topics[:3])
    first = topics[0] if topics else "the core idea"
    second = topics[1] if len(topics) > 1 else "related concepts"
    third = topics[2] if len(topics) > 2 else first
    detail = _topic_bullets(topics)

    return {
        "experience": (
            f"In this module on {module_name}, the instructor explained the topics in a structured way "
            f"and connected each idea with classroom examples. We covered {phrase}. The class started with "
            f"basic definitions and then moved into worked examples so we could see how each concept is used "
            f"in practice.\n\n"
            f"During the sessions we discussed {detail}. The instructor asked us to compare related ideas, "
            f"especially how {first} connects with {second}. We also reviewed common mistakes students make "
            f"when applying these concepts and corrected sample problems on the board. Group discussion helped "
            f"clarify borderline cases and made the theory feel concrete rather than abstract."
        ),
        "feelings": (
            f"At the beginning of {module_name} I felt a little overwhelmed because several new terms appeared "
            f"together. Concepts such as {first} and {second} seemed similar at first, and I was unsure how to "
            f"choose the right approach for a given problem. After solving practice questions and following the "
            f"classroom walkthroughs, I started feeling more confident and curious.\n\n"
            f"I felt challenged when the examples became longer, but also motivated when I could finally explain "
            f"{third} in my own words. The emotional journey moved from confusion to clarity, and that made me "
            f"more interested in revising the notes carefully before the next module."
        ),
        "learning": (
            f"I learned that {module_name} is built around {phrase}. Understanding {first} helped me interpret "
            f"the rest of the module more clearly. I also learned why {second} matters: it is not only a "
            f"definition, but a practical tool for solving problems correctly and avoiding incorrect assumptions.\n\n"
            f"Another key insight is how the topics support one another. For example, once {first} is clear, "
            f"applying {third} becomes much easier. I now understand the purpose of each concept, the conditions "
            f"under which it applies, and how to check whether a solution is valid. This deeper conceptual "
            f"understanding is more important than memorizing formulas or steps without meaning."
        ),
        "application": (
            f"I can apply {short_phrase} in academic assignments, lab work, and real-world problem scenarios "
            f"related to {module_name}. For example, when I face a new problem I would first identify whether "
            f"{first} is relevant, then use {second} to structure the solution, and finally verify the result "
            f"using the remaining module ideas.\n\n"
            f"In projects or practical exercises I would document assumptions, choose the appropriate method, "
            f"and explain why that method fits the situation. This habit should reduce mistakes, improve "
            f"clarity, and help me communicate technical decisions to teammates or evaluators."
        ),
        "conclusion": (
            f"Overall, {module_name} strengthened my conceptual understanding of {short_phrase} and improved "
            f"my confidence in applying these ideas independently. I am better prepared for later modules "
            f"because I can now explain the concepts, relate them to examples, and use them in practical "
            f"problem-solving instead of relying only on memorization."
        ),
    }


def _build_short(module_name: str, topics: list[str]) -> dict[str, str]:
    short = _topics_phrase(topics[:2]) if topics else module_name
    return {
        "experience": f"We learned {short} in {module_name}.",
        "feelings": f"I felt interested but still unsure about some details of {module_name}.",
        "learning": f"I learned basic ideas about {short}.",
        "application": f"I may use {short} in simple academic tasks.",
        "conclusion": f"Useful introduction to {module_name}.",
    }


def _build_wrong(other_name: str, other_topics: list[str]) -> dict[str, str]:
    phrase = _topics_phrase(other_topics[:4])
    return {
        "experience": f"In class we mainly discussed {other_name}, focusing on {phrase}.",
        "feelings": f"I found {other_name} interesting, though some concepts were hard at first.",
        "learning": f"I learned about {phrase} and how they fit into {other_name}.",
        "application": f"I can apply ideas from {other_name} when solving related problems.",
        "conclusion": f"This reflection is mainly about {other_name}.",
    }


def _make_module(
    folder: str,
    module_number: str,
    module_name: str,
    subject: str,
    topics: list[str],
    wrong_name: str,
    wrong_topics: list[str],
) -> dict:
    return {
        "folder": folder,
        "module_number": module_number,
        "module_name": module_name,
        "subject": subject,
        "topics": topics,
        "model_sections": _build_sections(module_name, topics),
        "lengthy_sections": _build_lengthy_sections(module_name, topics),
        "short_sections": _build_short(module_name, topics),
        "wrong_module_sections": _build_wrong(wrong_name, wrong_topics),
        "partial_sections": DEFAULT_PARTIAL,
    }


def _course(
    syllabus: str,
    subject: str,
    folder_prefix: str,
    module_number_style: str,
    modules: list[tuple[str, list[str]]],
) -> dict:
    """modules: list of (module_name, topics) for modules 1..10."""
    built: dict[int, dict] = {}
    for i, (name, topics) in enumerate(modules, 1):
        if module_number_style == "arabic":
            mod_num = f"Module {i}"
        elif module_number_style == "roman_dash":
            mod_num = f"Module - {ROMAN[i]}"
        else:
            mod_num = f"Module-{ROMAN[i]}"
        wrong_idx = (i % len(modules))  # next module as wrong-module content
        wrong_name, wrong_topics = modules[wrong_idx]
        folder = f"{folder_prefix}_RJ_Module_{ROMAN[i]}"
        built[i] = _make_module(
            folder, mod_num, name, subject, topics, wrong_name, wrong_topics
        )
    return {"syllabus": syllabus, "modules": built}


COURSES: dict[str, dict] = {
    "ps": _course(
        "BOS final for P&S (15.07.2026) (1).docx",
        "Probability Theory and Statistical Analysis",
        "PS",
        "roman",
        [
            ("Introduction to Statistics", [
                "frequency tables and histograms", "measures of central tendency",
                "measures of variability", "Chebyshev's inequality", "skewness and scatter plots",
            ]),
            ("Introduction to Probability", [
                "axioms of probability", "conditional probability",
                "Bayes' theorem", "independent and dependent events",
            ]),
            ("Random Variables", [
                "discrete and continuous random variables", "probability distribution function",
                "mean and variance", "probability density function",
            ]),
            ("Discrete Probability Distributions", [
                "binomial distribution", "Poisson distribution",
                "moment generating function", "mean and variance of discrete distributions",
            ]),
            ("Continuous Probability Distributions", [
                "normal distribution", "uniform distribution",
                "gamma and exponential distributions", "beta distribution",
            ]),
            ("Sampling & Estimation", [
                "types of sampling", "central limit theorem",
                "t-distribution and chi-squared distribution", "point and interval estimation",
            ]),
            ("Testing of Hypothesis - I", [
                "null and alternate hypotheses", "type I and type II errors",
                "level of significance", "testing of hypothesis for mean",
            ]),
            ("Testing of Hypothesis - II", [
                "hypothesis testing for proportions", "numericals on hypothesis testing models",
            ]),
            ("Correlation", [
                "correlation and covariance", "types of correlation",
                "coefficient of correlation", "Spearman's rank correlation",
            ]),
            ("Regression", [
                "simple linear regression", "multiple linear regression",
                "nonlinear regression", "polynomial regression",
            ]),
        ],
    ),
    "dbms": _course(
        "BOS final for Advanced DBMS (15.07.2026).docx",
        "Advanced DBMS",
        "DBMS",
        "arabic",
        [
            ("Relational Query Languages & Extended ER Models", [
                "relational algebra", "selection and projection",
                "ER diagrams", "specialization and generalization", "aggregation",
            ]),
            ("Fundamentals of Normalization", [
                "functional dependencies", "First Normal Form", "Second Normal Form",
                "schema refinement", "redundancy and anomalies",
            ]),
            ("Advanced Normalization", [
                "Third Normal Form", "BCNF", "Fourth Normal Form",
                "Fifth Normal Form", "denormalization",
            ]),
            ("Transactions in DBMS", [
                "ACID properties", "transaction life cycle",
                "transaction states", "scheduling concepts",
            ]),
            ("Concurrency Control", [
                "shared and exclusive locks", "timestamp-based protocols",
                "serializability", "deadlock handling",
            ]),
            ("Storage and File Structure", [
                "database storage architecture", "RAID technology",
                "file organization", "data dictionary",
            ]),
            ("Database Recovery Techniques", [
                "shadow paging", "log-based recovery",
                "database backup strategies", "recovery from failures",
            ]),
            ("Introduction to NoSQL Databases and MongoDB", [
                "NoSQL characteristics", "MongoDB architecture",
                "MongoDB Atlas and Compass", "comparison with relational databases",
            ]),
            ("Performing CRUD Operations in MongoDB", [
                "create and insert documents", "read and filter records",
                "update operations", "delete operations",
            ]),
            ("Advanced Querying and Data Aggregation in MongoDB", [
                "comparison and logical operators", "sorting and limiting",
                "aggregation framework", "grouping operations",
            ]),
        ],
    ),
    "ds_cpp": _course(
        "BOS final for DS C++ (15.07.2026).docx",
        "Data Structure using C++",
        "DS_CPP",
        "roman",
        [
            ("Introduction to C++ Programming", [
                "C++ program structure", "data types and operators",
                "input and output streams", "type conversion",
            ]),
            ("Control Statements", [
                "decision making statements", "looping statements", "functions",
            ]),
            ("Arrays - 1D", [
                "one-dimensional arrays", "array declaration and initialization",
                "passing arrays to functions", "operations on 1D arrays",
            ]),
            ("Arrays - 2D", [
                "two-dimensional arrays", "matrix operations",
                "operations on 2D arrays",
            ]),
            ("String Arrays", [
                "string representation", "string traversal and reversal",
                "word-level manipulation", "pattern matching",
            ]),
            ("Structures", [
                "structure declaration", "accessing members",
                "arrays of structures", "nested structures",
            ]),
            ("Data Structures performance Analysis", [
                "abstract data types", "time complexity",
                "space complexity", "asymptotic notations",
            ]),
            ("Stacks", [
                "stack ADT", "push and pop operations",
                "array implementation of stacks", "applications of stacks",
            ]),
            ("Queues", [
                "queue ADT", "enqueue and dequeue",
                "array implementation of queues", "types of queues",
            ]),
            ("STL Fundamentals & Containers", [
                "vectors and pairs", "iterators",
                "sets and maps", "deque stack and queue containers",
            ]),
        ],
    ),
    "fds": _course(
        "BOS final for Foundation of Data Science (15.07.2026) (1).docx",
        "Foundation of Data Science",
        "FDS",
        "roman_dash",
        [
            ("Basics of Data Science", [
                "data science process", "data types",
                "data collection", "data pre-processing",
            ]),
            ("Tool Boxes for Data Scientist", [
                "Python libraries for data science", "pandas preprocessing",
                "matplotlib and seaborn", "normalization",
            ]),
            ("Data Analysis and Data Analytics", [
                "descriptive analysis", "diagnostic analytics",
                "predictive and prescriptive analytics", "exploratory analysis",
            ]),
            ("Dimensionality Reduction and Feature Engineering", [
                "PCA and LDA", "t-SNE and SVD",
                "feature extraction and selection", "feature transformation",
            ]),
            ("Data Models", [
                "regression models", "classification models",
                "clustering models", "ridge and lasso regression",
            ]),
            ("Model Evaluation", [
                "training validation and testing", "regression metrics",
                "classification metrics", "cross-validation and overfitting",
            ]),
            ("Recommendation Systems", [
                "collaborative filtering", "content-based filtering",
                "hybrid recommendation systems", "evaluating recommenders",
            ]),
            ("Data Visualization", [
                "types of visualizations", "matplotlib plotting",
                "seaborn visualizations", "EDA visualizations",
            ]),
            ("Advanced Data Visualization Techniques", [
                "3D plotting and facet grids", "Plotly dashboards",
                "heatmaps", "Tableau and Power BI",
            ]),
            ("Ethics and Data Science", [
                "data ownership", "the Five Cs",
                "ethics and security training", "responsible data culture",
            ]),
        ],
    ),
    "ai": _course(
        "BOS final for Fundamentals of AI(15.07.2026).docx",
        "Fundamentals of Artificial Intelligence",
        "AI",
        "roman_dash",
        [
            ("Introduction to Artificial Intelligence", [
                "intelligent agents", "types of AI",
                "AI ethics", "subfields and applications of AI",
            ]),
            ("Uninformed Search Strategies", [
                "state space search", "uniform cost search",
                "depth-limited search", "iterative deepening",
            ]),
            ("Informed Search Strategies", [
                "best-first search", "A* search",
                "hill-climbing search", "beam search",
            ]),
            ("Optimal Decisions in Games", [
                "alpha-beta pruning", "constraint satisfaction problems",
                "backtracking for CSPs", "Monte Carlo tree search",
            ]),
            ("Inferences", [
                "propositional logic", "first-order logic",
                "forward and backward chaining", "resolution",
            ]),
            ("Knowledge Representation & Reasoning", [
                "knowledge-based agents", "Wumpus World",
                "frames and ontologies", "categories and events",
            ]),
            ("State Space Planning", [
                "planning agents", "planning graphs",
                "partial order planning", "hierarchical planning",
            ]),
            ("Uncertainty in AI", [
                "Bayesian networks", "conditional distributions",
                "approximate inference", "uncertain domains",
            ]),
            ("General Model of Learning Agents", [
                "inductive learning", "decision trees",
                "statistical learning", "reinforcement learning",
            ]),
            ("Applications of AI", [
                "AI in healthcare", "AI in finance",
                "AI in agriculture", "AI in governance",
            ]),
        ],
    ),
}


class RJ_PDF(FPDF):
    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


SECTION_LABELS = {
    "experience": "1. Experience (Class Content)",
    "feelings": "2. Feelings (Emotional Reactions)",
    "learning": "3. Learning (Key Insights)",
    "application": "4. Application (Practical Use)",
    "conclusion": "Conclusion",
}


def _ascii_text(text: str) -> str:
    return (
        text.replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2026", "...")
    )


def _section_text(cfg: dict, sections: dict, key: str, *, short: bool = False) -> str:
    if short:
        return sections.get("short_sections", {}).get(key, "")
    return sections["model_sections"][key]


def _write_journal(
    pdf: RJ_PDF,
    title: str,
    cfg: dict,
    section_keys: tuple[str, ...],
    *,
    short: bool = False,
    sections_override: dict | None = None,
) -> None:
    sections = sections_override or cfg
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(0, 8, _ascii_text(title))
    pdf.ln(2)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(
        0,
        5,
        _ascii_text(
            f"Subject: {cfg['subject']}\n"
            f"Assessment: Reflective Journal\n"
            f"Module: {cfg['module_number']}: {cfg['module_name']}"
        ),
    )
    pdf.ln(4)

    for key in section_keys:
        pdf.set_font("Helvetica", "B", 11)
        pdf.multi_cell(0, 6, SECTION_LABELS[key])
        pdf.ln(1)
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 6, _ascii_text(_section_text(cfg, sections, key, short=short)))
        pdf.ln(4)

    main_sections = {"experience", "feelings", "learning", "application"}
    if main_sections.issubset(section_keys) and "conclusion" not in section_keys:
        pdf.set_font("Helvetica", "B", 11)
        pdf.multi_cell(0, 6, SECTION_LABELS["conclusion"])
        pdf.ln(1)
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 6, _ascii_text(sections["model_sections"]["conclusion"]))
        pdf.ln(4)


def _find_syllabus(filename: str) -> Path | None:
    for folder in (SYLLABUS_DIR, BASE_DIR):
        path = folder / filename
        if path.exists():
            return path
    # P&S may exist without "(1)" suffix in test_samples
    alt = filename.replace(" (1).docx", ".docx")
    if alt != filename:
        for folder in (SYLLABUS_DIR, BASE_DIR):
            path = folder / alt
            if path.exists():
                return path
    return None


def generate_module_pdfs(course_key: str, module_num: int) -> Path:
    course = COURSES[course_key]
    cfg = course["modules"][module_num]
    syllabus_filename = course["syllabus"]
    out_dir = BASE_DIR / cfg["folder"]
    out_dir.mkdir(parents=True, exist_ok=True)

    syllabus_src = _find_syllabus(syllabus_filename)
    if syllabus_src is not None:
        syllabus_dst = out_dir / f"00_Syllabus_{syllabus_src.name}"
        if not syllabus_dst.exists():
            syllabus_dst.write_bytes(syllabus_src.read_bytes())

    samples = [
        ("01_Model_Answer.pdf", f"Model Reflective Journal - {cfg['module_name']}", tuple(cfg["model_sections"].keys()), False, None),
        ("02_Student_Submission_100.pdf", "Student Submission", tuple(cfg["model_sections"].keys()), False, None),
        (
            "02_Student_Submission_100_Lengthy.pdf",
            "Student Submission (Lengthy 100%)",
            tuple(cfg["lengthy_sections"].keys()),
            False,
            {"model_sections": cfg["lengthy_sections"]},
        ),
        ("03_Student_Submission_80.pdf", "Student Submission", cfg["partial_sections"][80], False, None),
        ("04_Student_Submission_60.pdf", "Student Submission", cfg["partial_sections"][60], False, None),
        ("05_Student_Submission_40.pdf", "Student Submission", cfg["partial_sections"][40], False, None),
        ("06_Student_Submission_20.pdf", "Student Submission", cfg["partial_sections"][20], True, None),
        (
            "07_Student_Submission_0.pdf",
            "Student Submission",
            tuple(cfg["wrong_module_sections"].keys()),
            False,
            {"model_sections": cfg["wrong_module_sections"]},
        ),
    ]

    for filename, title, keys, short, override in samples:
        pdf = RJ_PDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        _write_journal(pdf, title, cfg, tuple(keys), short=short, sections_override=override)
        pdf.output(str(out_dir / filename))

    (out_dir / "README.txt").write_text(
        f"Reflective Journal test pack — {course_key.upper()} / "
        f"{cfg['module_number']}: {cfg['module_name']}\n\n"
        f"Syllabus: {syllabus_filename}\n"
        f"RJ format: {RJ_FORMAT_URL}\n\n"
        "Files:\n"
        "  00_Syllabus_*.docx\n"
        "  01_Model_Answer.pdf — standard model answer\n"
        "  02_Student_Submission_100.pdf — standard full-score reflection\n"
        "  02_Student_Submission_100_Lengthy.pdf — elaborative full-score reflection\n"
        "  03-06 partial (80/60/40/20)\n"
        "  07_Student_Submission_0.pdf (wrong module)\n",
        encoding="utf-8",
    )
    return out_dir


def _parse_args(argv: list[str]) -> list[tuple[str, int]]:
    if not argv:
        return [(ck, mn) for ck, course in COURSES.items() for mn in course["modules"]]

    targets: list[tuple[str, int]] = []
    for arg in argv:
        if ":" in arg:
            course_key, mod = arg.split(":", 1)
            targets.append((course_key, int(mod)))
        elif arg in COURSES:
            targets.extend((arg, mn) for mn in COURSES[arg]["modules"])
        else:
            raise SystemExit(
                f"Unknown target: {arg}. Courses: {', '.join(COURSES)} "
                f"(or course:module e.g. dbms:3)"
            )
    return targets


def main() -> None:
    import sys

    targets = _parse_args(sys.argv[1:])
    for course_key, module_num in targets:
        if course_key not in COURSES:
            raise SystemExit(f"Unknown course: {course_key}")
        if module_num not in COURSES[course_key]["modules"]:
            raise SystemExit(f"Unknown module {module_num} for {course_key}")
        out = generate_module_pdfs(course_key, module_num)
        print(f"{course_key} module {module_num}: {out.name}")


if __name__ == "__main__":
    main()
