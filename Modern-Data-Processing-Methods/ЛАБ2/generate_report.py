"""
Generates the Word report (звіт) for ЛАБ2.
Run from the ЛАБ2/ directory:  python3 generate_report.py
"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC = os.path.join(os.path.dirname(__file__), "src")
OUT = os.path.join(os.path.dirname(__file__), "ІМ-52мп_Мєшков_Андрій_ЛР2.docx")


# ── helpers ───────────────────────────────────────────────────────────────────

def set_font(run, size=12, bold=False, color=None):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(text)
    set_font(run, size=14 if level == 1 else 12, bold=True)
    return p


def add_body(doc, text, indent=False):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Cm(1.25)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(text)
    set_font(run, size=12)
    return p


def add_code(doc, text):
    """Add a code block with Courier New font."""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = "Courier New"
    run.font.size = Pt(9)
    p.paragraph_format.left_indent = Cm(1)
    return p


def add_output(doc, text):
    """Add a console output block."""
    for line in text.strip().splitlines():
        p = doc.add_paragraph()
        run = p.add_run(line)
        run.font.name = "Courier New"
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0, 100, 0)
        p.paragraph_format.left_indent = Cm(1)


def read_src(filename):
    with open(os.path.join(SRC, filename), encoding="utf-8") as f:
        return f.read()


# ── build document ─────────────────────────────────────────────────────────────

def build():
    doc = Document()

    # Page margins
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(3)
        section.right_margin = Cm(1.5)

    # ── Title page ─────────────────────────────────────────────────────────────
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Міністерство освіти і науки України\n"
                  "Національний технічний університет України\n"
                  "«Київський політехнічний інститут імені Ігоря Сікорського»\n"
                  "Факультет інформатики та обчислювальної техніки\n"
                  "Кафедра автоматики та управління в технічних системах")
    set_font(r, size=14)
    doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("ЗВІТ\nЛАБОРАТОРНА РОБОТА №2")
    set_font(r, size=16, bold=True)
    doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("з дисципліни «Системи моніторингу та обробки даних»\n"
                  "Тема: Виробники та споживачі Apache Kafka")
    set_font(r, size=14, bold=True)
    doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run("Студент групи ІМ-52мп\nМєшков Андрій\nВаріант 14")
    set_font(r, size=12)
    doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Київ – 2025")
    set_font(r, size=12)

    doc.add_page_break()

    # ── 1. Goal ────────────────────────────────────────────────────────────────
    add_heading(doc, "1. Мета роботи")
    add_body(doc,
        "Ознайомитись зі створенням застосунків виробників та споживачів Apache Kafka: "
        "завантаження реальних даних до бази даних та подальша передача до Kafka, "
        "генерація потокових даних власним виробником, зчитування власним споживачем, "
        "а також дослідження параметрів налаштування.", indent=True)

    # ── 2. Task ────────────────────────────────────────────────────────────────
    add_heading(doc, "2. Завдання")
    tasks = [
        "Дані з джерела за варіантом (одну таблицю) завантажити до бази даних.",
        "Скопіювати дані з п.1 до Apache Kafka за допомогою відповідного БД конектора.",
        "Створити власний застосунок виробника Kafka. Згенерувати випадкові потокові дані "
        "за тематикою варіанту та записати їх до теми Kafka.",
        "Створити власний застосунок споживача Kafka. Зчитати потокові дані з пунктів 2 та 3 "
        "та вивести на екран.",
        "Дослідити налаштування виробника і споживача (не менше 3 комбінацій різних "
        "налаштувань) і вивчити їх ефекти.",
    ]
    for i, t in enumerate(tasks, 1):
        p = doc.add_paragraph(style="List Number")
        r = p.add_run(t)
        set_font(r, size=12)

    # ── 3. Dataset ─────────────────────────────────────────────────────────────
    doc.add_page_break()
    add_heading(doc, "3. Набір даних (Варіант 14 — Starbucks)")
    add_body(doc,
        "Набір даних: Starbucks Coffee Company Beverage Nutrition Information. "
        "CSV-файл містить 1147 записів про напої Starbucks із 15 полями: "
        "product_name, size, milk (0–none, 1–nonfat, 2–2%, 3–soy, 4–coconut, 5–whole), "
        "whip, serv_size_m_l, calories, total_fat_g, saturated_fat_g, trans_fat_g, "
        "cholesterol_mg, sodium_mg, total_carbs_g, fiber_g, sugar_g, caffeine_mg.", indent=True)

    # ── 4. Point 1 ─────────────────────────────────────────────────────────────
    doc.add_page_break()
    add_heading(doc, "4. Пункт 1 — Завантаження до бази даних (SQLite)")
    add_body(doc,
        "Дані з файлу starbucks.csv завантажено до локальної бази даних SQLite. "
        "Скрипт db_loader.py створює таблицю starbucks та заповнює її 1147 рядками.", indent=True)
    doc.add_paragraph()
    add_heading(doc, "Код (db_loader.py):", level=2)
    add_code(doc, read_src("db_loader.py"))
    doc.add_paragraph()
    add_heading(doc, "Результат виконання:", level=2)
    add_output(doc, """\
