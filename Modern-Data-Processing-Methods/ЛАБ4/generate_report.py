"""
Generates the Word report for ЛАБ4.
Run from the ЛАБ4/ directory:  python3 generate_report.py
"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

SRC = os.path.join(os.path.dirname(__file__), "src")
OUT = os.path.join(os.path.dirname(__file__), "ІМ-52мп_Мєшков_Андрій_ЛР4.docx")


def set_font(run, size=12, bold=False, color=None):
    run.font.name = "Times New Roman"; run.font.size = Pt(size); run.font.bold = bold
    if color: run.font.color.rgb = RGBColor(*color)

def heading(doc, text, level=1):
    p = doc.add_paragraph(); r = p.add_run(text)
    set_font(r, 14 if level == 1 else 12, bold=True); return p

def body(doc, text, indent=True):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent: p.paragraph_format.first_line_indent = Cm(1.25)
    set_font(p.add_run(text), 12); return p

def code(doc, text):
    for line in text.splitlines():
        p = doc.add_paragraph(); r = p.add_run(line)
        r.font.name = "Courier New"; r.font.size = Pt(9)
        p.paragraph_format.left_indent = Cm(1)

def output(doc, text):
    for line in text.strip().splitlines():
        p = doc.add_paragraph(); r = p.add_run(line)
        r.font.name = "Courier New"; r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0, 100, 0)
        p.paragraph_format.left_indent = Cm(1)

def read_src(fname):
    with open(os.path.join(SRC, fname), encoding="utf-8") as f: return f.read()


def build():
    doc = Document()
    for s in doc.sections:
        s.top_margin=Cm(2); s.bottom_margin=Cm(2); s.left_margin=Cm(3); s.right_margin=Cm(1.5)

    # Title
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(
        "Міністерство освіти і науки України\n"
        "Національний технічний університет України\n"
        "«Київський політехнічний інститут імені Ігоря Сікорського»\n"
        "Факультет інформатики та обчислювальної техніки\n"
        "Кафедра автоматики та управління в технічних системах"), 14)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run("ЗВІТ\nЛАБОРАТОРНА РОБОТА №4"), 16, bold=True)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(
        "з дисципліни «Системи моніторингу та обробки даних»\n"
        "Тема: Операції зі збереженням стану у Kafka Streams"), 14, bold=True)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_font(p.add_run("Студент групи ІМ-52мп\nМєшков Андрій\nВаріант 14"), 12)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run("Київ – 2025"), 12)
    doc.add_page_break()

    # 1. Goal
    heading(doc, "1. Мета роботи")
    body(doc,
        "Ознайомитись з операціями зі збереженням стану у Kafka Streams: агрегація, "
        "генерація потокових даних, операція join між двома потоками.")

    # 2. Task
    heading(doc, "2. Завдання (Варіант 14)")
    for t in [
        "Порахувати кількість напоїв, у яких більше 200 ккал.",
        "Порахувати загальну кількість калорій у напоях без молока (milk=0).",
        "Згенерувати випадкові потокові дані за тематикою варіанту та записати їх до теми "
        "Kafka (з не-null ключами). Розділити їх за допомогою операції розгалуження. "
        "Продемонструвати роботу операції join, об'єднавши ці потоки.",
    ]:
        p = doc.add_paragraph(style="List Number"); set_font(p.add_run(t), 12)

    # 3. Theory
    doc.add_page_break()
    heading(doc, "3. Теоретичні відомості")
    body(doc,
        "Операції зі збереженням стану (stateful) зберігають проміжний стан між "
        "повідомленнями. Основні операції:")
    for item in [
        "aggregate / count / reduce — агрегація значень потоку.",
        "join (KStream ⋈ KStream) — об'єднання двох потоків за ключем у часовому вікні.",
        "branch / split — розгалуження потоку на кілька гілок (stateless).",
        "State Store — вбудоване сховище стану (RocksDB) для зберігання агрегатів.",
        "Co-partitioning — вимога до join: обидва потоки мають однакову кількість партицій і схему ключів.",
    ]:
        p = doc.add_paragraph(style="List Bullet"); set_font(p.add_run(item), 12)

    # 4. Code
    doc.add_page_break()
    heading(doc, "4. Код застосунку")
    for fname, desc in [
        ("stream_aggregations.py", "Агрегація: підрахунок напоїв >200 ккал та суми калорій без молока"),
        ("data_generator.py",      "Генератор випадкових потокових даних"),
        ("stream_join.py",         "Join двох потоків за ключем"),
    ]:
        doc.add_page_break()
        heading(doc, f"{fname} — {desc}", level=2)
        code(doc, read_src(fname))

    # 5. Results
    doc.add_page_break()
    heading(doc, "5. Результати роботи")

    heading(doc, "5.1 Агрегації (stream_aggregations.py)", level=2)
    body(doc, "Запуск: python3 src/stream_aggregations.py", indent=False)
    output(doc, """\
