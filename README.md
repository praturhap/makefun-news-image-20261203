# THE WORLD IN ONE DAY — Thursday, 3 December 2026

[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/praturhap/makefun-news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard)
[![reward](https://make.fun/badge/news-image-20261203/praturhap/makefun-news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203)

Entry for the make.fun bounty "Sum up 3 December's world news in one image".

`main.py` draws a newspaper front page procedurally (pure Python standard
library, no network, deterministic): an embedded 5x7 bitmap font, drawing
primitives, and a hand-written PNG encoder (`zlib` + `struct`). It writes
`entry.png` (1024x1024) to `$MAKEFUN_OUTPUT_DIR` (default `/output`).

Stories: Russian drones hit Kyiv and damage the German embassy (lead); Kim
Jong Un meets Xi in Beijing; EU boards a suspected Russian "shadow fleet"
tanker; Pentagon confirms China's orbital weapon test; 122 bodies found at a
Cape Town funeral home; El Salvador's mass gang trial; tributes for Warren
Buffett and Sir Michael Caine. Each story carries its true event date.

```
MAKEFUN_OUTPUT_DIR=output python3 main.py
```
