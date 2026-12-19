#!/usr/bin/env python3
"""Offline exam-prep app (UPSC / CDS / NDA / SSC previous-year papers).
Pure standard library (Tkinter). Data is stored in ./data/prep.json next to this file."""
import json
import os
import random
import re
import time
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, simpledialog, ttk

DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(DIR, 'data')
FILE = os.path.join(DATA_DIR, 'prep.json')

BG, PANEL, INPUT_BG = '#000000', '#0d0d0d', '#090909'
FG, DIM, LINE, ACC = '#e2e2e2', '#7a7a7a', '#242424', '#ffffff'
OK, BAD, WARN, MARK = '#5fbf5f', '#d95f5f', '#e0a526', '#4ea8de'
LETTERS = 'ABCD'
FONT = ('Segoe UI', 11)

DEFAULT_EXAMS = {
    'CDS': ['Elementary Mathematics', 'English', 'General Knowledge'],
    'NDA': ['Mathematics', 'General Ability Test'],
    'UPSC Prelims': ['General Studies I', 'CSAT'],
    'UPSC Mains': ['Essay', 'GS I', 'GS II', 'GS III', 'GS IV', 'Optional'],
    'SSC': ['Quantitative Aptitude', 'English', 'Reasoning', 'General Awareness'],
}

FOOTER_PATTERNS = [
    r'(?im)^\s*BFVS-[A-Z0-9-]+\s*$',
    r'(?im)^\s*\(\d{1,3}-[A-D]\)\s*$',
    r'(?im)^\s*page\s+\d+\s+(?:of|/)\s+\d+\s*$',
    r'(?im)^\s*space\s+for\s+rough\s+work\s*$',
    r'(?im)^\s*c\.?d\.?s\.?\s+examination.*$',
]

TOPIC_RULES = [
    ('Trigonometry', r'\b(sin|cos|tan|cot|sec|cosec|theta|radian|elevation|depression)\b'),
    ('Geometry & Mensuration', r'\b(triangle|circle|rhombus|parallelogram|polygon|cone|cylinder|sphere|cube|cuboid|chord|tangent|perimeter|area|volume)\b'),
    ('Statistics', r'\b(mean|median|mode|frequency|observation|pie\s+diagram|average)\b'),
    ('Number Theory', r'\b(lcm|hcf|prime|divisible|remainder|factor|integer|digit|logarithm)\b'),
    ('Algebra', r'\b(quadratic|polynomial|equation|root|inequality|ratio|proportion)\b'),
    ('Arithmetic', r'\b(profit|loss|interest|speed|train|boat|alloy|mixture|work)\b'),
]


def load():
    data = {}
    try:
        with open(FILE, encoding='utf-8') as f:
            data = json.load(f)
    except Exception:
        pass
    for k, v in (('qs', []), ('tests', []), ('notes', {}), ('fixed', {}), ('exams', {})):
        data.setdefault(k, v)
    if not isinstance(data['exams'], dict):
        data['exams'] = {}
    for exam, subjects in DEFAULT_EXAMS.items():
        data['exams'].setdefault(exam, list(subjects))
    return data


def save(data):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, FILE)


def pct(a, b):
    return round(a * 100 / b) if b else 0


def uid():
    return '%x%x' % (int(time.time() * 1000), random.getrandbits(24))


def infer_topic(text):
    low = text.lower()
    for topic, pat in TOPIC_RULES:
        if re.search(pat, low):
            return topic
    return ''


def clean_ocr_text(txt):
    txt = txt.replace('\x0c', '\n')
    for pat in FOOTER_PATTERNS:
        txt = re.sub(pat, '', txt)
    txt = re.sub(r'\bBFVS-[A-Z0-9-]+\s*\(\d{1,3}-[A-D]\)', ' ', txt)
    txt = re.sub(r'[ \t]+(?=\([a-dA-D]\)\s)', '\n', txt)
    if not re.search(r'(?m)^\s*\(?[aA][.)]', txt):
        txt = re.sub(r'(?m)^\s*\(?([1-4])\)\s', lambda m: f'({ "abcd"[int(m[1]) - 1] }) ', txt)
    return txt


def parse_key(key_txt):
    mapping = {}
    for num, ans in re.findall(r'(\d{1,3})\s*[-.:)]?\s*\(?([A-Da-d1-4])\)?(?![a-z])', key_txt or ''):
        idx = int(ans) - 1 if ans.isdigit() else LETTERS.index(ans.upper())
        mapping[int(num)] = idx
    return mapping


def parse(txt, key=''):
    out, cur, warnings = [], None, []
    txt = clean_ocr_text(txt)

    def push():
        nonlocal cur
        if not cur:
            return
        if cur['q'] and len(cur['o']) >= 2:
            if any(len(opt) > 220 for opt in cur['o']):
                warnings.append(f"Q{cur['n'] or '?'}: long option (possible OCR merge)")
            out.append(cur)
        cur = None

    for raw in txt.splitlines():
        line = raw.strip()
        if not line:
            continue
        m = re.match(r'(?i)^ans(?:wer)?\s*(?:[:\-.]\s*\(?|\()([A-Da-d1-4])\b', line)
        if cur and m:
            cur['a'] = int(m[1]) - 1 if m[1].isdigit() else LETTERS.index(m[1].upper())
            continue
        m = re.match(r'(?i)^(?:exp(?:lanation)?|sol(?:ution)?)\s*[:\-]\s*(.*)', line)
        if cur and m:
            cur['e'] = m[1]
            continue
        m = re.match(r'^\(?([A-Da-d])[.)]\s*(.*)', line)
        if cur and m and len(cur['o']) < 4 and LETTERS[len(cur['o'])] == m[1].upper():
            cur['o'].append(m[2])
            continue
        m = re.match(r'(?i)^(?:Q\s*\.?\s*)?(\d{1,3})\s*[.):]\s*(.+)', line)
        if m:
            push()
            cur = {'n': int(m[1]), 'q': m[2], 'o': [], 'a': -1, 'e': ''}
            continue
        m = re.match(r'(?i)^Q\s*[:.]\s*(.+)', line)
        if m:
            push()
            cur = {'n': 0, 'q': m[1], 'o': [], 'a': -1, 'e': ''}
            continue
        if cur:
            if cur['o']:
                cur['o'][-1] += ' ' + line
            else:
                cur['q'] += ' ' + line
    push()

    key_map = parse_key(key)
    for q in out:
        if q['a'] < 0 and q['n'] in key_map:
            q['a'] = key_map[q['n']]
    return out, warnings


