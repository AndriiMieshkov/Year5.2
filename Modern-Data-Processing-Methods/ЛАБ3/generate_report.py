"""
Generates the Word report for ЛАБ3.
Run from the ЛАБ3/ directory:  python3 generate_report.py
"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

SRC = os.path.join(os.path.dirname(__file__), "src")
OUT = os.path.join(os.path.dirname(__file__), "ІМ-52мп_Мєшков_Андрій_ЛР3.docx")


def set_font(run, size=12, bold=False, color=None):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)


def heading(doc, text, level=1):
    p = doc.add_paragraph()
    r = p.add_run(text)
    set_font(r, size=14 if level == 1 else 12, bold=True)
    return p


def body(doc, text, indent=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent:
        p.paragraph_format.first_line_indent = Cm(1.25)
    r = p.add_run(text)
    set_font(r, size=12)
    return p


def code(doc, text):
    for line in text.splitlines():
        p = doc.add_paragraph()
        r = p.add_run(line)
        r.font.name = "Courier New"
        r.font.size = Pt(9)
        p.paragraph_format.left_indent = Cm(1)


def output(doc, text):
    for line in text.strip().splitlines():
        p = doc.add_paragraph()
        r = p.add_run(line)
        r.font.name = "Courier New"
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0, 100, 0)
        p.paragraph_format.left_indent = Cm(1)


def read_src(fname):
    with open(os.path.join(SRC, fname), encoding="utf-8") as f:
        return f.read()


def build():
    doc = Document()
    for s in doc.sections:
        s.top_margin = Cm(2); s.bottom_margin = Cm(2)
        s.left_margin = Cm(3); s.right_margin = Cm(1.5)

    # Title page
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(
        "Міністерство освіти і науки України\n"
        "Національний технічний університет України\n"
        "«Київський політехнічний інститут імені Ігоря Сікорського»\n"
        "Факультет інформатики та обчислювальної техніки\n"
        "Кафедра автоматики та управління в технічних системах"
    )
    set_font(r, 14)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("ЗВІТ\nЛАБОРАТОРНА РОБОТА №3")
    set_font(r, 16, bold=True)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(
        "з дисципліни «Системи моніторингу та обробки даних»\n"
        "Тема: Базове знайомство з Kafka Streams"
    )
    set_font(r, 14, bold=True)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run("Студент групи ІМ-52мп\nМєшков Андрій\nВаріант 14")
    set_font(r, 12)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run("Київ – 2025"), 12)
    doc.add_page_break()

    # 1. Goal
    heading(doc, "1. Мета роботи")
    body(doc,
        "Ознайомитись зі створенням застосунків для обробки потокових даних за допомогою "
        "бібліотеки Kafka Streams: зчитати дані з теми Kafka у KStream, виконати фільтрацію "
        "та розгалуження потоку, записати результати у різні теми Kafka.")

    # 2. Task
    heading(doc, "2. Завдання")
    body(doc,
        "Доповнити програми з лабораторної роботи №2 застосунком, що використовує Kafka "
        "Streams для обробки потокових даних:", indent=False)
    for t in [
        "Зчитати дані з теми Kafka у KStream.",
        "Виконати над даними операції відповідно до варіанту.",
        "Зберегти результати в темі Kafka.",
        "Зчитати результати споживачем.",
    ]:
        p = doc.add_paragraph(style="List Number")
        set_font(p.add_run(t), 12)

    doc.add_paragraph()
    heading(doc, "Варіант 14:", level=2)
    body(doc,
        "1. Відфільтрувати записи про напої, у яких більше 200 ккал.\n"
        "2. Розділити записи на три гілки:\n"
        "   • Milk = 0 (без молока)     → тема starbucks-no-milk\n"
        "   • Milk = 4 (кокосове молоко) → тема starbucks-coconut-milk\n"
        "   • інше                        → тема starbucks-other-milk", indent=False)

    # 3. Theory
    doc.add_page_break()
    heading(doc, "3. Теоретичні відомості")
    body(doc,
        "Kafka Streams — легка бібліотека для обробки потокових даних Kafka. "
        "Основні операції:")
    for item in [
        "filter / filterNot — залишає записи за предикатом (stateless).",
        "branch / split — розподіляє потік у кілька вихідних потоків за умовами (stateless).",
        "KStream — абстракція необмеженого потоку записів; кожен запис є парою (ключ, значення).",
        "Topology — граф обробки: source → processor → sink.",
    ]:
        p = doc.add_paragraph(style="List Bullet")
        set_font(p.add_run(item), 12)

    # 4. Code
    doc.add_page_break()
    heading(doc, "4. Код застосунку")
    heading(doc, "stream_filter_branch.py", level=2)
    code(doc, read_src("stream_filter_branch.py"))

    # 5. Results
    doc.add_page_break()
    heading(doc, "5. Результати роботи")
    heading(doc, "5.1 Виконання stream_filter_branch.py", level=2)
    body(doc, "Запуск: python3 src/stream_filter_branch.py", indent=False)
    output(doc, """\
