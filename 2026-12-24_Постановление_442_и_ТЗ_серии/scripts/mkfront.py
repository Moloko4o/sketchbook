import sys; from front_data import *; from mktex import PRE,esc
N=int(sys.argv[1])
P=PRE.rsplit(r'\hbadness10000',1)[0].replace(r'\pagestyle{fancy}\fancyhf{}\renewcommand\headrulewidth{0.75bp}',r'\pagestyle{empty}').split(r'\newcommand\hd')[0]
P+=r'''\usepackage[absolute]{textpos}\setlength\TPHorizModule{1bp}\setlength\TPVertModule{1bp}\textblockorigin{0bp}{0bp}\usepackage{xcolor}
\newfontfamily\HV{LiberationSans-Bold.ttf}[Path=fonts/]\newfontfamily\TN{LiberationSerif-Regular.ttf}[Path=fonts/]\newfontfamily\TB{LiberationSerif-Bold.ttf}[Path=fonts/]\newfontfamily\AI{LiberationSans-Italic.ttf}[Path=fonts/]
\topskip0pt\begin{document}
'''
b=lambda x,y,w,t:r'\begin{textblock}{%s}(%s,%s)\noindent %s\end{textblock}'%(w,x,y,t)+'\n'
s=P+r'\null '
s+=b(51,51.7,317.5,r'\PZ{%s}'%HDR)+b(81.4,68.8,256.7,r'\rlap{\rule{256.7bp}{.5bp}}\raisebox{-1.8bp}{\rule{256.7bp}{.5bp}}')
s+=b(51,168,317.5,r'{\fH\sz{14}{18}\cc %s\par\vskip12bp %s\par}'%tuple(map(esc,TITLE)))
s+=b(187,455,45.5,r'\includegraphics[width=45.5bp,height=42.5bp]{logo.jpg}')
s+=b(51,503,317.5,r'{\cc\sz{10}{14.5}Москва\par ЦЕНТРМАГ\par 2027\par}')
s+=r'\newpage\null '
s+=b(51,53.5,120,r'{\sz{10.7}{11.19}\parindent0pt %s\par %s\par\hskip24bp %s\par}'%(UDK,BBK,SIGN))
s+=b(120.6,89.7,174.6,r'\begingroup\fboxsep0pt\fboxrule.25bp\fbox{\hbox to174.1bp{\vrule width0pt height76.9bp\hfil}}\endgroup')
s+=b(203.1,90.4,84.5,r'\includegraphics[width=84.5bp,height=19.6bp]{cm.png}')
s+=b(132,96,80,r'{\HV\sz{8.3}{9}РЕАЛИЗАЦИЯ}')+b(204.4,111.5,113,r'{\HV\sz{9}{10}www.centrmag.ru}')
s+=b(122.9,124,170,r'{\TN\sz{6}{7}\parindent0pt Информация для авторов, актуальный прайс-лист и подробное описание продукции издательства на официальном сайте\par}')
s+=b(123.5,144,50,r'{\AI\sz{6}{7}Отдел продаж:}')+b(174.6,142,110,r'{\TN\sz{9}{10}info@centrmag.ru}')+b(174.6,152.6,110,r'{\TN\sz{6}{6.5}(495) 374-67-62}')
s+=b(174.6,158.8,110,r'{\TN\sz{6}{6.5}(800) 707-21-74}')
s+=b(51,183,317.5,r'{\fI\sz{10.7}{11.19}\cc Текст подготовлен с использованием профессиональных\par юридических систем «Консультант Плюс» и «Гарант»\par и сверен с официальным источником\par}')
s+=b(51,227.6,317.5,r'\hskip14.17bp\BN{%s}\vskip12.6bp\BN{%s}\vskip12.6bp{\sz{10.7}{12.6}\setlength\parindent{14.17bp}\indent %s\par}\vskip12.6bp\RI{%s\par %s}'%tuple(map(esc,(ANN(N),ISBN,ANN2,UDK,BBK))))
s+=b(51,521,317.5,r'\hbox to317.4bp{\fB\sz{10}{11}%s\hfil\sz{10}{11}\setmainfont{KC-Regular.ttf}[Path=fonts/,FakeStretch=0.95]\rmfamily ©~Верстка, дизайн «ЦЕНТРМАГ», 2027}'%esc(ISBN))
s+=r'\newpage\null '+b(51,480,317.5,r'{\sz{8}{8}\cc Формат 60x84 \raisebox{2.5bp}{\sz{4.8}{5}1/16} – Гарнитура «Cambria».\par Печать цифровая, по требованию.\par Отпечатано в интернет-типографии «ЦЕНТРМАГ»\par г. Москва, Пятницкое ш., д. 7 корп. 1,\par тел.: (495) 759-22-01, 754-33-32\par www.centrmag.ru, info@centrmag.ru\par}')
open('tex/front.tex','w').write(s+r'\end{document}')
