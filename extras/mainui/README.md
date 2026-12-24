# Fast carousel for Open MainUI 1.2.1

`fast-carousel.patch` applies to the 1.2.1 source of
[onionos-mainui-opensource](https://github.com/robcodedev/onionos-mainui-opensource).
It paces each frame from the start of drawing, redraws only the poster band while sliding,
and scales the two moving posters in one pass.

Measured on a Miyoo Mini Plus with music on, median of 16 to 32 moves:

| | Before | After |
|---|---:|---:|
| First visible change | 114 ms | 50 ms |
| Movement finished | 180 ms | 130 ms |

`MainUI` is the built menu (md5 `c21d39a3011c95b5760891b009d4a2bf`). It lives on the card at
`.tmp_update/mainui-test/MainUI`; the original sits beside it as `MainUI.arrakis-original`.
A system update puts the original back: copy `MainUI` there again.
`compile.sh` records the build flags.

Open MainUI is GPL-3.0, so the patch and the built `MainUI` are GPL-3.0 too. The full source is the 1.2.1 tag of the project above plus this patch.
