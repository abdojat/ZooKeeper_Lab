# مخبر Apache ZooKeeper — دليل التشغيل

المطلوب: خدمة ZooKeeper مكررة، وزبون يواصل القراءة والكتابة بعد فشل عقدة.
التنفيذ: 3 خدمات Docker Compose على جهاز واحد، وزبون Python باستخدام Kazoo.

## المتطلبات
- Docker Desktop يعمل بوضع Linux containers، أو Docker Engine مع Compose v2.
- Python 3.10 أو أحدث (يفضل 3.11/3.12) مع pip، واتصال بالإنترنت عند أول تشغيل.
- المنافذ المحلية 2181 و2182 و2183 غير مستخدمة.

## Windows (PowerShell)
افتح الطرفية داخل المجلد بعد فك الضغط. شغل Docker Desktop أولاً.

```powershell
docker compose version
python --version
python -m pip install -r requirements.txt
python -u failover_test.py 2>&1 | Tee-Object -FilePath results\failover.log
```

أو شغل `powershell -ExecutionPolicy Bypass -File .\run_lab.ps1`.
إذا كان أمر Python لديك `py` بدل `python`، استبدله في الأوامر اليدوية.

## Linux / WSL / macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
bash run_lab.sh
```

## ماذا يفعل الاختبار الآلي؟
1. تشغيل الخدمات الثلاث وانتظار ظهور قائد وتابعين (أمر srvr).
2. إنشاء عقدة بيانات دائمة فريدة لهذا التشغيل وكتابة 3 قيم وقراءتها.
3. إيقاف القائد مع بقاء التابعين؛ التحقق من نجاح 3 عمليات جديدة وانتخاب قائد آخر.
4. إعادة القائد القديم للخدمة والتحقق من نجاح عملية جديدة.
5. إيقاف تابع، والتحقق من استمرار عمليات الكتابة والقراءة، ثم إعادته.
6. عرض نتيجة ALL TESTS PASSED فقط عند نجاح جميع التحققات (11 عملية متحققة).

البرنامج لا يعيد إنشاء الزبون عند الفشل. قد يحدث انقطاع قصير، ويتابع الزبون باستخدام قائمة عناوين المخدمات. القياس المطبوع هو زمن أول عملية ناجحة **بعد انتهاء أمر الإيقاف** وليس زمن انتخاب القائد كاملاً. إيقاف الخدمات يتم عبر Docker stop لمحاكاة غياب مخدم؛ ليس محاكاة لتعطل جهاز مادي أو شبكة كاملة.

## تجربة يدوية (مفيدة للتصوير)
الطرفية الأولى:
```powershell
docker compose up -d
docker compose ps
python cluster.py
python -u client.py
```
انتظر ظهور WRITE+READ OK. اترك الزبون يعمل وافتح طرفية ثانية في المجلد نفسه:
```powershell
python cluster.py
```
حدد القائد حسب الخرج. المثال الآتي يفترض أن القائد هو zoo2؛ غيّر الاسم وفق الخرج الحقيقي:
```powershell
docker compose stop zoo2
python cluster.py
```
انتظر ثواني إذا كان الانتخاب جارياً، وأعد أمر `python cluster.py` حتى يظهر قائد وتابع. التقط صورة لحالة العنقود وأخرى للزبون وهو يتابع الكتابة والقراءة بعد الإيقاف. ثم:
```powershell
docker compose start zoo2
python cluster.py
```
بعد عودة العقدة، أوقف تابعاً بالطريقة نفسها ثم أعد تشغيله. يمكن إيقاف الزبون بـ Ctrl+C.

لرؤية Znodes من واجهة ZooKeeper CLI بعد عودة العقد الثلاث:
```powershell
docker compose exec zoo1 zkCli.sh -server 127.0.0.1:2181
```
داخل الواجهة:
```
ls /
ls /lab/probes
get /lab/probes/<actual-id>
quit
```
استبدل `<actual-id>` باسم العقدة الحقيقي من نتيجة `ls`.

## ما المطلوب إضافته للتقرير؟
- اسم الطالب والتاريخ.
- لقطة تشغيل الخدمات الثلاث ولقطة القائد والتابعين.
- لقطة الزبون قبل الفشل وأثناء/بعد إيقاف القائد.
- لقطة انتخاب القائد الجديد وعودة العقدة القديمة.
- لقطة اختبار فشل التابع ونجاح الاختبار النهائي.
- القائد الفعلي قبل/بعد، واسم التابع المتوقف، وأزمنة أول عملية ناجحة من السجل.

## إنهاء التجربة
`docker compose down` يزيل الحاويات مع الإبقاء على بيانات الأحجام. لإزالة بيانات هذا المشروع أيضاً فقط، استخدم `docker compose down -v` (يحذف البيانات المحفوظة).

## معالجة المشاكل
- Docker daemon unavailable: شغّل Docker Desktop أو تحقق من خدمة Docker.
- Address already in use: حرر المنافذ الثلاث أو غيّر منافذ المضيف في compose.yaml وcluster.py معاً.
- Quorum not ready: نفّذ `docker compose ps -a` و`docker compose logs --tail=80`.
- لا تشغّل الاختبار الآلي والاختبار اليدوي لتوقف المخدمات في الوقت نفسه.
- الحزمة مختبر محلي وليست إعداداً إنتاجياً: الربط محصور في localhost، ولا توجد مصادقة أو TLS. إذا طلب المدرس خدمة systemd على Linux بدلاً من خدمات Compose، فهذا التنفيذ يحتاج تكييفاً؛ ورقة العمل لم تحدد مدير الخدمات.

المراجع: عرض المحاضرة المرفق Zookeeper 1.pptx؛ ورقة المخبر؛ [Apache ZooKeeper](https://zookeeper.apache.org/doc/current/zookeeperOver.html)، [الصورة الرسمية](https://hub.docker.com/_/zookeeper)، [Kazoo](https://kazoo.readthedocs.io/en/stable/basic_usage.html).