def pdf_text(path):
    try:
        from pypdf import PdfReader
    except ImportError:
        messagebox.showinfo('PDF', 'PDF reading needs optional pypdf:\n\n    pip install pypdf')
        return ''
    text = '\n'.join((p.extract_text() or '') for p in PdfReader(path).pages)
    if len(text.strip()) < 50:
        messagebox.showwarning('PDF', 'Little or no text found; run OCR first (e.g. ocrmypdf).')
    return text


# ---------- UI helpers ----------
def lbl(p, t, dim=False, size=10, fg=None, **k):
    return tk.Label(
        p, text=t, bg=BG, fg=fg or (DIM if dim else FG),
        font=('Segoe UI', size), anchor='w', **k
    )


def btn(p, t, cmd, primary=False, **k):
    return tk.Button(
        p, text=t, command=cmd,
        bg=ACC if primary else PANEL, fg=BG if primary else FG,
        activebackground='#d0d0d0' if primary else '#1e1e1e',
        activeforeground=BG if primary else ACC,
        relief='flat', bd=0, highlightthickness=1, highlightbackground='#353535',
        padx=12, pady=5, font=('Segoe UI', 10), cursor='hand2', **k
    )


def combo(p, var, vals, w=16, cmd=None):
    c = ttk.Combobox(p, textvariable=var, values=vals, width=w)
    if cmd:
        c.bind('<<ComboboxSelected>>', lambda e: cmd())
    return c


def field(p, name):
    f = tk.Frame(p, bg=BG)
    lbl(f, name, dim=True, size=9).pack(anchor='w')
    f.pack(side='left', padx=(0, 10))
    return f


def head(p, t):
    lbl(p, t.upper(), size=9, fg=ACC).pack(anchor='w', pady=(14, 4))


def clear(f):
    for w in f.winfo_children():
        w.destroy()


def textbox(p, h, **k):
    return tk.Text(
        p, height=h, bg=INPUT_BG, fg=FG, insertbackground=ACC,
        bd=0, highlightthickness=1, highlightbackground=LINE, font=FONT, wrap='word', **k
    )


def acc(items, key):
    m = {}
    for i in items:
        n = i.get(key) or '-'
        m.setdefault(n, [0, 0])
        if i['s'] >= 0:
            m[n][1] += 1
            m[n][0] += i['s'] == i['a']
    return m


def draw_line(cv, vals):
    cv.delete('all')
    w, h, p = max(cv.winfo_width(), 300), 190, 28
    if not vals:
        cv.create_text(8, 12, text='No tests yet.', fill=DIM, anchor='w')
        return
    y = lambda a: h - p - a / 100 * (h - 2 * p)
    x = lambda i: p + ((w - 2 * p) / 2 if len(vals) < 2 else i * (w - 2 * p) / (len(vals) - 1))
    for g in (0, 50, 100):
        cv.create_line(p, y(g), w - p, y(g), fill=LINE)
        cv.create_text(2, y(g), text=str(g), fill=DIM, anchor='w', font=('Segoe UI', 8))
    if len(vals) > 1:
        pts = [coord for i, a in enumerate(vals) for coord in (x(i), y(a))]
        cv.create_line(*pts, fill=ACC, width=2)
    for i, a in enumerate(vals):
        cv.create_oval(x(i) - 3, y(a) - 3, x(i) + 3, y(a) + 3, fill=ACC, outline=ACC)
        cv.create_text(x(i), y(a) - 11, text=f'{a}%', fill=DIM, font=('Segoe UI', 8))


def draw_bars(cv, m):
    cv.delete('all')
    rows = sorted([(n, v) for n, v in m.items() if v[1]], key=lambda r: pct(*r[1]))[:10]
    if not rows:
        cv.create_text(4, 12, text='No data yet.', fill=DIM, anchor='w')
        return
    w = max(cv.winfo_width(), 300)
    cv.config(height=len(rows) * 28 + 6)
    for i, (n, (c, t)) in enumerate(rows):
        y = i * 28 + 4
        r_pct = pct(c, t)
        color = OK if r_pct >= 75 else (WARN if r_pct >= 50 else BAD)
        cv.create_text(0, y + 6, text=n[:28], fill=FG, anchor='w', font=('Segoe UI', 9))
        cv.create_rectangle(0, y + 16, w - 88, y + 20, fill='#191919', outline='')
        cv.create_rectangle(0, y + 16, (w - 88) * r_pct / 100, y + 20, fill=color, outline='')
        cv.create_text(w - 4, y + 6, text=f'{r_pct}%  {c}/{t}', fill=DIM, anchor='e', font=('Segoe UI', 9))