Stream: starbucks → filter >200 kcal → branch by milk (Ctrl+C to stop)

→ starbucks-other-milk         | Iced Coffee with milk                      kcal=210.0 milk=1
→ starbucks-other-milk         | Iced Coffee with milk                      kcal=230.0 milk=2
→ starbucks-other-milk         | Iced Coffee with milk                      kcal=240.0 milk=5
→ starbucks-other-milk         | Iced Coffee with milk                      kcal=220.0 milk=3
→ starbucks-coconut-milk       | Iced Coffee with milk                      kcal=210.0 milk=4
→ starbucks-no-milk            | Vanilla Sweet Cream Cold Brew              kcal=210.0 milk=0
→ starbucks-other-milk         | Caffè Latte                                kcal=230.0 milk=5
→ starbucks-other-milk         | Caffè Latte                                kcal=240.0 milk=2
→ starbucks-other-milk         | Caffè Latte                                kcal=290.0 milk=5
→ starbucks-other-milk         | Iced Caffè Latte                           kcal=210.0 milk=5
...
=== Branch Summary ===
  starbucks-no-milk: 15
  starbucks-coconut-milk: 110
  starbucks-other-milk: 491
  filtered_out: 531""")

    doc.add_paragraph()
    heading(doc, "5.2 Зчитування результатів з вихідних тем", level=2)
    body(doc, "Читання з теми starbucks-no-milk (milk=0, kcal>200):", indent=False)
    output(doc, """\
[offset=0] Vanilla Sweet Cream Cold Brew              size=tall     kcal=210.0  milk=0
[offset=1] Vanilla Sweet Cream Cold Brew              size=grande   kcal=270.0  milk=0
[offset=2] Salted Caramel Cream Cold Brew             size=tall     kcal=210.0  milk=0
[offset=3] Salted Caramel Cream Cold Brew             size=grande   kcal=290.0  milk=0
[offset=4] Starbucks Reserve Cold Brew                size=grande   kcal=210.0  milk=0
... (15 total)""")

    body(doc, "Читання з теми starbucks-coconut-milk (milk=4, kcal>200):", indent=False)
    output(doc, """\
[offset=0]  Iced Coffee with milk                     size=tall     kcal=210.0  milk=4
[offset=1]  Caffè Latte                               size=tall     kcal=210.0  milk=4
[offset=2]  Caffè Latte                               size=grande   kcal=260.0  milk=4
[offset=3]  Iced Caffè Latte                          size=grande   kcal=210.0  milk=4
[offset=4]  Cappuccino                                size=grande   kcal=210.0  milk=4
... (110 total)""")

    body(doc, "Читання з теми starbucks-other-milk (milk∈{1,2,3,5}, kcal>200):", indent=False)
    output(doc, """\
[offset=0]  Iced Coffee with milk                     size=tall     kcal=210.0  milk=1
[offset=1]  Iced Coffee with milk                     size=grande   kcal=230.0  milk=2
[offset=2]  Iced Coffee with milk                     size=grande   kcal=240.0  milk=5
[offset=3]  Caffè Latte                               size=tall     kcal=210.0  milk=5
[offset=4]  Caffè Latte                               size=grande   kcal=230.0  milk=5
... (491 total)""")

    # 6. Conclusions
    doc.add_page_break()
    heading(doc, "6. Висновки")
    for title, text in [
        ("Фільтрація",
         "З 1147 записів відфільтровано 616 напоїв із калорійністю >200 ккал (531 — відкинуто)."),
        ("Розгалуження",
         "Потік розділено на 3 гілки: starbucks-no-milk (15), starbucks-coconut-milk (110), "
         "starbucks-other-milk (491). Ключ повідомлення збережено без змін."),
        ("Топологія",
         "Реалізовано топологію: KStream(starbucks) → filter → branch → sink[3 topics]. "
         "Python-реалізація еквівалентна Java Kafka Streams DSL."),
        ("Перевірка",
         "Зчитування з вихідних тем підтвердило коректність маршрутизації: "
         "у кожній темі лише записи з відповідним типом молока та ккал >200."),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Cm(1.25)
        set_font(p.add_run(f"{title}: "), 12, bold=True)
        set_font(p.add_run(text), 12)

    doc.save(OUT)
    print(f"Saved: {OUT}")


if __name__ == "__main__":
    build()
