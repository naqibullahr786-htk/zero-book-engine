ZERO BOOK ENGINE — د Cloudflare AI کڅوړه

د کڅوړې فایلونه:
1) index.html — د GitHub Pages د پخواني index.html بدیل؛ د فصلونو AI لیکلو برخه لري.
2) worker/ — د Cloudflare Worker کوډ او تنظیمات.

مهم:
- د Cloudflare Worker باید د GitHub له لارې د worker فولډر څخه Deploy شي.
- Build/Root directory باید worker وي، نه د repository root.
- د Workers AI binding نوم باید دقیقاً AI وي.
- د AI ماډل کارول د Cloudflare د حساب د استعمالي محدودیتونو تابع دي.
- دا سیستم فصلونه جلا جلا تولیدوي؛ په یوه کلیک کې د ۱۵۰–۲۰۰ مخونو بشپړ او تایید شوی کتاب نه تضمینوي.
- د خپرولو مخکې ټول متنونه او حوالې انساني بیاکتنې ته اړتیا لري.

د موبایل لپاره راتلونکی کار:
الف) د GitHub repository په root کې index.html د دې کڅوړې له index.html سره بدل کړئ.
ب) د repository په root کې د worker په نوم نوی فولډر جوړ کړئ او د worker فولډر دننه فایلونه هماغلته واچوئ.
ج) Cloudflare Workers پروژه د همدې repository سره ونښلوئ او Root directory یې worker وټاکئ؛ Deploy command د package.json له مخې npm run deploy دی.
