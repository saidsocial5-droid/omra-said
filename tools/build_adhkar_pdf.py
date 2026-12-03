"""كتيّب أذكار وأدعية «عمرة سعيد» — يولّد PDF بحجم A5 قابل للطباعة من بيانات التطبيق."""
import json, html, re, sys
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

D = json.load(open('/tmp/adhkar.json'))
PARTS = [
  ('الجزء الأول: أذكار العمرة والزيارة', ['العمرة', 'رؤية الكعبة', 'المسجد', 'عند قبر النبي ﷺ', 'المدينة والبقيع', 'بعد العمرة']),
  ('الجزء الثاني: أذكار اليوم والليلة', ['الصباح والمساء', 'بعد الصلاة', 'النوم والاستيقاظ', 'السفر', 'أذكار يومية', 'الاستغفار والتسبيح']),
  ('الجزء الثالث: الأدعية الجامعة', ['أدعية قرآنية', 'أدعية نبوية', 'الكرب والهم', 'أدعية لمواقف', 'الوالدين والأهل']),
]
TOTAL = sum(len(D[c]) for _, cs in PARTS for c in cs)
esc = html.escape

def item(a, n):
    x = a['x']
    if x.startswith('💡'):
        return f'<div class="note"><b>تنبيه:</b> {esc(x.lstrip("💡 ").strip())}</div>'
    cnt = a.get('c', 0)
    badge = f'<span class="cnt">{cnt} {"مرة" if cnt in (1,) or cnt>10 else "مرات"}</span>' if cnt and cnt > 1 else ''
    return f'<div class="d"><div class="num">{n}</div><div class="t">{esc(x)}{badge}</div><div class="s">{esc(a["s"])}</div></div>'

KEYS = [c for _, cs in PARTS for c in cs] + ['صفة العمرة مختصرة', 'أدعيتي ومن أوصاني بالدعاء']
def mk(k): return f'<span class="mk">QQ{KEYS.index(k):02d}QQ</span>'