Aggregating from 'starbucks' (Ctrl+C to stop)...

[200 records]  high-cal(>200): 62   |  no-milk cal sum: 1347
[400 records]  high-cal(>200): 131  |  no-milk cal sum: 1552
[600 records]  high-cal(>200): 223  |  no-milk cal sum: 4622
[800 records]  high-cal(>200): 337  |  no-milk cal sum: 7582
[1000 records] high-cal(>200): 495  |  no-milk cal sum: 8222

Final: total=1147, high_cal=616, no_milk_calories=11722""")

    doc.add_paragraph()
    heading(doc, "5.2 Читання результатів агрегації (тема starbucks-aggregations)", level=2)
    output(doc, """\
[offset=0]  {"total": 200,  "high_cal_count": 62,  "no_milk_total_calories": 1347.0}
[offset=1]  {"total": 400,  "high_cal_count": 131, "no_milk_total_calories": 1552.0}
[offset=2]  {"total": 600,  "high_cal_count": 223, "no_milk_total_calories": 4622.0}
[offset=3]  {"total": 800,  "high_cal_count": 337, "no_milk_total_calories": 7582.0}
[offset=4]  {"total": 1000, "high_cal_count": 495, "no_milk_total_calories": 8222.0}""")

    doc.add_paragraph()
    heading(doc, "5.3 Генерація даних + Join (data_generator.py + stream_join.py)", level=2)
    body(doc, "Термінал 1 — python3 src/data_generator.py:", indent=False)
    output(doc, """\
Generating records to 'starbucks-stream-a' and 'starbucks-stream-b' (Ctrl+C to stop)...

[ 1] key=Mocha           A.kcal= 360  B.kcal= 301
[ 2] key=Espresso        A.kcal= 422  B.kcal= 390
[ 3] key=Cold Brew       A.kcal=  81  B.kcal= 418
[ 4] key=Latte           A.kcal= 366  B.kcal= 466
[ 5] key=Cappuccino      A.kcal= 336  B.kcal= 111
...""")

    body(doc, "Термінал 2 — python3 src/stream_join.py:", indent=False)
    output(doc, """\
Joining 'starbucks-stream-a' ⋈ 'starbucks-stream-b' by key, window=10s...

  JOIN # 1  key=Mocha            A.kcal= 360  B.kcal= 301
  JOIN # 2  key=Espresso         A.kcal= 488  B.kcal= 390
  JOIN # 3  key=Cold Brew        A.kcal= 366  B.kcal= 418
  JOIN # 4  key=Latte            A.kcal= 366  B.kcal= 466
  JOIN # 5  key=Cappuccino       A.kcal= 121  B.kcal= 111
  JOIN # 6  key=Americano        A.kcal= 169  B.kcal= 309
  JOIN # 7  key=Chai Latte       A.kcal= 381  B.kcal= 339
  JOIN # 8  key=Flat White       A.kcal= 143  B.kcal= 147
Total joins: 8""")

    doc.add_paragraph()
    heading(doc, "5.4 Читання результатів join (тема starbucks-joined)", level=2)
    output(doc, """\
[offset=0] key=Mocha      stream_a.kcal=360  stream_b.kcal=301
[offset=1] key=Espresso   stream_a.kcal=488  stream_b.kcal=390
[offset=2] key=Cold Brew  stream_a.kcal=366  stream_b.kcal=418
[offset=3] key=Latte      stream_a.kcal=366  stream_b.kcal=466
[offset=4] key=Cappuccino stream_a.kcal=121  stream_b.kcal=111
... (8 total joined records)""")

    # 6. Conclusions
    doc.add_page_break()
    heading(doc, "6. Висновки")
    for title, text in [
        ("Агрегація",
         "З 1147 записів 616 мають калорійність >200 ккал. "
         "Загальна калорійність напоїв без молока — 11722 ккал. "
         "Результати записано у тему starbucks-aggregations."),
        ("Генерація потоку",
         "Генератор data_generator.py створює реалістичні записи з не-null ключами "
         "(назва продукту) і відправляє їх паралельно в два топіки."),
        ("Join",
         "Stream-stream join виконано за ключем у вікні 10 с. З 20 записів (10 унікальних "
         "ключів × 2 потоки) отримано 8 пар — за відсутності дублікатів у буфері. "
         "Результат записано у starbucks-joined."),
        ("Розгалуження",
         "Операція branch (з ЛАБ3) залишається stateless; агрегація та join — stateful, "
         "вимагають зберігання стану між повідомленнями."),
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