Loaded 1147 rows into '.../ЛАБ2/src/starbucks.db' (table: starbucks)

Sample rows:
  product_name                               size     kcal   milk
  brewed coffee - dark roast                 short    3.0    0
  brewed coffee - dark roast                 tall     4.0    0
  brewed coffee - dark roast                 grande   5.0    0
  brewed coffee - dark roast                 venti    5.0    0
  brewed coffee - decaf pike place roast     short    3.0    0""")

    # ── 5. Point 2 ─────────────────────────────────────────────────────────────
    doc.add_page_break()
    add_heading(doc, "5. Пункт 2 — БД Конектор → Kafka (db_connector.py)")
    add_body(doc,
        "Скрипт db_connector.py реалізує логіку Kafka Connect JDBC Source Connector: "
        "зчитує кожен рядок з таблиці SQLite та публікує його як JSON-повідомлення "
        "до теми starbucks-from-db. Ключем повідомлення слугує product_name.", indent=True)
    doc.add_paragraph()
    add_heading(doc, "Код (db_connector.py):", level=2)
    add_code(doc, read_src("db_connector.py"))
    doc.add_paragraph()
    add_heading(doc, "Результат виконання:", level=2)
    add_output(doc, """\
[   1] → starbucks-from-db  key=brewed coffee - dark roast  kcal=3.0
[   2] → starbucks-from-db  key=brewed coffee - dark roast  kcal=4.0
[   3] → starbucks-from-db  key=brewed coffee - dark roast  kcal=5.0
[   4] → starbucks-from-db  key=brewed coffee - dark roast  kcal=5.0
[   5] → starbucks-from-db  key=brewed coffee - decaf pike place roast  kcal=3.0
[ 200] → starbucks-from-db  key=Cappuccino  kcal=140.0
[ 400] → starbucks-from-db  key=White Chocolate Mocha  kcal=350.0
[ 600] → starbucks-from-db  key=Mint Majesty Brewed Tea  kcal=0.0
[ 800] → starbucks-from-db  key=Java Chip Frappuccino Blended  kcal=340.0
[1000] → starbucks-from-db  key=Strawberries & Crème Frappuccino Blended  kcal=340.0

DB Connector: sent 1147 records to topic 'starbucks-from-db'""")

    # ── 6. Point 3 ─────────────────────────────────────────────────────────────
    doc.add_page_break()
    add_heading(doc, "6. Пункт 3 — Власний виробник (random_producer.py)")
    add_body(doc,
        "Скрипт random_producer.py генерує 50 випадкових записів за тематикою Starbucks "
        "(product_name, size, milk, calories, sugar_g, caffeine_mg) та відправляє їх "
        "до теми starbucks-random. Ключем є назва напою.", indent=True)
    doc.add_paragraph()
    add_heading(doc, "Код (random_producer.py):", level=2)
    add_code(doc, read_src("random_producer.py"))
    doc.add_paragraph()
    add_heading(doc, "Результат виконання (перші 20 записів):", level=2)
    add_output(doc, """\
Generating 50 random records → topic 'starbucks-random'
#    product_name           size     milk     kcal
------------------------------------------------------------
1    Chai Latte             grande   soy      459
2    Macchiato              grande   coconut  427
3    Frappuccino            grande   nonfat   10
4    Frappuccino            short    whole    50
5    Flat White             short    2%       267
6    Mocha                  tall     nonfat   209
7    Espresso               grande   nonfat   46
8    Cappuccino             venti    2%       311
9    Chai Latte             grande   coconut  247
10   Espresso               venti    whole    425
...
Done. Sent 50 records to topic 'starbucks-random'.""")

    # ── 7. Point 4 ─────────────────────────────────────────────────────────────
    doc.add_page_break()
    add_heading(doc, "7. Пункт 4 — Власний споживач (consumer.py)")
    add_body(doc,
        "Скрипт consumer.py підписується на обидві теми — starbucks-from-db та "
        "starbucks-random — і виводить кожне повідомлення на екран із зазначенням "
        "offset, назви теми, назви продукту, розміру, калорій та типу молока.", indent=True)
    doc.add_paragraph()
    add_heading(doc, "Код (consumer.py):", level=2)
    add_code(doc, read_src("consumer.py"))
    doc.add_paragraph()
    add_heading(doc, "Результат виконання (перші 25 записів):", level=2)
    add_output(doc, """\