def body(toc_pages):
    out = []
    # الغلاف
    out.append(f'''<section class="cover">
      <div class="orn">✦ ✦ ✦</div>
      <h1>عمرة سعيد</h1>
      <h2>كتيّب الأذكار والأدعية</h2>
      <p class="sub">{TOTAL} ذكراً ودعاءً من القرآن الكريم والسنة النبوية<br>مرتبة حسب المناسبة، مع المصدر</p>
      <div class="orn">✦ ✦ ✦</div>
      <p class="trip">رحلة العمرة — دجنبر 2026<br>الرباط ← جدة ← مكة المكرمة ← المدينة المنورة</p>
      <p class="q">﴿وَأَتِمُّوا الْحَجَّ وَالْعُمْرَةَ لِلَّهِ﴾ — البقرة 196</p>
    </section>''')
    # الفهرس
    rows = []
    for title, cats in PARTS:
        rows.append(f'<tr class="pt"><td colspan="3">{esc(title)}</td></tr>')
        for c in cats:
            rows.append(f'<tr><td>{esc(c)}</td><td class="c">{len(D[c])}</td><td class="p">{toc_pages.get(c, "")}</td></tr>')
    for extra in ['صفة العمرة مختصرة', 'أدعيتي ومن أوصاني بالدعاء']:
        rows.append(f'<tr class="pt"><td>{extra}</td><td></td><td class="p">{toc_pages.get(extra, "")}</td></tr>')
    out.append(f'''<section class="toc"><h2 class="h">الفهرس</h2>
      <table><tr class="hd"><td>القسم</td><td class="c">العدد</td><td class="p">الصفحة</td></tr>{"".join(rows)}</table>
      <div class="note"><b>عن المصادر:</b> كُتب تحت كل ذكر مصدره. وما في إسناده ضعف أو كان موقوفاً على صحابي نُبّه عليه. يُستحسن عرض هذا الكتيّب على عالم موثوق قبل السفر.</div>
    </section>''')
    # صفة العمرة مختصرة
    steps = [
      ('الإحرام من الميقات', 'الاغتسال والتطيّب (للرجل في البدن)، ثم لبس الإحرام. في الطائرة: عند إعلان محاذاة الميقات تنوي وتقول: «لبيك عمرة».'),
      ('التلبية', 'لبيك اللهم لبيك، لبيك لا شريك لك لبيك، إن الحمد والنعمة لك والملك، لا شريك لك — حتى تبدأ الطواف.'),
      ('دخول المسجد الحرام', 'تقدّم الرجل اليمنى: «بسم الله، والصلاة والسلام على رسول الله، اللهم افتح لي أبواب رحمتك».'),
      ('الطواف 7 أشواط', 'من الحجر الأسود والكعبة عن يسارك، مع الطهارة. الاضطباع والرَّمَل للرجل. تشير إلى الحجر وتقول: «الله أكبر». بين الركن اليماني والحجر: «ربنا آتنا في الدنيا حسنة وفي الآخرة حسنة وقنا عذاب النار». لا دعاء مخصص لكل شوط.'),
      ('ركعتا الطواف', 'خلف المقام إن تيسّر، وإلا في أي مكان من المسجد: الكافرون ثم الإخلاص. ثم الشرب من زمزم والدعاء.'),
      ('السعي 7 أشواط', 'تبدأ بالصفا: «إن الصفا والمروة من شعائر الله، أبدأ بما بدأ الله به» (أول مرة فقط)، ثم الذكر والدعاء على الصفا والمروة ثلاثاً. الإسراع للرجل بين العلمين الأخضرين. تنتهي بالمروة.'),
      ('الحلق أو التقصير', 'الحلق أفضل للرجل أو التقصير من جميع الرأس، والمرأة تقص قدر أنملة. وبه تمت العمرة وحلّ كل شيء.'),
    ]
    out.append('<section class="steps"><h2 class="h">صفة العمرة مختصرة' + mk('صفة العمرة مختصرة') + '</h2>' +
               ''.join(f'<div class="st"><span class="sn">{i}</span><div><b>{esc(t)}</b><br>{esc(d)}</div></div>' for i, (t, d) in enumerate(steps, 1)) +
               '</section>')
    # الأقسام
    n = 0
    for title, cats in PARTS:
        out.append(f'<section class="part"><div class="partt">{esc(title)}</div></section>')
        for c in cats:
            items = []
            for a in D[c]:
                if not a['x'].startswith('💡'):
                    n += 1
                items.append(item(a, n))
            out.append(f'<section class="cat"><h2 class="h">{esc(c)}{mk(c)}</h2>{"".join(items)}</section>')
    # صفحة أدعيتي
    out.append('<section class="mine"><h2 class="h">أدعيتي ومن أوصاني بالدعاء' + mk('أدعيتي ومن أوصاني بالدعاء') + '</h2>'
               '<p class="muted">اكتب هنا أسماء من أوصاك بالدعاء وحاجاتك، حتى لا تنساهم في الطواف والسعي والروضة.</p>'
               + '<div class="line"></div>' * 22 +
               '<p class="end">﴿رَبَّنَا تَقَبَّلْ مِنَّا إِنَّكَ أَنتَ السَّمِيعُ الْعَلِيمُ﴾</p></section>')
    return '\n'.join(out)

