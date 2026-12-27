from mktex import *
def tocpages(PG):
    o='\\setcounter{page}{3}{\\centering\\fs{14}{15}\\bfseries СОДЕРЖАНИЕ\\par}\\BL\n'
    o+='\\fs{11.5}{13.5}'
    for l,s,p in TOC:
        o+=('\\par\\vspace{7bp}' if l==0 else '')+'\\TE{%d}{%s}{%s}{%d}\n'%(14 if l==2 else 0,esc(s),pg(PG,s),1 if l in(0,1) else 0)+('\\nopagebreak\n' if l<2 else '')
    return o+'\\normalsize\n'
if __name__=='__main__':
    PG=json.load(open('pages.json')) if os.path.exists('pages.json') else {}
    open('full.tex','w').write(PRE+tocpages(PG)+body(263,99999)+'\\end{document}')
