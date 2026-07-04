import markdown
from bs4 import BeautifulSoup, NavigableString, Tag
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def shade_cell(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:fill'), color)
    shd.set(qn('w:val'), 'clear')
    tcPr.append(shd)

class B:
    def __init__(self, d): self.d = d
    def R(self, p, t, s=11, b=False, i=False, f='Arial', c=None):
        r=p.add_run(t); r.font.size=Pt(s); r.bold=b; r.italic=i; r.font.name=f
        if c: r.font.color.rgb=RGBColor(*c)
        return r
    def H1(self,t): p=self.d.add_paragraph(); p.alignment=1; self.R(p,t,22,True,c=(0x1A,0x1A,0x5E))
    def H2(self,t): p=self.d.add_paragraph(); self.R(p,t,16,True,c=(0x1A,0x1A,0x5E))
    def H3(self,t): p=self.d.add_paragraph(); self.R(p,t,13,True,c=(0x33,0x33,0x77))
    def P(self,t=''): p=self.d.add_paragraph(); self.R(p,t,11) if t else None; return p
    def C(self,t): p=self.d.add_paragraph(); self.R(p,t,9,f='Consolas'); pPr=p._element.get_or_add_pPr(); shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),'F0F0F0'); shd.set(qn('w:val'),'clear'); pPr.append(shd)
    def Q(self,t): p=self.d.add_paragraph(); self.R(p,t,10,True,c=(0x66,0x66,0x66)); p.paragraph_format.left_indent=Cm(1.5)
    def HR(self): p=self.d.add_paragraph(); p.alignment=1; self.R(p,'─'*50,10,c=(0xCC,0xCC,0xCC))
    def L(self,t): p=self.d.add_paragraph(); self.R(p,t,11); p.paragraph_format.left_indent=Cm(1.0)
    def CB(self,t,x=False): p=self.d.add_paragraph(); self.R(p,('[x] ' if x else '[ ] ')+t,11); p.paragraph_format.left_indent=Cm(1.0)
    def T(self,rows):
        if not rows: return
        nc=max(len(r) for r in rows); t=self.d.add_table(rows=len(rows),cols=nc,style='Table Grid')
        for ri,row in enumerate(rows):
            for ci,txt in enumerate(row):
                if ci<nc:
                    c=t.cell(ri,ci); c.text=''; r=c.paragraphs[0].add_run(str(txt).strip()); r.font.size=Pt(9)
                    if ri==0: r.bold=True; shade_cell(c,'E8E8E8')
        self.d.add_paragraph('')
    def RP(self,el):
        p=self.d.add_paragraph(); self._RC(p,el); return p
    def _RC(self,p,el):
        for ch in el.children:
            if isinstance(ch,NavigableString):
                t=str(ch)
                if t.strip(): self.R(p,t,11)
            elif isinstance(ch,Tag):
                n=ch.name.lower(); t=ch.get_text()
                if not t.strip(): continue
                if n in('strong','b'): self.R(p,t,11,True)
                elif n in('em','i'): self.R(p,t,11,True)
                elif n=='code': self.R(p,t,10,f='Consolas',c=(0xC0,0x25,0x2E))
                elif n=='a': self.R(p,t,11,c=(0x1A,0x56,0xDB))
                else: self._RC(p,ch)
    def M(self,el):
        if isinstance(el,NavigableString):
            t=str(el).strip()
            if t: self.P(t)
            return
        if not isinstance(el,Tag): return
        n=el.name.lower(); t=el.get_text(strip=True)
        if n=='h1': self.H1(t)
        elif n=='h2': self.H2(t)
        elif n in('h3','h4'): self.H3(t)
        elif n=='p':
            if el.find(['strong','code','em','a']): self.RP(el)
            elif t: self.P(t)
        elif n=='pre':
            for l in el.get_text().split('\n'): self.C(l.rstrip())
        elif n=='blockquote':
            if t: self.Q(t)
        elif n=='hr': self.HR()
        elif n in('ul','ol'):
            io=(n=='ol'); ix=1
            for li in el.find_all('li',recursive=False):
                tt=li.get_text(strip=True)
                if tt:
                    if tt.startswith('[ ] ') or tt.startswith('[x] '): self.CB(tt[4:],tt.startswith('[x]'))
                    else: self.L(f"{ix}. {tt}" if io else f"• {tt}")
                    if io: ix+=1
        elif n=='table':
            rs=[]
            for tr in el.find_all('tr'): rs.append([td.get_text(strip=True) for td in tr.find_all(['td','th'])])
            self.T(rs)

def gen(md_path, docx_path):
    with open(md_path,'r',encoding='utf-8') as f:
        html=markdown.markdown(f.read(),extensions=['tables','fenced_code','sane_lists'])
    soup=BeautifulSoup(html,'html.parser')
    doc=Document()
    s=doc.sections[0]
    for a in ['page_width','page_height']: setattr(s,a,Cm(21.0 if 'width' in a else 29.7))
    s.left_margin=s.right_margin=s.top_margin=s.bottom_margin=Cm(2.0)
    b=B(doc)
    for c in soup.children:
        if isinstance(c,Tag) or (isinstance(c,NavigableString) and str(c).strip()): b.M(c)
    doc.save(docx_path)
    print("OK:",docx_path)

if __name__=='__main__':
    gen(r'd:\wyuxzh2025\徐志浩\暑期项目开发\环境监测仪-完整操作手册.md',
        r'd:\wyuxzh2025\徐志浩\暑期项目开发\环境监测仪-完整操作手册.docx')