CSS = '''
@page { size: A5; margin: 14mm 12mm 16mm 12mm; }
* { box-sizing: border-box; }
body { font-family: 'DejaVu Sans', sans-serif; direction: rtl; color: #1d2a24; font-size: 10.2pt; line-height: 1.95; margin: 0; }
section { page-break-before: always; }
section.cover { page-break-before: auto; text-align: center; padding-top: 30mm; }
.cover h1 { font-size: 30pt; color: #0b3d2e; margin: 6mm 0 2mm; }
.cover h2 { font-size: 16pt; color: #9a7a2e; margin: 0 0 6mm; font-weight: normal; }
.cover .sub { font-size: 11pt; }
.cover .orn { color: #c9a14a; letter-spacing: 6px; font-size: 13pt; }
.cover .trip { margin-top: 14mm; font-size: 10pt; color: #5f6f67; }
.cover .q { margin-top: 12mm; font-size: 12pt; color: #0b3d2e; }
.h { font-size: 15pt; color: #0b3d2e; border-bottom: 2px solid #c9a14a; padding-bottom: 2mm; margin: 0 0 4mm; }
table { width: 100%; border-collapse: collapse; font-size: 10pt; }
td { padding: 1.2mm 2mm; border-bottom: 1px dotted #ccc; }
tr.hd td { font-weight: bold; color: #0b3d2e; border-bottom: 2px solid #0b3d2e; }
tr.pt td { font-weight: bold; background: #f5ead0; }
td.c, td.p { width: 16mm; text-align: center; }
.d { border-right: 3px solid #c9a14a; background: #fffdf7; padding: 2mm 3mm; margin: 0 0 3mm; page-break-inside: avoid; position: relative; }
.num { position: absolute; left: 2mm; top: 1.5mm; font-size: 7.5pt; color: #9a7a2e; }
.t { font-size: 11.5pt; line-height: 2.05; padding-left: 7mm; }
.cnt { display: inline-block; margin-right: 2mm; font-size: 8.5pt; background: #0b3d2e; color: #fff; border-radius: 3mm; padding: 0 2.2mm; line-height: 1.7; }
.s { font-size: 8.2pt; color: #5f6f67; line-height: 1.6; margin-top: 0.8mm; }
.note { background: #e8f2ec; border-right: 3px solid #13573f; padding: 2mm 3mm; margin: 0 0 3mm; font-size: 9pt; page-break-inside: avoid; }
.part { display: flex; align-items: center; justify-content: center; height: 150mm; }
.partt { font-size: 19pt; color: #0b3d2e; text-align: center; border-top: 2px solid #c9a14a; border-bottom: 2px solid #c9a14a; padding: 6mm 4mm; }
.st { display: flex; gap: 3mm; margin: 0 0 2mm; page-break-inside: avoid; font-size: 9pt; line-height: 1.8; }
.sn { flex: 0 0 7mm; height: 7mm; border-radius: 50%; background: #0b3d2e; color: #fff; text-align: center; line-height: 7mm; font-size: 9pt; }
.mk { color: #fff; font-size: 1pt; }
.muted { color: #5f6f67; font-size: 9pt; }
.line { border-bottom: 1px solid #bbb; height: 7.5mm; }
.end { text-align: center; color: #0b3d2e; margin-top: 6mm; font-size: 11pt; }
'''

def render(toc_pages, path):
    doc = f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body(toc_pages)}</body></html>'
    open('/home/claude/booklet/booklet.html', 'w').write(doc)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
        pg = b.new_page()
        pg.goto('file:///home/claude/booklet/booklet.html')
        pg.pdf(path=path, format='A5', print_background=True, display_header_footer=True,
               header_template='<div></div>',
               footer_template='<div style="width:100%;text-align:center;font-size:8px;color:#888;font-family:DejaVu Sans">عمرة سعيد — <span class="pageNumber"></span> / <span class="totalPages"></span></div>',
               margin={'top': '14mm', 'bottom': '16mm', 'left': '12mm', 'right': '12mm'})
        b.close()

def find_pages(path):
    keys = [c for _, cs in PARTS for c in cs] + ['صفة العمرة مختصرة', 'أدعيتي ومن أوصاني بالدعاء']
    r = PdfReader(path)
    texts = [(i + 1, re.sub(r'\s+', '', p.extract_text() or '')) for i, p in enumerate(r.pages)]
    found = {}
    # نبحث عن العنوان في الصفحات بعد الفهرس (الصفحة 3 فما بعد)
    for j, k in enumerate(KEYS):
        for i, t in texts:
            if f'QQ{j:02d}QQ' in t:
                found[k] = i; break
    return found, len(r.pages)

if __name__ == '__main__':
    out = '/home/claude/booklet/omra-said-adhkar.pdf'
    render({}, out)
    pages, n = find_pages(out)
    render(pages, out)
    pages2, n2 = find_pages(out)
    print('pages', n2, 'toc found', len(pages2), pages2 == pages)
    print(pages2)
