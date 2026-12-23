import difflib, pathlib, re, subprocess, tempfile

# ---------- extract what changed ----------
def changed_lines(orig_text, mut_text):
    a, b = orig_text.splitlines(), mut_text.splitlines()
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != 'equal':
            out.append((' '.join(a[i1:i2]).strip(), ' '.join(b[j1:j2]).strip()))
    return out

# ---------- D1: Trivial Compiler Equivalence ----------
def _type_name(text):
    """Name of the first public type in the file (javac wants the file to be called <Name>.java)."""
    m = re.search(r'public\s+(?:(?:abstract|final)\s+)*(?:class|interface|enum)\s+(\w+)', text)
    if not m:
        m = re.search(r'(?:class|interface|enum)\s+(\w+)', text)
    return m.group(1) if m else None

def _compile(src, out):
    """Compile with -g:none. The file is copied to <TypeName>.java first, so mutants saved
    under other names (e.g. Calc_m01.java) still compile. Returns (ok, first error line)."""
    src = pathlib.Path(src)
    out.mkdir(parents=True, exist_ok=True)
    text = src.read_text(errors='ignore')
    work = out.parent / (out.name + '_src')
    work.mkdir(parents=True, exist_ok=True)
    f = work / ((_type_name(text) or src.stem) + '.java')
    f.write_text(text)
    r = subprocess.run(['javac', '-g:none', '-d', str(out), str(f)],
                       capture_output=True, text=True, timeout=60)
    err = next((l for l in r.stderr.splitlines() if 'error:' in l), '')
    return r.returncode == 0, err

def _class_bytes(d):
    return {p.relative_to(d).as_posix(): p.read_bytes() for p in sorted(d.rglob('*.class'))}

def tce(orig_src, mut_src):
    """Returns (verdict, error). verdict: EQUIVALENT, DIFFERENT or ERROR."""
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        try:
            ok1, e1 = _compile(orig_src, t / 'o')
            ok2, e2 = _compile(mut_src, t / 'm')
        except subprocess.TimeoutExpired:
            return 'ERROR', 'timeout'
        if not (ok1 and ok2):
            return 'ERROR', ('original: ' + e1) if not ok1 else ('mutant: ' + e2)
        same = _class_bytes(t / 'o') == _class_bytes(t / 'm')
        return ('EQUIVALENT' if same else 'DIFFERENT'), ''

def categorize(err):
    """Group javac error messages into a few reasons."""
    e = err.lower()
    if not e:
        return ''
    if 'timeout' in e:
        return 'timeout'
    if 'should be declared in a file named' in e:
        return 'file name differs from class name'
    if 'cannot find symbol' in e:
        return 'missing symbol or import'
    if 'does not exist' in e:
        return 'missing package'
    if 'incompatible types' in e:
        return 'incompatible types'
    return 'other'

# ---------- D2: pattern rules (integers only) ----------
_COMM = re.compile(r'(return\s+)?(\w+)\s*(\+|\*|==|!=|&&|\|\|)\s*(\w+)\s*;?')

def _comm(s):
    # whole-line commutative swap: a+b == b+a. ASSUMES numeric types (breaks for String +)
    m = _COMM.fullmatch(s.strip())
    if not m:
        return s
    if m.group(2).isdigit() or m.group(4).isdigit():
        return s                             # numbers are handled by the identity and folding rules
    a, b = sorted([m.group(2), m.group(4)])
    return (m.group(1) or '') + a + m.group(3) + b + ';'

_FOLD = re.compile(r'(?<![\w.)\]*/\-])(\d+)([+\-*])(\d+)(?![\w.(\[*/])')

def _fold(s):
    # constant folding, conservative: 2+3 -> 5
    while True:
        m = _FOLD.search(s)
        if not m:
            return s
        a, op, b = int(m.group(1)), m.group(2), int(m.group(3))
        v = a + b if op == '+' else a - b if op == '-' else a * b
        s = s[:m.start()] + str(v) + s[m.end():]

def normalize(line):
    s = re.sub(r'//.*$', '', line).strip()
    s = _comm(s)
    s = re.sub(r'\breturn\s+', 'return@', s)
    s = re.sub(r'\s+', '', s)
    s = _fold(s)
    for _ in range(3):                       # identity elements: x*1, x/1, x+0, x-0
        s = re.sub(r'\*1(?![\w.])', '', s)
        s = re.sub(r'/1(?![\w.])', '', s)
        s = re.sub(r'\+0(?![\w.])', '', s)
        s = re.sub(r'-0(?![\w.])', '', s)
    s = s.replace('+-', '-')                 # a + -b  ==  a - b
    s = re.sub(r'(\w+)>=(\d+)', lambda m: m.group(1) + '>' + str(int(m.group(2)) - 1), s)   # x>=1 == x>0 (ints)
    s = re.sub(r'(\w+)<=(\d+)', lambda m: m.group(1) + '<' + str(int(m.group(2)) + 1), s)   # x<=1 == x<2 (ints)
    return s

def rules(orig_text, mut_text):
    pairs = changed_lines(orig_text, mut_text)
    if not pairs:
        return 'EQUIVALENT'                  # no textual change at all
    for o, m in pairs:
        if normalize(o) != normalize(m):
            return 'NOT_DETECTED'
    return 'EQUIVALENT'
