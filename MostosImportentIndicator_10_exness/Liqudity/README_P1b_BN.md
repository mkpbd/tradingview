# LQ v3.8.6 — Exness Terminal (Indie) · P1b

`LQ_v3.8.6_EXNESS_P1b.py` = `_9_ex_tirminal/Liqudity/EXNESS_Indie/LQ_v3.8.6_EXNESS_P1.py` + শুধু dashboard position fix। Engine / signal / drawing আর কিছু বদলায়নি।

## কী ঠিক হলো
- Exness table-কে সবসময় তার **উপরের-বাম কোণা** দিয়ে বসায় — `va.BOTTOM` মানে না। আগে "Bottom right / Bottom left" নিলে dashboard chart-এর নিচে বাইরে চলে যেত (শুধু প্রথম row দেখা যেত)।
- এখন সব position উপরের-বাম কোণা দিয়ে হিসাব হয়: Bottom = `0.97 − Dashboard height estimate`।
- নতুন setting **Dashboard height estimate** (default 0.50, ~16 row)। নিচের row কাটা গেলে বাড়ান; Compact dashboard চালু থাকলে কমাতে পারেন।
- Default position আগের মতোই **Top right**।

## কিভাবে লাগাবেন
Exness editor-এ পুরনো LQ indicator-এর সব লেখা মুছে এই ফাইল paste → Save। Line 2-এ `BUILD LQ-v3.8.6-EXNESS-P1b` দেখবেন।

পরীক্ষা: Python syntax + pyflakes (আগের দুটো unused-import warning ছাড়া নতুন কিছু নেই)। Exness-এ এখনো চালানো হয়নি।
