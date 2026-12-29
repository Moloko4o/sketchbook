# -*- coding: utf-8 -*-
"""Тестовая спецификация для отладки движка (формат — см. build.py)."""
NAME = "test_tables"
TITLE = "Тест движка таблиц"
PAGE = dict(W=210, H=297, facing=False, margins=dict(top=15, bottom=15, left=20, right=15))
SCALE = 0.35
COLORS = {"Синий заголовок": "#1F3864"}
DEFAULT = dict(font="Arial", size=8)
B = "Синий заголовок"
ELEMENTS = [
    dict(kind="table", gap=0, cols=[25, 20, 20, 30, 20], rows=[10, 6, 6, 6, 6, 8], outer=1.0, inner=0.5, inset=(0.5, 1, 0.5, 1),
         cells=[
             dict(c=0, r=0, cs=2, text=["Температура", "воздуха"], wg="Bold", fill=("Синий заголовок", 10)),
             dict(c=2, r=0, text=["Ветер", "5 узлов"], wg="BoldItalic", color=B),
             dict(c=3, r=0, text=[["Макс. ", ("период", "Bold")], ["Кол-во ", {"t": "перерывов", "ul": True}]], h="L", v="T"),
             dict(c=4, r=0, text="-26°", h="R", v="B", font="Times New Roman", size=9),
             dict(c=0, r=1, text="1", ul=True),
             dict(c=1, r=1, text="50%"),
             dict(c=2, r=1, cs=2, rs=2, text=["Прекратить работы", "кроме аварийных"], e={"t": 0, "l": 0}),
             dict(c=4, r=1, text="20%", color=B),
             dict(c=0, r=2, text="2"), dict(c=1, r=2, text="60%"), dict(c=4, r=2, text="40%"),
             dict(c=0, r=3, text="3"), dict(c=1, r=3, text="80%", e={"b": 1.5}),
             dict(c=2, r=3, cs=3, rs=2, text=["Ступенька: без верхней грани"], e={"t": 0}),
             dict(c=0, r=4, text="4", e={"t": 1.5}), dict(c=1, r=4, text="100%"),
             dict(c=0, r=5, cs=5, text=[[("*ПО", "Bold"), " = пониженные ожидания"]], h="L", size=7, e={"l": 0, "r": 0, "b": 0}),
         ]),
    dict(kind="para", gap=3.5, lines=["Рис. 51."], align="C", font="Times New Roman", size=12, width=115),
    dict(kind="para", gap=2.0, lines=[["Таблица акклиматизации / ре-акклиматизации ", ("Рис. 52.", "Bold")]],
         font="Times New Roman", size=12),
]
