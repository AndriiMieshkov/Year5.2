"""
Generates the Word report for ЛАБ7.
Run from the ЛАБ7/ directory:  python3 generate_report.py
"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

SRC = os.path.join(os.path.dirname(__file__), "src")
OUT = os.path.join(os.path.dirname(__file__), "ІМ-52мп_Мєшков_Андрій_ЛР7.docx")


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
    set_font(p.add_run("ЗВІТ\nЛАБОРАТОРНА РОБОТА №7"), 16, bold=True)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(
        "з дисципліни «Системи моніторингу та обробки даних»\n"
        "Тема: Моделювання даних в конвеєрі Apache Airflow"), 14, bold=True)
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
        "Навчитись створювати та навчати моделі машинного навчання в конвеєрі Apache Airflow, "
        "а також використовувати XCom для передачі даних між завданнями.")

    # 2. Task
    heading(doc, "2. Завдання")
    body(doc,
        "Створити DAG з реалізацією задачі класифікації: "
        "підготовка ознак, навчання моделі, передача model_id між завданнями через XCom, "
        "оцінка моделі. Вхідні дані — набір Starbucks (Варіант 14).", indent=False)

    # 3. Theory
    doc.add_page_break()
    heading(doc, "3. Теоретичні відомості")
    heading(doc, "XCom (Cross-Communication):", level=2)
    body(doc,
        "XCom — механізм Airflow для обміну невеликими даними між завданнями "
        "в межах одного DAG-запуску.", indent=False)
    for item in [
        "xcom_push(key, value) — публікація значення з завдання.",
        "xcom_pull(task_ids, key) — отримання значення в іншому завданні.",
        "Дані зберігаються в метабазі Airflow; придатні для серіалізації.",
        "Обмеження: не підходить для великих об'єктів (моделей, DataFrame).",
    ]:
        p = doc.add_paragraph(style="List Bullet"); set_font(p.add_run(item), 12)

    doc.add_paragraph()
    heading(doc, "Модель класифікації:", level=2)
    body(doc, "Задача: передбачити high_calorie = (calories > 200) як бінарну мітку.", indent=False)
    body(doc,
        "Ознаки: total_fat_g, sugar_g, caffeine_mg, serv_size_m_l, whip. "
        "Алгоритм: LogisticRegression з StandardScaler. Розподіл: 80% train / 20% test.", indent=False)

    # 4. DAG structure
    doc.add_paragraph()
    heading(doc, "4. Структура DAG (starbucks_model_training)", level=2)
    body(doc,
        "extract → load_to_db → prepare_features → train_model → evaluate_model",
        indent=False)
    body(doc,
        "XCom між train_model і evaluate_model: model_id, train_accuracy, test_accuracy, model_path.",
        indent=False)

    # 5. Code
    doc.add_page_break()
    heading(doc, "5. Код DAG")
    heading(doc, "dag_starbucks_model.py", level=2)
    code(doc, read_src("dag_starbucks_model.py"))
    doc.add_page_break()
    heading(doc, "run_dag.py — запуск без Airflow", level=2)
    code(doc, read_src("run_dag.py"))

    # 6. Results — DAG execution
    doc.add_page_break()
    heading(doc, "6. Виконання DAG")
    body(doc, "Запуск: python3 src/run_dag.py", indent=False)
    output(doc, """\
============================================================
ЛАБ7 — ML Model Training Pipeline with XCom
============================================================
[extract] 1147 rows
[load_to_db] 1147 rows → airflow_starbucks_lab7.db
[prepare_features] 1147 rows  low-cal=531 high-cal=616
  [XCom push] feature_count = 1147
[train_model] model_id=b6863bbe  train_acc=0.9433  test_acc=0.9652
  [XCom push] model_id = 'b6863bbe'
  [XCom push] train_accuracy = 0.9433
  [XCom push] test_accuracy = 0.9652
  [XCom push] model_path = '.../models/model_b6863bbe.pkl'""")

    # 7. XCom messages
    doc.add_page_break()
    heading(doc, "7. Повідомлення XCom (evaluate_model)")
    body(doc,
        "Завдання evaluate_model витягує всі значення з XCom, "
        "що були опубліковані завданням train_model:", indent=False)
    output(doc, """\
[evaluate_model]  Pulling XComs...
  [XCom pull] model_id       = 'b6863bbe'
  [XCom pull] train_accuracy = 0.9433
  [XCom pull] test_accuracy  = 0.9652
  [XCom pull] model_path     = '.../models/model_b6863bbe.pkl'

Classification Report (predict high_calorie = calories > 200):
                 precision  recall  f1-score  support
low-cal(<=200)     0.95      0.97    0.96      106
high-cal(>200)     0.98      0.96    0.97      124
      accuracy                       0.97      230
     macro avg     0.96      0.97    0.97      230
  weighted avg     0.97      0.97    0.97      230

Confusion Matrix:
[[103   3]
 [  5 119]]
  [XCom push] evaluation_done = True""")

    # 8. Conclusions
    doc.add_page_break()
    heading(doc, "8. Висновки")
    for title, text in [
        ("XCom",
         "Механізм XCom успішно передав model_id, train_accuracy, test_accuracy і model_path "
         "між завданнями train_model та evaluate_model. "
         "Значення зберігаються у метабазі і доступні в UI Airflow (Admin → XComs)."),
        ("Модель",
         "LogisticRegression досягла точності 96.5% на тестовій вибірці. "
         "F1-score = 0.97 для обох класів свідчить про збалансовану якість класифікації. "
         "Матриця помилок: лише 8 помилок з 230 прикладів."),
        ("Конвеєр",
         "DAG реалізує повний цикл ML: extract → load → features → train → evaluate. "
         "Кожне завдання ізольоване та може бути перезапущене окремо при збої."),
        ("Модель збережена",
         "Навчена модель серіалізована у файл .pkl у директорії src/models/. "
         "При кожному запуску генерується унікальний model_id для відстеження версій."),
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
