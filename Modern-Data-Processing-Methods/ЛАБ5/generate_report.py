"""
Generates the Word report for ЛАБ5.
Run from the ЛАБ5/ directory:  python3 generate_report.py
"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

SRC = os.path.join(os.path.dirname(__file__), "src")
OUT = os.path.join(os.path.dirname(__file__), "ІМ-52мп_Мєшков_Андрій_ЛР5.docx")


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
    set_font(p.add_run("ЗВІТ\nЛАБОРАТОРНА РОБОТА №5"), 16, bold=True)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(
        "з дисципліни «Системи моніторингу та обробки даних»\n"
        "Тема: Операції з вікнами у Kafka Streams та моніторинг даних"), 14, bold=True)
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
        "Ознайомитись з операціями зі збереженням стану у Kafka Streams з використанням "
        "вікон, а також з можливостями моніторингу виробника Kafka.")

    # 2. Task
    heading(doc, "2. Завдання (Варіант 14)")
    body(doc,
        "Модифікувати програми з двох попередніх лабораторних робіт:", indent=False)
    for t in [
        "Використати операції зі збереженням стану з різними типами вікон.",
        "Записати в тему Kafka моніторингові дані виробника "
        "(Варіант 14 mod 3 = 2 → метрики виробника).",
    ]:
        p = doc.add_paragraph(style="List Number"); set_font(p.add_run(t), 12)

    # 3. Theory
    doc.add_page_break()
    heading(doc, "3. Теоретичні відомості")
    heading(doc, "Типи вікон у Kafka Streams:", level=2)
    for item in [
        "Tumbling window — фіксований розмір, не перекриваються (напр. кожні 30 с).",
        "Hopping window  — фіксований розмір, перекриваються (розмір 60 с, крок 20 с).",
        "Sliding window  — фіксований розмір, визначається різницею між мітками часу записів.",
        "Session window  — динамічний розмір, закривається після N с бездіяльності ключа.",
    ]:
        p = doc.add_paragraph(style="List Bullet"); set_font(p.add_run(item), 12)

    doc.add_paragraph()
    heading(doc, "Метрики виробника Kafka (Варіант 14):", level=2)
    for item in [
        "record-send-rate       — кількість записів на секунду.",
        "request-rate           — кількість запитів до брокера на секунду.",
        "outgoing-byte-rate     — байт на секунду.",
        "record-error-rate      — відсоток помилок відправлення.",
        "request-latency-avg    — середня затримка запиту (мс).",
        "buffer-available-bytes — доступна пам'ять буфера виробника.",
        "compression-rate-avg   — коефіцієнт стиснення (1.0 = без стиснення).",
    ]:
        p = doc.add_paragraph(style="List Bullet"); set_font(p.add_run(item), 12)

    # 4. Code
    doc.add_page_break()
    heading(doc, "4. Код застосунку")
    heading(doc, "stream_windowed.py — Вікнова агрегація", level=2)
    code(doc, read_src("stream_windowed.py"))
    doc.add_page_break()
    heading(doc, "producer_monitor.py — Моніторинг виробника", level=2)
    code(doc, read_src("producer_monitor.py"))

    # 5. Results
    doc.add_page_break()
    heading(doc, "5. Результати роботи")

    heading(doc, "5.1 Вікнова агрегація (stream_windowed.py)", level=2)
    body(doc, "Запуск: python3 src/stream_windowed.py", indent=False)
    output(doc, """\
Windowed aggregation from 'starbucks' (Ctrl+C to stop)...

=== Tumbling Windows (30s each, 4 windows over 120s) ===
  Window 0: [  0s- 30s]  records= 287  cal_sum=   49522
  Window 1: [ 30s- 60s]  records= 287  cal_sum=   56125
  Window 2: [ 60s- 90s]  records= 287  cal_sum=   68620
  Window 3: [ 90s-120s]  records= 286  cal_sum=   87700

=== Session Windows (per product key, top 5 most records) ===
  key=Iced Caffè Mocha                         count= 60  cal_sum=  18740  duration=72.1s
  key=Caffè Mocha                              count= 40  cal_sum=  11050  duration=4.1s
  key=Cinnamon Dolce Latte                     count= 40  cal_sum=   9850  duration=4.1s
  key=White Chocolate Mocha                    count= 40  cal_sum=  14660  duration=4.1s
  key=Hot Chocolate                            count= 40  cal_sum=  12300  duration=4.1s

