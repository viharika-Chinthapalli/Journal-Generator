"""Generate IHC sample PDFs for portal evaluation testing."""

from pathlib import Path

from fpdf import FPDF

BASE_DIR = Path(__file__).resolve().parent / "test_samples"

STUDENT_TITLE = "Student Submission"

ASSIGNMENTS = {
    1: {
        "folder": "IHC_Assignment_1",
        "model_title": "IHC Assignment 1 - Model Answers",
        "questions": [
            "Explain the architectural and cultural significance of Sanchi Stupa.",
            "Describe the artistic features and historical importance of Ajanta Caves.",
            "Write an essay on the engineering excellence of Konark Sun Temple.",
            "Discuss the architectural beauty and heritage value of Taj Mahal.",
            "Explain the importance of ancient Indian engineering with reference to Mahabalipuram and Red Fort.",
        ],
        "model_answers": [
            (
                "The Sanchi Stupa in Madhya Pradesh is one of the oldest and finest examples of Buddhist "
                "architecture in India. Commissioned by Emperor Ashoka in the 3rd century BCE, it was built "
                "to enshrine the relics of Lord Buddha. Architecturally, the stupa consists of a "
                "hemispherical dome (anda) mounted on a raised terrace, surrounded by a railing (vedika) "
                "and four elaborately carved gateways (toranas) facing the cardinal directions. These "
                "toranas depict scenes from the life of Buddha, Jataka tales, and symbols of Buddhist "
                "philosophy. Culturally, Sanchi represents the spread of Buddhism, the patronage of Ashoka, "
                "and the synthesis of art, faith, and community life. As a UNESCO World Heritage Site, it "
                "remains a symbol of India's spiritual heritage and ancient craftsmanship."
            ),
            (
                "The Ajanta Caves in Maharashtra are a magnificent series of rock-cut caves developed "
                "between the 2nd century BCE and 6th century CE. They contain exquisite paintings, sculptures, "
                "viharas (monasteries), and chaityas (prayer halls). The murals use natural pigments and "
                "depict the life of Buddha, Jataka stories, and courtly life with remarkable depth and "
                "emotion. Historically, Ajanta reflects the flourishing of Mahayana Buddhism, royal patronage "
                "under the Vakataka dynasty, and the high artistic standards of ancient India."
            ),
            (
                "The Konark Sun Temple in Odisha, built in the 13th century by King Narasimhadeva I, is "
                "designed as a colossal chariot of the Sun God with twelve pairs of stone wheels and seven "
                "horses. Its engineering excellence lies in precise astronomical alignment, structural balance "
                "of massive stone blocks, and intricate carving without mortar. The wheels functioned as "
                "sundials, and the temple's orientation captured the first rays of the sun."
            ),
            (
                "The Taj Mahal in Agra, built by Shah Jahan in memory of Mumtaz Mahal, is celebrated for "
                "symmetrical Mughal architecture, white marble inlay work (pietra dura), and harmonious "
                "gardens (charbagh). Its central dome, minarets, and reflective pools create a sublime "
                "aesthetic experience. As a UNESCO World Heritage Site, it embodies India's composite "
                "cultural heritage, blending Persian, Indian, and Islamic design traditions."
            ),
            (
                "Mahabalipuram in Tamil Nadu showcases Pallava-era rock-cut temples, rathas, and the Shore "
                "Temple demonstrating coastal stone architecture. The Red Fort in Delhi reflects Mughal "
                "military engineering, red sandstone construction, and planned urban design within "
                "fortified walls. Together they illustrate how ancient and early modern Indian engineering "
                "combined structural ingenuity, material mastery, and cultural expression."
            ),
        ],
        "wrong_module_answers": [
            (
                "Indian festivals like Diwali and Holi preserve cultural traditions through rituals, music, "
                "and community gatherings across regions."
            ),
            (
                "Rituals and customs in Indian society strengthen family bonds and transmit values across "
                "generations during weddings and harvest celebrations."
            ),
            (
                "Regional traditions such as Onam in Kerala and Bihu in Assam promote cultural diversity."
            ),
            (
                "Religious and seasonal festivals are celebrated differently in north and south India."
            ),
            (
                "Festivals promote unity and social harmony when people share food and participate together."
            ),
        ],
    },
    2: {
        "folder": "IHC_Assignment_2",
        "model_title": "IHC Assignment 2 - Model Answers",
        "questions": [
            "Explain the Significance of Indian Festivals in Preserving Cultural Traditions",
            "Discuss the Importance of Rituals and Customs in Indian Society",
            "Describe the Role of Regional Traditions in Promoting Cultural Diversity in India",
            "Write an Essay on Religious and Seasonal Festivals Celebrated in Different Parts of India",
            "Explain How Indian Festivals Promote Unity, Harmony, and Social Values Among People",
        ],
        "model_answers": [
            (
                "Indian festivals play a vital role in preserving the rich cultural heritage of the country. "
                "They reflect the history, beliefs, customs, and values that have been passed down through "
                "generations. Festivals provide opportunities for people to practice traditional rituals and "
                "ceremonies. They help preserve ancient art forms, music, dance, and folk traditions. During "
                "festivals, families gather together and strengthen their cultural identity. Celebrations such "
                "as Diwali, Eid al-Fitr, and Christmas showcase India's cultural richness and diversity. "
                "Traditional clothing, food, and decorations are an important part of these celebrations. "
                "Festivals also teach younger generations about their heritage and cultural values. They "
                "encourage respect for traditions and customs. Many local crafts and cultural practices survive "
                "because of festival celebrations. Religious stories and historical events are remembered through "
                "these occasions. Festivals create a sense of belonging among communities. They help maintain "
                "social and cultural continuity in a rapidly changing world. Through festivals, India's unique "
                "traditions remain alive and relevant. Therefore, Indian festivals are essential for preserving "
                "and promoting cultural traditions."
            ),
            (
                "Rituals and customs are an integral part of Indian society and culture. They guide people in "
                "various stages of life, from birth to marriage and other important occasions. These practices "
                "reflect the beliefs, values, and traditions of different communities. Rituals help individuals "
                "connect with their religion and spiritual heritage. Customs promote discipline, respect, and "
                "social responsibility. They strengthen family bonds by bringing relatives together during "
                "ceremonies and celebrations. Many customs teach moral values such as honesty, kindness, and "
                "respect for elders. Rituals also provide emotional support during significant life events. They "
                "help preserve cultural identity and ensure the continuity of traditions. Different regions of "
                "India have unique customs that add to the nation's diversity. Festivals, weddings, and "
                "religious ceremonies often include traditional rituals. These practices create a sense of "
                "unity among community members. Rituals and customs also contribute to social harmony by "
                "encouraging cooperation and participation. They serve as a link between the past and the "
                "present. Thus, rituals and customs play a crucial role in maintaining the cultural and social "
                "fabric of Indian society."
            ),
            (
                "India is known for its vast cultural diversity, and regional traditions play a major role in "
                "preserving it. Different states and regions have their own languages, customs, festivals, food, "
                "clothing, and art forms. These traditions reflect the unique history and lifestyle of local "
                "communities. For example, the culture of Tamil Nadu differs significantly from that of Punjab "
                "or West Bengal. Regional festivals and folk arts showcase local identities and traditions. "
                "Traditional dances, music, and handicrafts vary across different parts of the country. These "
                "regional practices contribute to India's multicultural character. They encourage people to "
                "appreciate and respect different ways of life. Cultural exchanges between regions strengthen "
                "national integration. Tourism also benefits from the diversity of regional traditions. "
                "Educational and cultural programs help spread awareness about various regional cultures. "
                "Regional traditions preserve local knowledge and historical heritage. They enrich the overall "
                "cultural landscape of India. By celebrating differences, they promote unity in diversity. "
                "Therefore, regional traditions are essential for maintaining and promoting India's cultural "
                "diversity."
            ),
            (
                "India is a land of festivals, where people celebrate numerous religious and seasonal occasions "
                "throughout the year. Religious festivals are associated with different faiths and beliefs. Hindus "
                "celebrate festivals such as Diwali, Holi, and Navratri. Muslims celebrate Eid al-Fitr and Eid "
                "al-Adha. Christians observe Christmas and Easter, while Sikhs celebrate Guru Nanak Gurpurab. "
                "Seasonal festivals are linked to agricultural cycles and changes in weather. Pongal is celebrated "
                "in southern India, while Baisakhi is popular in northern India. Onam is celebrated with great "
                "enthusiasm in Kerala. These festivals include prayers, feasts, cultural performances, and "
                "community gatherings. They reflect the traditions and values of different regions and religions. "
                "Festivals provide joy, entertainment, and spiritual fulfillment. They also promote cultural "
                "awareness and mutual respect among communities. The diversity of festivals demonstrates India's "
                "rich cultural heritage. Therefore, religious and seasonal festivals are an important part of "
                "India's social and cultural life."
            ),
            (
                "Indian festivals play a significant role in promoting unity, harmony, and social values among "
                "people. They bring together individuals from different backgrounds, religions, and communities. "
                "During festivals, people exchange greetings, gifts, and goodwill. Celebrations encourage "
                "cooperation and participation among family members and neighbors. Festivals create opportunities "
                "for social interaction and community bonding. They help reduce differences and strengthen "
                "relationships among people. Many festivals emphasize values such as love, compassion, generosity, "
                "and respect. Community feasts and charitable activities encourage sharing and helping those in "
                "need. Festivals teach the importance of tolerance and acceptance of different cultures and "
                "beliefs. People often participate in each other's celebrations, promoting mutual understanding. "
                "Schools and organizations conduct cultural programs that foster unity among diverse groups. "
                "Festivals also strengthen national integration by highlighting the country's shared heritage. "
                "They create a positive atmosphere of happiness and togetherness. Through collective celebrations, "
                "people develop a sense of belonging and social responsibility. Thus, Indian festivals serve as "
                "powerful tools for promoting unity, harmony, and important social values in society."
            ),
        ],
        "wrong_module_answers": [
            (
                "The Sanchi Stupa is a major Buddhist monument in Madhya Pradesh commissioned by Emperor "
                "Ashoka in the 3rd century BCE."
            ),
            (
                "The Ajanta Caves contain remarkable murals and sculptures depicting the life of Buddha "
                "and Jataka tales from the 2nd century BCE onward."
            ),
            (
                "The Konark Sun Temple in Odisha is designed as a stone chariot with twelve pairs of wheels "
                "and demonstrates medieval engineering excellence."
            ),
            (
                "The Taj Mahal in Agra is a Mughal mausoleum known for white marble inlay work and symmetrical "
                "garden design."
            ),
            (
                "Mahabalipuram and the Red Fort represent important examples of ancient and Mughal-era "
                "Indian architecture and engineering."
            ),
        ],
    },
}