# ---------- review / mistakes notebook ----------
class Review(tk.Frame):
    def __init__(s, p, app, ent):
        super().__init__(p, bg=BG)
        s.a, s.e, s.cur = app, ent, None
        lf = tk.Frame(s, bg=BG)
        lf.pack(side='left', fill='y')
        s.lb = tk.Listbox(
            lf, width=32, bg=BG, fg=FG, selectbackground='#222', selectforeground=ACC,
            highlightthickness=0, bd=0, activestyle='none', exportselection=False, font=('Consolas', 10)
        )
        sb = tk.Scrollbar(lf, command=s.lb.yview)
        s.lb.config(yscrollcommand=sb.set)
        s.lb.pack(side='left', fill='y')
        sb.pack(side='left', fill='y')

        rt = tk.Frame(s, bg=BG)
        rt.pack(side='left', fill='both', expand=True, padx=(14, 0))
        s.t = tk.Text(
            rt, wrap='word', bg=BG, fg=FG, bd=0, font=FONT,
            height=14, padx=4, pady=4, state='disabled', highlightthickness=0
        )
        s.t.tag_config('ok', foreground=OK)
        s.t.tag_config('no', foreground=BAD)
        s.t.tag_config('dim', foreground=DIM)
        s.t.tag_config('b', foreground=ACC)
        s.t.pack(fill='both', expand=True)

        hdr = tk.Frame(rt, bg=BG)
        hdr.pack(fill='x')
        lbl(hdr, 'My correction / why I got it wrong', dim=True, size=9).pack(side='left')
        s.saved_lbl = lbl(hdr, '', dim=True, size=9, fg=OK)
        s.saved_lbl.pack(side='right')

        s.n = textbox(rt, 4)
        s.n.pack(fill='x')
        s.n.bind('<FocusOut>', lambda e: s.commit())
        s.n.bind('<Control-s>', lambda e: (s.commit(), 'break'))

        s.fx = tk.BooleanVar()
        tk.Checkbutton(
            rt, text='Understood / corrected', variable=s.fx, command=s.commit,
            bg=BG, fg=FG, selectcolor=BG, activebackground=BG, activeforeground=ACC, bd=0
        ).pack(anchor='w', pady=4)

        for i, x in enumerate(ent):
            q, sel = x['q'], x['sel']
            st = '--' if sel < 0 else ('OK' if sel == q['a'] else 'X ')
            tag_topic = (q.get('topic') or q['subject'])[:16]
            s.lb.insert('end', f"{i + 1:>3} {st:<2} {tag_topic}")
            s.lb.itemconfig(i, fg=DIM if sel < 0 else OK if sel == q['a'] else BAD)
        s.lb.bind('<<ListboxSelect>>', lambda e: s.pick())
        if ent:
            s.lb.selection_set(0)
            s.show(0)
        else:
            lbl(rt, 'Nothing to show.', dim=True).pack(pady=12)

    def commit(s):
        if s.cur is None or not s.winfo_exists():
            return
        q = s.e[s.cur]['q']
        d = s.a.d
        txt = s.n.get('1.0', 'end').strip()
        if txt:
            d['notes'][q['id']] = txt
        else:
            d['notes'].pop(q['id'], None)
        d['fixed'][q['id']] = s.fx.get()
        save(d)
        s.saved_lbl.config(text='Saved')
        s.after(1200, lambda: s.winfo_exists() and s.saved_lbl.config(text=''))

    def pick(s):
        i = s.lb.curselection()
        if i:
            s.commit()
            s.show(i[0])

    def show(s, i):
        s.cur = i
        x = s.e[i]
        q, sel = x['q'], x['sel']
        t = s.t
        t.config(state='normal')
        t.delete('1.0', 'end')
        meta = f"{q['exam']} {q['year']} | {q['subject']}" + (f" | {q['topic']}" if q.get('topic') else '')
        t.insert('end', meta + '\n\n', 'dim')
        t.insert('end', q['q'] + '\n\n', 'b')
        for k, o in enumerate(q['o']):
            tag = 'ok' if k == q['a'] else ('no' if k == sel else '')
            suffix = '  <- correct' if k == q['a'] else ('  <- your answer' if k == sel else '')
            t.insert('end', f"{LETTERS[k]}. {o}{suffix}\n", tag)
        if sel < 0:
            t.insert('end', '\nSkipped\n', 'dim')
        if q.get('e'):
            t.insert('end', '\nExplanation: ' + q['e'] + '\n', 'dim')
        t.config(state='disabled')
        s.n.delete('1.0', 'end')
        s.n.insert('1.0', s.a.d['notes'].get(q['id'], ''))
        s.fx.set(s.a.d['fixed'].get(q['id'], False))


