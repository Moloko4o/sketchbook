from mktex import *
def tocpages(PG):
    o='\\setcounter{page}{3}{\\centering\\fs{14}{15}\\bfseries ОГЛАВЛЕНИЕ\\par}\\BL\n'
    o+='\\fs{11}{13}'
    for l,s,p in TOC:
        o+=('\\par\\vspace{3bp}' if l==0 else '')+'\\TE{%d}{%s}{%s}{%d}\n'%(17 if l==2 else 0,esc(s).replace('§~','§\\kern2.6bp '),pg(PG,s),0 if l==2 else 1)+('\\nopagebreak\n' if l<2 else '')
    return o+'\\normalsize\n'
if __name__=='__main__':
    PG=json.load(open('pages.json')) if os.path.exists('pages.json') else {}
    open('full.tex','w').write(PRE+tocpages(PG)+body(263,99999)+'\\clearpage\\typeout{ITOGO:\\the\\numexpr\\value{page}-1}\\end{document}')