class IHC_PDF(FPDF):
    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def _write_qa(pdf: IHC_PDF, title: str, qa: list[tuple[str, str]]) -> None:
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(0, 8, title)
    pdf.ln(4)
    for i, (q, a) in enumerate(qa, 1):
        pdf.set_font("Helvetica", "B", 11)
        pdf.multi_cell(0, 6, f"{i}. {q}")
        pdf.ln(2)
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 6, a)
        pdf.ln(5)


def _qa_from_answers(questions: list[str], answers: list[str]) -> list[tuple[str, str]]:
    return list(zip(questions[: len(answers)], answers))


def _questions_only_pdf(path: Path, assignment_num: int, questions: list[str]) -> None:
    pdf = IHC_PDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(0, 8, "IHC Assessment Questions")
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 12)
    pdf.multi_cell(0, 7, f"Assignment {assignment_num}")
    pdf.ln(4)
    for i, q in enumerate(questions, 1):
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 6, f"{i}. {q}")
        pdf.ln(3)
    pdf.output(str(path))


def generate_assignment_pdfs(assignment_num: int) -> Path:
    cfg = ASSIGNMENTS[assignment_num]
    out_dir = BASE_DIR / cfg["folder"]
    out_dir.mkdir(parents=True, exist_ok=True)

    questions = cfg["questions"]
    model = cfg["model_answers"]
    wrong = cfg["wrong_module_answers"]

    _questions_only_pdf(
        out_dir / f"01_Questions_Assignment_{assignment_num}.pdf",
        assignment_num,
        questions,
    )

    samples = [
        ("02_Model_Answers.pdf", cfg["model_title"], model),
        ("03_Student_Submission_100.pdf", STUDENT_TITLE, model),
        ("04_Student_Submission_80.pdf", STUDENT_TITLE, model[:4]),
        ("05_Student_Submission_60.pdf", STUDENT_TITLE, model[:3]),
        ("06_Student_Submission_40.pdf", STUDENT_TITLE, model[:2]),
        ("07_Student_Submission_20.pdf", STUDENT_TITLE, model[:1]),
        ("08_Student_Submission_0.pdf", STUDENT_TITLE, wrong),
    ]

    for filename, title, answers in samples:
        pdf = IHC_PDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        _write_qa(pdf, title, _qa_from_answers(questions, answers))
        pdf.output(str(out_dir / filename))

    return out_dir


def main() -> None:
    import sys

    nums = [int(x) for x in sys.argv[1:]] if len(sys.argv) > 1 else list(ASSIGNMENTS)
    for n in nums:
        if n not in ASSIGNMENTS:
            raise SystemExit(f"Unknown assignment: {n}. Available: {sorted(ASSIGNMENTS)}")
        out = generate_assignment_pdfs(n)
        print(f"Assignment {n}: created 8 PDFs in\n  {out}")


if __name__ == "__main__":
    main()