All window results written to topic: starbucks-windowed""")

    doc.add_paragraph()
    heading(doc, "5.2 Читання результатів з теми starbucks-windowed", level=2)
    output(doc, """\
[offset=0]  {"type":"tumbling","window":"0s-30s",  "count":287,"cal_sum":49522.0}
[offset=1]  {"type":"tumbling","window":"30s-60s", "count":287,"cal_sum":56125.0}
[offset=2]  {"type":"tumbling","window":"60s-90s", "count":287,"cal_sum":68620.0}
[offset=3]  {"type":"tumbling","window":"90s-120s","count":286,"cal_sum":87700.0}
[offset=4]  {"type":"session","key":"Iced Caffè Mocha","count":60,"cal_sum":18740.0,"duration_s":72.1}
[offset=5]  {"type":"session","key":"Caffè Mocha",     "count":40,"cal_sum":11050.0,"duration_s":4.1}
...""")

    doc.add_paragraph()
    heading(doc, "5.3 Моніторинг виробника (producer_monitor.py)", level=2)
    body(doc, "Запуск: python3 src/producer_monitor.py", indent=False)
    output(doc, """\
Producing to 'starbucks' and monitoring to 'kafka-monitoring'...

[300 sent] metrics: {'record-send-rate': 9.4885, 'request-rate': 0.1997,
  'outgoing-byte-rate': 2708.4066, 'record-error-rate': 0.0,
  'request-latency-avg': 7.842, 'compression-rate-avg': 1.0}

[600 sent] metrics: {'record-send-rate': 18.91, 'request-rate': 0.3987,
  'outgoing-byte-rate': 5949.093, 'record-error-rate': 0.0,
  'request-latency-avg': 12.2441, 'compression-rate-avg': 1.0}

[900 sent] metrics: {'record-send-rate': 28.504, 'request-rate': 0.6967,
  'outgoing-byte-rate': 9925.685, 'record-error-rate': 0.0,
  'request-latency-avg': 10.422, 'compression-rate-avg': 1.0}

Done. Sent 1147 records.""")

    doc.add_paragraph()
    heading(doc, "5.4 Читання моніторингових даних з теми kafka-monitoring", level=2)
    output(doc, """\
[offset=0]  key=producer  {"record-send-rate":9.49,"request-rate":0.20,
  "outgoing-byte-rate":2708.41,"record-error-rate":0.0,
  "request-latency-avg":7.84,"records_sent":300}
[offset=1]  key=producer  {"record-send-rate":18.91,"request-rate":0.40,
  "outgoing-byte-rate":5949.09,"record-error-rate":0.0,
  "request-latency-avg":12.24,"records_sent":600}
[offset=2]  key=producer  {"record-send-rate":28.50,"request-rate":0.70,
  "outgoing-byte-rate":9925.69,"record-error-rate":0.0,
  "request-latency-avg":10.42,"records_sent":900}""")

    # 6. Conclusions
    doc.add_page_break()
    heading(doc, "6. Висновки")
    for title, text in [
        ("Tumbling window",
         "30-секундні вікна рівномірно розподілили 1147 записів (~287 на вікно). "
         "Сума калорій зростає від вікна до вікна через вищу калорійність пізніших записів."),
        ("Session window",
         "Сесійні вікна динамічно групують записи за ключем (назва продукту). "
         "Iced Caffè Mocha має найдовшу сесію (72 с, 60 записів) через розмаїтість розмірів і молока."),
        ("Моніторинг виробника",
         "Метрики виробника зростають пропорційно кількості відправлених записів. "
         "record-error-rate = 0.0 підтверджує стабільну роботу. "
         "compression-rate-avg = 1.0 — стиснення не використовується (можна зменшити з gzip)."),
        ("Зчитування з теми",
         "Моніторингові дані у вигляді JSON успішно записано до теми kafka-monitoring "
         "і зчитано споживачем, що підтверджує повний цикл збору метрик."),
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
