"""
Generates the Word report for ЛАБ6.
Run from the ЛАБ6/ directory:  python3 generate_report.py
"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

SRC = os.path.join(os.path.dirname(__file__), "src")
OUT = os.path.join(os.path.dirname(__file__), "ІМ-52мп_Мєшков_Андрій_ЛР6.docx")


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
    set_font(p.add_run("ЗВІТ\nЛАБОРАТОРНА РОБОТА №6"), 16, bold=True)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(
        "з дисципліни «Системи моніторингу та обробки даних»\n"
        "Тема: Перевірка даних в конвеєрі Apache Airflow"), 14, bold=True)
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
        "Навчитись будувати конвеєри Apache Airflow та проводити перевірку даних: "
        "реалізувати ELT-конвеєр (Extract → Load → Transform) з підтримкою валідаційних тестів.")

    # 2. Task
    heading(doc, "2. Завдання")
    for t in [
        "Створити простий конвеєр за шаблоном ELT: зчитати дані (starbucks.csv), "
        "завантажити до бази даних (SQLite), виконати кілька задач трансформації.",
        "Модифікувати DAG, додавши оператор перевірки даних з тестами та розгалуженням "
        "за результатом (validation_passed / validation_failed).",
    ]:
        p = doc.add_paragraph(style="List Number"); set_font(p.add_run(t), 12)

    # 3. Theory
    doc.add_page_break()
    heading(doc, "3. Теоретичні відомості")
    body(doc,
        "Apache Airflow — платформа організації робочих процесів. "
        "Конвеєри описуються як DAG (орієнтований ациклічний граф) у скриптах Python. "
        "Ключові компоненти:")
    for item in [
        "Scheduler — планує та запускає завдання за розкладом.",
        "Worker     — виконує завдання.",
        "Webserver  — UI для моніторингу запусків.",
        "DAG        — граф залежностей між завданнями.",
        "Operator   — реалізація одного завдання (PythonOperator, BranchPythonOperator, EmptyOperator).",
        "Trigger rule — умова запуску завдання (all_success, none_failed і т.д.).",
    ]:
        p = doc.add_paragraph(style="List Bullet"); set_font(p.add_run(item), 12)

    # 4. DAG structure
    doc.add_paragraph()
    heading(doc, "4. Структура DAG (starbucks_elt)", level=2)
    body(doc,
        "extract → load_to_db → [transform_high_cal ‖ transform_no_milk] "
        "→ join_transforms → validate_data → branch → validation_passed | validation_failed",
        indent=False)

    # 5. Code
    doc.add_page_break()
    heading(doc, "5. Код DAG")
    heading(doc, "dag_starbucks_elt.py", level=2)
    code(doc, read_src("dag_starbucks_elt.py"))
    doc.add_page_break()
    heading(doc, "run_dag.py — запуск без Airflow", level=2)
    code(doc, read_src("run_dag.py"))

    # 6. Results
    doc.add_page_break()
    heading(doc, "6. Виконання DAG")
    body(doc, "Запуск: python3 src/run_dag.py", indent=False)
    output(doc, """\
============================================================
ЛАБ6 — ELT Pipeline with Data Validation
============================================================
[extract] 1147 rows from CSV
  [XCom] row_count = 1147
[load_to_db] 1147 rows → SQLite (airflow_starbucks.db)
[transform_high_cal] 616 records with calories > 200
  [XCom] high_cal_count = 616
[transform_no_milk] 165 beverages, total calories: 11722
  [XCom] no_milk_total_cal = 11722.0
[validate_data]
  PASS  No null product_name
  PASS  calories in [0,1500]
  PASS  milk types valid (0-5)
  PASS  No duplicate rows
  [XCom] validation_errors = []
  [XCom] validation_passed = True
[branch_validation] → validation_passed
[validation_passed] Pipeline complete ✓""")

    doc.add_paragraph()
    body(doc,
        "При запуску через Airflow UI (localhost:8080) відображається граф DAG із "
        "кольоровим позначенням стану кожного завдання: зелений — success, "
        "червоний — failed, жовтий — running.", indent=False)

    # 7. Conclusions
    doc.add_page_break()
    heading(doc, "7. Висновки")
    for title, text in [
        ("ELT-конвеєр",
         "Реалізовано повний ELT-конвеєр: завантаження CSV до SQLite, "
         "паралельна трансформація (filter >200 kcal та no-milk), об'єднання гілок."),
        ("Валідація даних",
         "4 тести (null-перевірка, діапазон калорій, типи молока, дублікати) — "
         "всі PASS. Дані Starbucks є якісними та не містять аномалій."),
        ("BranchPythonOperator",
         "Розгалуження за результатом валідації дозволяє зупинити конвеєр при "
         "проблемах або продовжити обробку при успіху — без зміни коду DAG."),
        ("Airflow vs пряме виконання",
         "Функції DAG є звичайним Python-кодом і можуть виконуватись без Airflow "
         "через run_dag.py для швидкого тестування та демонстрації."),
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