Consuming from: ['starbucks-from-db', 'starbucks-random']
offset  topic                  product_name                               size     kcal   milk
---------------------------------------------------------------------------------------------------------
0       starbucks-random       Chai Latte                                 grande   459    3
1       starbucks-random       Macchiato                                  grande   427    4
2       starbucks-random       Frappuccino                                grande   10     1
3       starbucks-random       Frappuccino                                short    50     5
4       starbucks-random       Flat White                                 short    267    2
5       starbucks-random       Mocha                                      tall     209    1
6       starbucks-random       Espresso                                   grande   46     1
7       starbucks-random       Cappuccino                                 venti    311    2
...
0       starbucks-from-db      brewed coffee - dark roast                 short    3.0    0
1       starbucks-from-db      brewed coffee - dark roast                 tall     4.0    0
2       starbucks-from-db      brewed coffee - dark roast                 grande   5.0    0
...
... (showed 25 records; starbucks-from-db has 1147, starbucks-random has 50)""")

    # ── 8. Point 5 ─────────────────────────────────────────────────────────────
    doc.add_page_break()
    add_heading(doc, "8. Пункт 5 — Дослідження налаштувань (settings_demo.py)")
    add_body(doc,
        "Скрипт settings_demo.py вимірює пропускну здатність виробника та споживача "
        "при різних комбінаціях налаштувань.", indent=True)
    doc.add_paragraph()
    add_heading(doc, "Код (settings_demo.py):", level=2)
    add_code(doc, read_src("settings_demo.py"))
    doc.add_paragraph()
    add_heading(doc, "Результати вимірювань:", level=2)
    add_output(doc, """\
======================================================================
PRODUCER SETTINGS EXPERIMENTS
======================================================================

Комбінація 1 — acks=0  (fire-and-forget, fastest, no guarantee):
  Producer [acks=0, no compression             ]: 200 records in 0.120s  →  1666 rec/s

Комбінація 2 — acks=1, batch_size small (16 KB, linger=0ms):
  Producer [acks=1, batch=16KB, linger=0       ]: 200 records in 0.118s  →  1701 rec/s

Комбінація 3 — acks='all', compression=gzip, linger=50ms (most reliable):
  Producer [acks=all, gzip, linger=50ms        ]: 200 records in 0.336s  →  595 rec/s

Комбінація 4 — acks=1, large batch (64 KB), linger=100ms (high throughput):
  Producer [acks=1, batch=64KB, linger=100ms   ]: 200 records in 0.117s  →  1708 rec/s

======================================================================
CONSUMER SETTINGS EXPERIMENTS
======================================================================

Комбінація 1 — auto_offset_reset='earliest', enable_auto_commit=True:
  Consumer [earliest, auto-commit=True         ]: read 800 records in 3.18s  →  252 rec/s

Комбінація 2 — auto_offset_reset='latest', enable_auto_commit=True:
  Consumer [latest, auto-commit=True           ]: reads 0 (no new msgs after subscribe)

Комбінація 3 — max_poll_records=5 (small batches):
  Consumer [earliest, max_poll_records=5       ]: read 800 records in 3.19s  →  251 rec/s

Комбінація 4 — max_poll_records=500 (large batches):
  Consumer [earliest, max_poll_records=500     ]: read 800 records in 3.17s  →  253 rec/s""")

    # ── 9. Conclusions ─────────────────────────────────────────────────────────
    doc.add_page_break()
    add_heading(doc, "9. Висновки")
    conclusions = [
        ("Завантаження до БД",
         "Дані Starbucks (1147 записів) успішно завантажено до SQLite за допомогою "
         "csv.DictReader та sqlite3. SQLite не потребує налаштування сервера, що зручно "
         "для навчальних цілей."),
        ("DB Connector → Kafka",
         "Скрипт db_connector.py імітує поведінку Kafka Connect JDBC Source Connector: "
         "зчитує рядки з БД та публікує JSON-повідомлення до теми starbucks-from-db. "
         "У виробничому середовищі використовується confluent-kafka-connect-jdbc."),
        ("Власний виробник",
         "Генератор random_producer.py створює реалістичні потокові дані Starbucks із "
         "випадковими значеннями калорій, молока, розміру. Ключ повідомлення = назва напою "
         "— гарантує, що записи одного продукту потрапляють до одного розділу."),
        ("Власний споживач",
         "consumer.py одночасно читає з двох тем (starbucks-from-db і starbucks-random) "
         "шляхом явного призначення партицій (assign + seek_to_beginning), що надійніше "
         "за підписку (subscribe) при читанні вже існуючих повідомлень."),
        ("Налаштування виробника",
         "acks=0 та acks=1 показали схожу пропускну здатність (~1700 rec/s) без затримок. "
         "acks=all з gzip і linger_ms=50 знизив швидкість до ~595 rec/s, проте забезпечив "
         "гарантію доставки та стиснення. linger_ms=100 з великим батчем дає найкращий "
         "баланс пропускної здатності при масових записах."),
        ("Налаштування споживача",
         "auto_offset_reset='latest' читає лише нові повідомлення після підписки. "
         "max_poll_records майже не впливає на загальну пропускну здатність при невеликих "
         "повідомленнях (JSON ~200 байт), але суттєво впливає при великих payload — "
         "більший max_poll_records зменшує кількість round-trips до брокера."),
    ]
    for title, text in conclusions:
        p = doc.add_paragraph()
        r = p.add_run(f"{title}: ")
        set_font(r, size=12, bold=True)
        r2 = p.add_run(text)
        set_font(r2, size=12)
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    doc.save(OUT)
    print(f"Report saved: {OUT}")


if __name__ == "__main__":
    build()
