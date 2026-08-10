"""Generate a lengthy 100% DBMS Week 3 (Module III) Reflective Journal PDF."""

from pathlib import Path

from fpdf import FPDF

OUT_DIR = Path(__file__).resolve().parent / "test_samples" / "DBMS_RJ_Module_III"
OUT_FILE = OUT_DIR / "02_Student_Submission_100_Lengthy.pdf"

SUBJECT = "Advanced DBMS"
MODULE = "Module 3: Advanced Normalization"

SECTIONS = [
    (
        "1. Experience (Class Content)",
        (
            "In this week's Advanced DBMS class on Module 3, we studied Advanced Normalization in depth. "
            "The instructor began by revising functional dependencies and then moved into higher normal forms "
            "beyond 1NF and 2NF. We covered Third Normal Form (3NF), Boyce-Codd Normal Form (BCNF), Fourth "
            "Normal Form (4NF), and Fifth Normal Form (5NF). We also discussed functional dependency analysis, "
            "decomposition techniques that preserve dependencies and avoid information loss, and when "
            "denormalization may be used for performance optimization.\n\n"
            "During the lecture, we examined example schemas with transitive dependencies and showed how they "
            "violate 3NF. We then compared 3NF with BCNF using cases where a non-trivial determinant is not a "
            "candidate key. Later, the instructor introduced multivalued dependencies for 4NF and join "
            "dependencies for 5NF. Classroom discussions included real-world examples such as student-course-"
            "instructor tables, project-employee skill assignments, and product-supplier catalogs. We also "
            "practiced step-by-step decomposition so that each resulting relation satisfied the target normal form."
        ),
    ),
    (
        "2. Feelings (Emotional Reactions)",
        (
            "At the beginning of the module I felt slightly overwhelmed because the difference between 3NF and "
            "BCNF looked subtle. I was confused when two schemas appeared similar but only one satisfied BCNF. "
            "As we solved more board examples, I became more confident and curious. I felt challenged while "
            "identifying multivalued dependencies for 4NF, but also excited when a correctly decomposed design "
            "removed redundancy that was hard to notice at first.\n\n"
            "I also felt motivated when denormalization was introduced, because it showed that database design "
            "is not only about theory. Sometimes practical systems intentionally accept some redundancy for "
            "faster reads. That balance between purity and performance made the topic feel relevant to real "
            "software engineering work."
        ),
    ),
    (
        "3. Learning (Key Insights)",
        (
            "I learned that 3NF removes transitive dependencies so that non-prime attributes depend only on "
            "candidate keys, which reduces update and deletion anomalies. BCNF is stricter: for every "
            "non-trivial functional dependency X -> Y, X must be a superkey. This means some schemas that are "
            "in 3NF may still not be in BCNF when there are overlapping candidate keys.\n\n"
            "I also learned that 4NF deals with multivalued dependencies. If a relation stores two independent "
            "multi-valued facts about the same key, it should be split so each multivalued fact is in its own "
            "relation. Fifth Normal Form (5NF) focuses on join dependencies and ensures that a relation cannot "
            "be further decomposed into smaller relations without losing information or introducing spurious "
            "tuples after joining.\n\n"
            "Another important insight is that lossless-join and dependency-preserving decompositions are "
            "essential. A poor decomposition can break the ability to reconstruct original data or enforce "
            "constraints. Finally, denormalization is a deliberate trade-off: we may combine tables or store "
            "derived data to improve query performance, but we must manage consistency carefully through "
            "application logic or controlled updates."
        ),
    ),
    (
        "4. Application (Practical Use)",
        (
            "I can apply advanced normalization when designing schemas for academic, e-commerce, or enterprise "
            "applications. For example, in a university database I would separate instructor department details "
            "from course offering records to remove transitive dependencies and achieve 3NF/BCNF. If a project "
            "table stores both independently varying employee skills and assigned tools for the same project, I "
            "would decompose it to satisfy 4NF.\n\n"
            "In reporting-heavy systems, I may choose limited denormalization, such as storing a cached total "
            "order amount in an orders table, while still keeping detailed line items normalized. Before "
            "finalizing any design, I would list functional dependencies, check candidate keys, verify whether "
            "the schema meets 3NF or BCNF, and only then decide whether performance needs justify controlled "
            "denormalization. This approach should reduce anomalies while keeping queries efficient."
        ),
    ),
    (
        "Conclusion",
        (
            "Module 3 strengthened my understanding of advanced normalization from 3NF through 5NF, along with "
            "careful decomposition and thoughtful use of denormalization. I now feel better prepared to design "
            "reliable database schemas that balance integrity and performance."
        ),
    ),
]


class PDF(FPDF):
    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def _ascii(text: str) -> str:
    return (
        text.replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("->", "->")
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pdf = PDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(0, 8, "Student Submission - Reflective Journal (100%)")
    pdf.ln(2)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(
        0,
        5,
        f"Subject: {SUBJECT}\nAssessment: Reflective Journal\nModule: {MODULE}\nWeek: 3",
    )
    pdf.ln(4)

    for title, body in SECTIONS:
        pdf.set_font("Helvetica", "B", 11)
        pdf.multi_cell(0, 6, title)
        pdf.ln(1)
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 6, _ascii(body))
        pdf.ln(4)

    pdf.output(str(OUT_FILE))
    # Also replace the standard 100% file so portal testing can use either name
    standard = OUT_DIR / "02_Student_Submission_100.pdf"
    standard.write_bytes(OUT_FILE.read_bytes())
    print(f"Created:\n  {OUT_FILE}\n  {standard}")


if __name__ == "__main__":
    main()