# ---------- application ----------
class App:
    def __init__(s):
        s.r = r = tk.Tk()
        r.title('Prep Studio')
        r.configure(bg=BG)
        r.geometry('1180x820')
        r.minsize(920, 620)

        s.d = load()
        s.current_exam = None
        s.T = None
        s.res = None
        s.rv = None
        s.tick = None
        s.F = dict(sub='', top='', exam='', year='', n=20, min=24, pool='All questions', pos=1.0, neg=0.33)
        s.mf = dict(sub='', fix=False)
        s.qf = dict(search='', only_missing=False)

        st = ttk.Style(r)
        st.theme_use('clam')
        st.configure('TNotebook', background=BG, borderwidth=0)
        st.configure('TNotebook.Tab', background=BG, foreground=DIM, padding=(16, 8), borderwidth=0)
        st.map('TNotebook.Tab', background=[('selected', '#1a1a1a')], foreground=[('selected', ACC)])
        st.configure('TCombobox', fieldbackground=BG, background='#111', foreground=FG, arrowcolor=FG, bordercolor='#333')
        st.map('TCombobox', fieldbackground=[('readonly', BG)], foreground=[('readonly', FG)])
        r.option_add('*TCombobox*Listbox.background', BG)
        r.option_add('*TCombobox*Listbox.foreground', FG)
        r.option_add('*TCombobox*Listbox.selectBackground', '#333')
        st.configure('Treeview', background=BG, fieldbackground=BG, foreground=FG, rowheight=24, borderwidth=0)
        st.map('Treeview', background=[('selected', '#2a2a2a')])
        st.configure('Treeview.Heading', background='#111', foreground=DIM, borderwidth=0)

        s.root_view = tk.Frame(r, bg=BG)
        s.root_view.pack(fill='both', expand=True)
        r.bind('<Key>', s.key)
        s.show_hub()

    # ---------- front dashboard: government exam launcher ----------
    def show_hub(s):
        if s.rv and s.rv.winfo_exists():
            s.rv.commit()
        s.rv = None
        s.current_exam = None
        clear(s.root_view)

        wrap = tk.Frame(s.root_view, bg=BG, padx=24, pady=18)
        wrap.pack(fill='both', expand=True)

        top = tk.Frame(wrap, bg=BG)
        top.pack(fill='x')
        lbl(top, 'Government exam :', size=22, fg=ACC).pack(side='left')
        btn(top, '+ Add exam', s.add_exam).pack(side='right')
        btn(top, 'All questions studio', lambda: s.open_exam('All')).pack(side='right', padx=(0, 8))

        lbl(wrap, 'Choose an exam to open its workspace, or click a subject column to practice subject-wise.', dim=True).pack(anchor='w', pady=(4, 14))

        # Exam selector buttons
        exam_bar = tk.Frame(wrap, bg=BG)
        exam_bar.pack(fill='x', pady=(0, 16))
        exams = list(s.d['exams'].keys())
        for idx, exam_name in enumerate(exams):
            q_cnt = sum(1 for q in s.d['qs'] if q.get('exam') == exam_name)
            b = tk.Button(
                exam_bar, text=f'{exam_name}  ({q_cnt})',
                command=lambda e=exam_name: s.open_exam(e),
                bg=PANEL, fg=ACC, activebackground='#222', activeforeground=ACC,
                relief='flat', bd=0, highlightthickness=1, highlightbackground='#3b3b3b',
                padx=14, pady=8, font=('Segoe UI', 10, 'bold'), cursor='hand2'
            )
            b.grid(row=idx // 5, column=idx % 5, padx=(0, 8), pady=(0, 8), sticky='w')

        # Subject-wise columns per exam
        head(wrap, 'Subject-wise practice columns')
        grid = tk.Frame(wrap, bg=BG)
        grid.pack(fill='both', expand=True)

        cols = 3
        for idx, exam_name in enumerate(exams):
            card = tk.Frame(grid, bg=PANEL, highlightbackground=LINE, highlightthickness=1, padx=12, pady=10)
            card.grid(row=idx // cols, column=idx % cols, padx=6, pady=6, sticky='nsew')
            grid.columnconfigure(idx % cols, weight=1)

            hdr = tk.Frame(card, bg=PANEL)
            hdr.pack(fill='x', pady=(0, 8))
            tk.Label(hdr, text=exam_name, bg=PANEL, fg=ACC, font=('Segoe UI', 12, 'bold')).pack(side='left')
            btn(hdr, 'Open', lambda e=exam_name: s.open_exam(e), primary=True).pack(side='right')

            subjects = list(s.d['exams'].get(exam_name, []))
            for q in s.d['qs']:
                if q.get('exam') == exam_name and q.get('subject') and q['subject'] not in subjects:
                    subjects.append(q['subject'])

            for sub in subjects:
                cnt = sum(1 for q in s.d['qs'] if q.get('exam') == exam_name and q.get('subject') == sub and q.get('a', -1) >= 0)
                row = tk.Frame(card, bg=PANEL)
                row.pack(fill='x', pady=2)
                tk.Button(
                    row, text=f'{sub}  [{cnt}]', anchor='w',
                    command=lambda e=exam_name, sb=sub: s.quick_subject_test(e, sb),
                    bg=BG, fg=FG, activebackground='#1b1b1b', activeforeground=ACC,
                    relief='flat', bd=0, highlightthickness=1, highlightbackground=LINE,
                    padx=8, pady=4, font=('Segoe UI', 9), cursor='hand2'
                ).pack(side='left', fill='x', expand=True)
                tk.Button(
                    row, text='Import',
                    command=lambda e=exam_name, sb=sub: s.open_exam(e, tab=2, subject=sb),
                    bg=BG, fg=DIM, activebackground='#1b1b1b', activeforeground=ACC,
                    relief='flat', bd=0, highlightthickness=1, highlightbackground=LINE,
                    padx=6, pady=4, font=('Segoe UI', 8), cursor='hand2'
                ).pack(side='left', padx=(4, 0))

            tk.Button(
                card, text='+ Add subject',
                command=lambda e=exam_name: s.add_subject(e),
                bg=PANEL, fg=DIM, activebackground='#191919', activeforeground=ACC,
                relief='flat', bd=0, pady=3, font=('Segoe UI', 9), cursor='hand2'
            ).pack(anchor='w', pady=(6, 0))

    def add_exam(s):
        name = simpledialog.askstring('Add exam', 'Enter government exam name (e.g. CAPF, AFCAT, State PSC):', parent=s.r)
        if not name:
            return
        name = name.strip()
        if not name:
            return
        s.d['exams'].setdefault(name, ['General Studies'])
        save(s.d)
        s.show_hub()

    def add_subject(s, exam_name):
        sub = simpledialog.askstring('Add subject', f'Add subject for {exam_name}:', parent=s.r)
        if not sub:
            return
        sub = sub.strip()
        subs = s.d['exams'].setdefault(exam_name, [])
        if sub and sub not in subs:
            subs.append(sub)
            save(s.d)
        s.show_hub()

    def quick_subject_test(s, exam_name, subject):
        s.open_exam(exam_name, tab=1, subject=subject)
        qs = [q for q in s.d['qs'] if q.get('exam') == exam_name and q.get('subject') == subject and q.get('a', -1) >= 0]
        if not qs:
            messagebox.showinfo('Subject test', f'No answered questions in {exam_name} / {subject} yet.\nUse Import to add questions.')
            return
        s.F.update(exam=exam_name, sub=subject, top='', year='')
        s.start_with_qs(qs[:max(1, s.F['n'])])

    # ---------- existing GUI workspace ----------
    def open_exam(s, exam_name, tab=0, subject=''):
        if s.tick:
            s.r.after_cancel(s.tick)
            s.tick = None
        s.current_exam = exam_name
        s.F['exam'] = '' if exam_name == 'All' else exam_name
        s.F['sub'] = subject
        s.F['top'] = ''
        s.res = None
        clear(s.root_view)

        top = tk.Frame(s.root_view, bg=PANEL, padx=14, pady=6)
        top.pack(fill='x')
        btn(top, '← Exams', s.show_hub).pack(side='left')
        title = exam_name + (f'  /  {subject}' if subject else '')
        tk.Label(top, text=f'  {title}', bg=PANEL, fg=ACC, font=('Segoe UI', 12, 'bold')).pack(side='left', padx=8)

        subj_strip = tk.Frame(s.root_view, bg=BG, padx=16, pady=4)
        subj_strip.pack(fill='x')
        lbl(subj_strip, 'Subjects:', dim=True, size=9).pack(side='left', padx=(0, 6))
        subs = ['All'] + (list(s.d['exams'].get(exam_name, [])) if exam_name != 'All' else s.uniq('subject'))
        for sb in subs:
            target = '' if sb == 'All' else sb
            active = s.F['sub'] == target
            tk.Button(
                subj_strip, text=sb,
                command=lambda t=target: s._select_subject_tab(t),
                bg='#222' if active else BG, fg=ACC if active else FG,
                relief='flat', bd=0, highlightthickness=1, highlightbackground=ACC if active else LINE,
                padx=8, pady=2, font=('Segoe UI', 9), cursor='hand2'
            ).pack(side='left', padx=(0, 4))

        s.nb = ttk.Notebook(s.root_view)
        s.nb.pack(fill='both', expand=True)
        s.tabs = {}
        tab_defs = [
            ('dash', 'Dashboard'),
            ('test', 'Test'),
            ('qs', 'Questions'),
            ('mist', 'Mistakes'),
            ('hist', 'History'),
        ]
        for k, label_text in tab_defs:
            frame = tk.Frame(s.nb, bg=BG, padx=16, pady=10)
            frame.pack(fill='both', expand=True)
            s.nb.add(frame, text=label_text)
            s.tabs[k] = frame

        s._tab_keys = [k for k, _ in tab_defs]
        s._refreshing = False
        s.nb.bind('<<NotebookTabChanged>>', lambda e: s.refresh())
        s.nb.select(tab)
        s.r.after_idle(s.refresh)

    def _select_subject_tab(s, target):
        s.F['sub'] = target
        s.F['top'] = ''
        if hasattr(s, 'nb') and s.nb.winfo_exists():
            s.nb.select(1)
        s.refresh()

    def refresh(s):
        if s.current_exam is None or getattr(s, '_refreshing', False):
            return
        if not hasattr(s, 'nb') or not s.nb.winfo_exists():
            return
        s._refreshing = True
        try:
            if s.rv and s.rv.winfo_exists():
                s.rv.commit()
            s.rv = None
            idx = s.nb.index('current')
            key = s._tab_keys[idx]
            getattr(s, 'v_' + key)()
        except Exception as exc:
            frame = s.tabs.get(s._tab_keys[0]) if hasattr(s, '_tab_keys') else s.root_view
            clear(frame)
            lbl(frame, f'View error: {exc}', fg=BAD).pack(anchor='w', pady=12)
        finally:
            s._refreshing = False


    def exam_qs(s):
        if not s.current_exam or s.current_exam == 'All':
            return s.d['qs']
        return [q for q in s.d['qs'] if q.get('exam') == s.current_exam]

    def exam_tests(s):
        if not s.current_exam or s.current_exam == 'All':
            return s.d['tests']
        ids = {q['id'] for q in s.exam_qs()}
        return [t for t in s.d['tests'] if s.current_exam in t.get('name', '') or any(i['id'] in ids for i in t.get('items', []))]

    def stats(s):
        return [i for t in s.exam_tests() for i in t['items']]

    def last(s):
        m = {}
        for t in s.d['tests']:
            for i in t['items']:
                m[i['id']] = i['s']
        return m

    def uniq(s, k, pred=lambda q: True):
        vals = {q[k] for q in s.exam_qs() if q.get(k) and pred(q)}
        if k == 'subject' and s.current_exam in s.d['exams']:
            vals.update(s.d['exams'][s.current_exam])
        return sorted(vals)

    # --- dashboard ---
    def v_dash(s):
        f = s.tabs['dash']
        clear(f)
        tests = s.exam_tests()
        it = s.stats()
        att = [i for i in it if i['s'] >= 0]
        ok = sum(i['s'] == i['a'] for i in att)
        raw_pcts = [pct(t['score'], t['max']) for t in tests if t.get('max')]
        clamped = [max(0, v) for v in raw_pcts]
        avg_raw = round(sum(raw_pcts) / len(raw_pcts), 1) if raw_pcts else None

        row = tk.Frame(f, bg=BG)
        row.pack(fill='x')
        cards = [
            ('Tests', str(len(tests))),
            ('Avg score', f"{sum(clamped) // len(clamped)}% ({avg_raw:+.1f}%)" if clamped else '-'),
            ('Accuracy', f"{pct(ok, len(att))}%"),
            ('Question bank', str(len(s.exam_qs()))),
        ]
        for label_txt, val in cards:
            c = tk.Frame(row, bg=BG, highlightbackground=LINE, highlightthickness=1, padx=14, pady=8)
            c.pack(side='left', expand=True, fill='x', padx=4)
            lbl(c, label_txt, dim=True, size=9).pack(anchor='w')
            lbl(c, val, size=18, fg=ACC).pack(anchor='w')

        head(f, 'Score trend (%) - last 30 tests')
        cv = tk.Canvas(f, height=190, bg=BG, highlightthickness=0)
        cv.pack(fill='x')
        cv.bind('<Configure>', lambda e: draw_line(cv, clamped[-30:]))

        cols = tk.Frame(f, bg=BG)
        cols.pack(fill='both', expand=True)
        for title, key, src in (
            ('Accuracy by subject (weakest first)', 'sub', it),
            ('Weakest topics (3+ attempts)', 'top', [i for i in it if i.get('top')]),
        ):
            c = tk.Frame(cols, bg=BG)
            c.pack(side='left', fill='both', expand=True, padx=(0, 16))
            head(c, title)
            m = {n: v for n, v in acc(src, key).items() if key == 'sub' or v[1] >= 3}
            bcv = tk.Canvas(c, height=60, bg=BG, highlightthickness=0)
            bcv.pack(fill='x', anchor='n')
            bcv.bind('<Configure>', lambda e, cv=bcv, m=m: draw_bars(cv, m))

    # --- test setup / run / result ---
    def pool(s):
        F, last = s.F, s.last()

        def ok(q):
            if q['a'] < 0:
                return False
            if (F['sub'] and q['subject'] != F['sub']) or (F['top'] and q.get('topic') != F['top']) or (F['exam'] and q['exam'] != F['exam']) or (F['year'] and str(q['year']) != str(F['year'])):
                return False
            p = F['pool']
            if p == 'Previously wrong':
                return q['id'] in last and last[q['id']] >= 0 and last[q['id']] != q['a']
            if p == 'Never attempted':
                return q['id'] not in last
            return True

        return [q for q in s.d['qs'] if ok(q)]

    def v_test(s):
        f = s.tabs['test']
        clear(f)
        if s.T and not s.T['done']:
            return s.run()
        if s.res:
            return s.result()

        F = s.F
        head(f, 'New test')
        row = tk.Frame(f, bg=BG)
        row.pack(fill='x')
        s.w = {}
        specs = (
            ('sub', 'Subject', s.uniq('subject')),
            ('top', 'Topic', s.uniq('topic', lambda q: not F['sub'] or q['subject'] == F['sub'])),
            ('exam', 'Exam', sorted({q['exam'] for q in s.d['qs'] if q.get('exam')} | set(s.d['exams'].keys()))),
            ('year', 'Year', sorted({q['year'] for q in s.d['qs'] if q.get('year')})),
            ('pool', 'Pool', ['All questions', 'Previously wrong', 'Never attempted']),
        )
        for k, name, vals in specs:
            fr = field(row, name)
            v = tk.StringVar(value=F[k])
            allv = vals if k == 'pool' else [''] + vals
            c = combo(fr, v, allv, 18 if k != 'year' else 8)
            c.state(['readonly'])
            c.pack()
            c.bind('<<ComboboxSelected>>', lambda e, k=k, v=v: (F.__setitem__(k, v.get()), k == 'sub' and F.__setitem__('top', ''), s.v_test()))

        row = tk.Frame(f, bg=BG)
        row.pack(fill='x', pady=10)
        for k, name in (('n', 'Questions'), ('min', 'Minutes'), ('pos', 'Marks +'), ('neg', 'Negative -')):
            fr = field(row, name)
            sp = tk.Spinbox(
                fr, from_=0, to=500, increment=0.01 if k in ('pos', 'neg') else 1,
                width=7, bg=BG, fg=FG, buttonbackground='#111', insertbackground=ACC,
                bd=0, highlightthickness=1, highlightbackground='#333'
            )
            sp.delete(0, 'end')
            sp.insert(0, str(F[k]))
            sp.pack()
            s.w[k] = sp

        n = len(s.pool())
        lbl(f, f"{n} matching questions" + ('' if n else ' (only answered questions are used)'), dim=True).pack(anchor='w')
        btn(f, 'Start test', s.start, True).pack(anchor='w', pady=10)

    def start(s):
        try:
            for k in ('n', 'min'):
                s.F[k] = int(float(s.w[k].get()))
            for k in ('pos', 'neg'):
                s.F[k] = float(s.w[k].get())
        except ValueError:
            return messagebox.showwarning('Test', 'Check the numbers.')
        qs = s.pool()
        if not qs:
            return messagebox.showinfo('Test', 'No matching questions.')
        random.shuffle(qs)
        s.start_with_qs(qs[:max(1, s.F['n'])])

    def start_with_qs(s, qs):
        s.T = dict(
            l=qs, i=0, s={}, k=set(),
            remaining=s.F['min'] * 60.0, last_tick=time.time(), paused=False,
            o=dict(s.F), t0=time.time(), done=False
        )
        s.v_test()
        s.clock()

    def run(s):
        f, T = s.tabs['test'], s.T
        q = T['l'][T['i']]
        top = tk.Frame(f, bg=BG)
        top.pack(fill='x')
        s.tm = lbl(top, '', size=22, fg=ACC)
        s.tm.pack(side='left')
        lbl(top, f"   Question {T['i'] + 1} / {len(T['l'])}", dim=True).pack(side='left')
        btn(top, 'Submit', s.submit_ask).pack(side='right')
        btn(top, 'Resume' if T['paused'] else 'Pause', s.toggle_pause).pack(side='right', padx=(0, 6))

        wl = max(600, s.r.winfo_width() - 90)
        meta = f"{q['exam']} {q['year']} | {q['subject']}" + (f" | {q['topic']}" if q.get('topic') else '')
        lbl(f, meta, dim=True, size=9).pack(anchor='w', pady=(14, 4))
        tk.Label(f, text=q['q'], bg=BG, fg=ACC, font=('Segoe UI', 12), wraplength=wl, justify='left', anchor='w').pack(anchor='w', pady=(0, 10))

        for i, o in enumerate(q['o']):
            on = T['s'].get(T['i']) == i
            tk.Button(
                f, text=f'{LETTERS[i]}.  {o}', command=lambda i=i: s.pick(i),
                bg='#1c1c1c' if on else BG, fg=ACC if on else FG,
                activebackground='#222', activeforeground=ACC, relief='flat', bd=0,
                highlightthickness=1, highlightbackground=ACC if on else LINE,
                anchor='w', justify='left', wraplength=wl - 30, padx=12, pady=7, font=FONT, cursor='hand2'
            ).pack(fill='x', pady=3)

        nv = tk.Frame(f, bg=BG)
        nv.pack(anchor='w', pady=10)
        for t, c in (
            ('< Prev', lambda: s.go(-1)),
            ('Next >', lambda: s.go(1)),
            ('Clear', s.clear_ans),
            ('Unmark' if T['i'] in T['k'] else 'Mark', s.mark),
        ):
            btn(nv, t, c).pack(side='left', padx=(0, 6))

        pal = tk.Frame(f, bg=BG)
        pal.pack(anchor='w')
        for i in range(len(T['l'])):
            bg_c = '#2a2a2a' if i in T['s'] else BG
            hl_c = ACC if i == T['i'] else (MARK if i in T['k'] else '#333')
            tk.Button(
                pal, text=str(i + 1), width=3, command=lambda i=i: s.jump(i),
                relief='flat', bd=0, font=('Segoe UI', 9), cursor='hand2',
                highlightthickness=1, bg=bg_c, fg=FG, highlightbackground=hl_c
            ).grid(row=i // 20, column=i % 20, padx=2, pady=2)

    def toggle_pause(s):
        T = s.T
        if not T or T['done']:
            return
        now = time.time()
        if not T['paused']:
            T['remaining'] = max(0.0, T['remaining'] - (now - T['last_tick']))
            T['paused'] = True
        else:
            T['last_tick'] = now
            T['paused'] = False
        s.v_test()

    def pick(s, i): s.T['s'][s.T['i']] = i; s.v_test()
    def clear_ans(s): s.T['s'].pop(s.T['i'], None); s.v_test()
    def mark(s): s.T['k'] ^= {s.T['i']}; s.v_test()
    def jump(s, i): s.T['i'] = i; s.v_test()
    def go(s, d): s.T['i'] = min(len(s.T['l']) - 1, max(0, s.T['i'] + d)); s.v_test()

    def key(s, e):
        if s.current_exam is None or not s.T or s.T['done'] or isinstance(e.widget, (tk.Text, tk.Entry, tk.Spinbox, ttk.Combobox)) or s.nb.index('current') != 1:
            return
        k = e.keysym.lower()
        if k in ('a', 'b', 'c', 'd') and 'abcd'.index(k) < len(s.T['l'][s.T['i']]['o']):
            s.pick('abcd'.index(k))
        elif k in ('1', '2', '3', '4') and int(k) - 1 < len(s.T['l'][s.T['i']]['o']):
            s.pick(int(k) - 1)
        elif k == 'right':
            s.go(1)
        elif k == 'left':
            s.go(-1)

    def clock(s):
        T = s.T
        if not T or T['done']:
            return
        now = time.time()
        if not T['paused']:
            T['remaining'] = max(0.0, T['remaining'] - (now - T['last_tick']))
            T['last_tick'] = now
        sec = int(T['remaining'] + 0.999)
        color = BAD if sec <= 30 else (WARN if sec <= 120 else ACC)
        suffix = ' PAUSED' if T['paused'] else ''
        try:
            s.tm.config(text=f'{sec // 60:02d}:{sec % 60:02d}{suffix}', fg=color)
        except tk.TclError:
            pass
        if T['remaining'] <= 0:
            return s.submit()
        s.tick = s.r.after(400, s.clock)

    def submit_ask(s):
        un = len(s.T['l']) - len(s.T['s'])
        if messagebox.askyesno('Submit', f'Submit the test? {un} question(s) unanswered.'):
            s.submit()

    def submit(s):
        T = s.T
        T['done'] = True
        if s.tick:
            s.r.after_cancel(s.tick)
        o, c, w, k, items = T['o'], 0, 0, 0, []
        for i, q in enumerate(T['l']):
            sel = T['s'].get(i, -1)
            k += sel < 0
            c += sel == q['a']
            w += sel >= 0 and sel != q['a']
            items.append(dict(id=q['id'], s=sel, a=q['a'], sub=q['subject'], top=q.get('topic', '')))
        t = dict(
            id=uid(), date=datetime.now().strftime('%d %b %Y %H:%M'),
            name=' | '.join(x for x in (o['exam'] or s.current_exam, o['sub'] or 'All subjects', o['top'], o['year']) if x),
            total=len(items), c=c, w=w, k=k,
            score=round(c * o['pos'] - w * o['neg'], 2),
            max=round(len(items) * o['pos'], 2),
            time=int(time.time() - T['t0']), items=items
        )
        s.d['tests'].append(t)
        save(s.d)
        s.res, s.T = t, None
        s.nb.select(1)
        s.v_test()

    def entries(s, t):
        qm = {q['id']: q for q in s.d['qs']}
        return [dict(q=qm[i['id']], sel=i['s']) for i in t['items'] if i['id'] in qm]

    def result(s, t=None, f=None):
        t = t or s.res
        f = f or s.tabs['test']
        clear(f)
        head(f, t['name'])
        row = tk.Frame(f, bg=BG)
        row.pack(fill='x')
        for a, b in (
            ('Score', f"{t['score']} / {t['max']}"),
            ('Correct', t['c']),
            ('Wrong', t['w']),
            ('Skipped', t['k']),
            ('Time', f"{t['time'] // 60}m {t['time'] % 60}s"),
        ):
            c = tk.Frame(row, bg=BG, highlightbackground=LINE, highlightthickness=1, padx=12, pady=6)
            c.pack(side='left', expand=True, fill='x', padx=3)
            lbl(c, a, dim=True, size=9).pack(anchor='w')
            lbl(c, str(b), size=16, fg=ACC).pack(anchor='w')
        act = tk.Frame(f, bg=BG)
        act.pack(anchor='w', pady=8)
        if f is s.tabs['test']:
            btn(act, 'New test', lambda: (setattr(s, 'res', None), s.v_test()), True).pack(side='left', padx=(0, 6))
            btn(act, 'Open in Mistakes', lambda: s.nb.select(3)).pack(side='left')
        rv = Review(f, s, s.entries(t))
        rv.pack(fill='both', expand=True)
        if f is s.tabs['test']:
            s.rv = rv
        return rv

    # --- questions / import ---
    def v_qs(s):
        f = s.tabs['qs']
        clear(f)
        head(f, 'Import questions')
        row = tk.Frame(f, bg=BG)
        row.pack(fill='x')
        s.iv = {}
        default_exam = '' if s.current_exam == 'All' else (s.current_exam or '')
        for k, name, vals in (
            ('exam', 'Exam', sorted(set(s.d['exams'].keys()) | set(s.uniq('exam')))),
            ('year', 'Year', sorted({q['year'] for q in s.d['qs'] if q.get('year')})),
            ('subject', 'Subject', s.uniq('subject')),
            ('topic', 'Topic (auto if blank)', sorted({q['topic'] for q in s.d['qs'] if q.get('topic')})),
        ):
            fr = field(row, name)
            v = tk.StringVar(value=default_exam if k == 'exam' else (s.F['sub'] if k == 'subject' else ''))
            s.iv[k] = v
            combo(fr, v, vals, 8 if k == 'year' else 20).pack()

        lbl(f, 'Paste questions (or load a .txt / .pdf)', dim=True, size=9).pack(anchor='w', pady=(8, 0))
        s.ib = textbox(f, 8)
        s.ib.pack(fill='x')
        lbl(f, 'Answer key if separate, e.g. 1-B 2-D 3-A ...', dim=True, size=9).pack(anchor='w', pady=(6, 0))
        s.ik = textbox(f, 2)
        s.ik.pack(fill='x')

        row = tk.Frame(f, bg=BG)
        row.pack(anchor='w', pady=8)
        btn(row, 'Load paper...', s.load_file).pack(side='left', padx=(0, 6))
        btn(row, 'Load answer key...', s.load_key).pack(side='left', padx=(0, 6))
        btn(row, 'Add questions', s.do_import, True).pack(side='left', padx=(0, 6))
        btn(row, 'Deduplicate', s.dedup).pack(side='left', padx=(0, 6))
        btn(row, 'Export JSON...', s.export_json).pack(side='left')

        eqs = s.exam_qs()
        missing = sum(q['a'] < 0 for q in eqs)
        head(f, f"Bank ({len(eqs)} questions, {missing} without answers)")
        tv = ttk.Treeview(f, columns=('e', 'y', 's', 'n', 'm'), show='headings', height=6)
        for c, t, w in (('e', 'Exam', 220), ('y', 'Year', 70), ('s', 'Subject', 220), ('n', 'Count', 70), ('m', 'No Ans', 70)):
            tv.heading(c, text=t)
            tv.column(c, width=w)
        g = {}
        for q in eqs:
            key = (q['exam'], str(q['year']), q['subject'])
            cnt, miss = g.get(key, [0, 0])
            g[key] = [cnt + 1, miss + (1 if q['a'] < 0 else 0)]
        for k, (cnt, miss) in sorted(g.items()):
            tv.insert('', 'end', values=(*k, cnt, miss))
        tv.pack(fill='x')
        s.tv = tv
        btn(f, 'Delete selected group', s.del_group).pack(anchor='w', pady=6)

    def load_key(s):
        p = filedialog.askopenfilename(filetypes=[('Answer key', '*.txt *.pdf'), ('All', '*.*')])
        if not p:
            return
        txt = pdf_text(p) if p.lower().endswith('.pdf') else open(p, encoding='utf-8', errors='ignore').read()
        s.ik.delete('1.0', 'end')
        s.ik.insert('1.0', txt)
        messagebox.showinfo('Answer key', f'Found {len(parse_key(txt))} answers.')

    def load_file(s):
        p = filedialog.askopenfilename(filetypes=[('Papers', '*.txt *.pdf'), ('All', '*.*')])
        if not p:
            return
        txt = pdf_text(p) if p.lower().endswith('.pdf') else open(p, encoding='utf-8', errors='ignore').read()
        s.ib.delete('1.0', 'end')
        s.ib.insert('1.0', txt)
        if txt.strip():
            messagebox.showinfo('Loaded', f'Loaded {len(txt)} chars.')

    def do_import(s):
        m = {k: v.get().strip() for k, v in s.iv.items()}
        parsed, warns = parse(s.ib.get('1.0', 'end'), s.ik.get('1.0', 'end'))
        if not parsed:
            t = s.ib.get('1.0', 'end').strip()
            return messagebox.showinfo('Import', 'Text box is empty.' if not t else 'No questions parsed.\n\n' + t[:300])
        exam = m['exam'] or (s.current_exam if s.current_exam != 'All' else 'General')
        sub = m['subject'] or 'General'
        s.d['exams'].setdefault(exam, [])
        if sub not in s.d['exams'][exam]:
            s.d['exams'][exam].append(sub)
        for q in parsed:
            s.d['qs'].append(dict(
                id=uid(), q=q['q'], o=q['o'], a=q['a'], e=q['e'],
                exam=exam, year=m['year'], subject=sub, topic=m['topic'] or infer_topic(q['q'])
            ))
        save(s.d)
        nk = sum(q['a'] < 0 for q in parsed)
        msg = f'Added {len(parsed)} questions.'
        if nk:
            msg += f'\n{nk} have no answer and are skipped in tests.'
        if warns:
            msg += f'\n{len(warns)} OCR warning(s): ' + '; '.join(warns[:3])
        messagebox.showinfo('Import', msg)
        s.v_qs()

    def dedup(s):
        seen, unique, removed = set(), [], 0
        for q in s.d['qs']:
            sig = (q.get('exam'), re.sub(r'\W+', ' ', q['q'].lower()).strip())
            if sig in seen:
                removed += 1
            else:
                seen.add(sig)
                unique.append(q)
        s.d['qs'] = unique
        save(s.d)
        messagebox.showinfo('Deduplicate', f'Removed {removed} duplicate question(s).')
        s.v_qs()

    def export_json(s):
        p = filedialog.asksaveasfilename(defaultextension='.json', filetypes=[('JSON', '*.json')])
        if p:
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(s.d, f, ensure_ascii=False, indent=2)
            messagebox.showinfo('Export', f'Saved backup to {p}')

    def del_group(s):
        sel = s.tv.selection()
        if not sel or not messagebox.askyesno('Delete', 'Delete the selected group of questions?'):
            return
        e, y, sub = (str(x) for x in s.tv.item(sel[0])['values'][:3])
        s.d['qs'] = [q for q in s.d['qs'] if (q['exam'], str(q['year']), q['subject']) != (e, y, sub)]
        save(s.d)
        s.v_qs()

    # --- mistakes / history ---
    def v_mist(s):
        f = s.tabs['mist']
        clear(f)
        last = s.last()
        mf = s.mf
        head(f, 'Mistakes notebook')
        row = tk.Frame(f, bg=BG)
        row.pack(fill='x', pady=(0, 8))
        v = tk.StringVar(value=mf['sub'])
        fr = field(row, 'Subject')
        c = combo(fr, v, [''] + s.uniq('subject'), 22)
        c.state(['readonly'])
        c.pack()
        c.bind('<<ComboboxSelected>>', lambda e: (mf.__setitem__('sub', v.get()), s.v_mist()))
        b = tk.BooleanVar(value=mf['fix'])
        tk.Checkbutton(
            row, text='show corrected', variable=b,
            command=lambda: (mf.__setitem__('fix', b.get()), s.v_mist()),
            bg=BG, fg=FG, selectcolor=BG, activebackground=BG, activeforeground=ACC, bd=0
        ).pack(side='left', pady=(14, 0))

        eq_ids = {q['id'] for q in s.exam_qs()}
        ent = [
            dict(q=q, sel=last[q['id']]) for q in s.d['qs']
            if q['id'] in eq_ids and q['id'] in last and last[q['id']] >= 0 and last[q['id']] != q['a']
            and (not mf['sub'] or q['subject'] == mf['sub'])
            and (mf['fix'] or not s.d['fixed'].get(q['id']))
        ]
        s.rv = Review(f, s, ent)
        s.rv.pack(fill='both', expand=True)

    def v_hist(s):
        f = s.tabs['hist']
        clear(f)
        head(f, 'History')
        tests = s.exam_tests()
        tv = ttk.Treeview(f, columns=('d', 'n', 's', 'a', 't'), show='headings', height=16)
        for c, t, w in (('d', 'Date', 140), ('n', 'Test', 380), ('s', 'Score', 100), ('a', 'Accuracy', 80), ('t', 'Time', 80)):
            tv.heading(c, text=t)
            tv.column(c, width=w)
        for t in reversed(tests):
            tv.insert('', 'end', iid=t['id'], values=(t['date'], t['name'], f"{t['score']}/{t['max']}", f"{pct(t['c'], t['c'] + t['w'])}%", f"{t['time'] // 60}m"))
        tv.pack(fill='both', expand=True)
        row = tk.Frame(f, bg=BG)
        row.pack(anchor='w', pady=8)

        def sel():
            return next((t for t in tests if tv.selection() and t['id'] == tv.selection()[0]), None)

        def rev():
            t = sel()
            if t:
                w = tk.Toplevel(s.r, bg=BG, padx=14, pady=10)
                w.geometry('1000x700')
                w.title(t['name'])
                s.result(t, w)

        def dele():
            t = sel()
            if t and messagebox.askyesno('Delete', 'Delete this test record?'):
                s.d['tests'].remove(t)
                save(s.d)
                s.v_hist()

        btn(row, 'Review selected', rev, True).pack(side='left', padx=(0, 6))
        btn(row, 'Delete selected', dele).pack(side='left')
        tv.bind('<Double-1>', lambda e: rev())


if __name__ == '__main__':
    App().r.mainloop()
