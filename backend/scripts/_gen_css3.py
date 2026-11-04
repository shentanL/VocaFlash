# -*- coding: utf-8 -*-
import io
extra = r'''
.coach-ai { min-height: 44px; margin-top: 10px; width: 100%; }
.coach-ai-out { border-color: var(--primary-deep) !important; }
'''
main = io.open(r"scripts\_coach_style.css", encoding="utf-8").read()
io.open(r"scripts\_coach_style.css", "w", encoding="utf-8", newline="\n").write(main.rstrip() + "\n" + extra)
print("css updated")
