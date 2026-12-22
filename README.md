# Construction CRM

FastAPI, PostgreSQL, SQLModel va Alembic asosidagi CRM. API kodi `backend/app`, migratsiyalar `backend/alembic` ichida. `frontend` hozircha bo'sh.

## Docker orqali ishga tushirish

Docker Desktop/Engine va Compose ishga tushgan bo'lishi kerak.

1. Yangi konfiguratsiya uchun loyiha ildizida `python scripts/init_env.py` bajaring. Mavjud `.env` bo'lsa, bu buyruq uni o'zgartirmaydi: undagi `JWT_SECRET` (kamida 40 belgi) va `POSTGRES_PASSWORD` ni tekshiring, yetishmasa qo'shing. Compose paroli uchun faqat tasodifiy harf va raqam ishlating.
2. `docker compose up -d --build` ni bajaring. PostgreSQL tayyor bo'lgach, Alembic migratsiyasi va API ishga tushadi.
3. Birinchi admin: `docker compose run --rm app python -m app.bootstrap`.

API: http://127.0.0.1:8001; Swagger: http://127.0.0.1:8001/docs. Log: `docker compose logs -f`; to'xtatish: `docker compose down`. Development rejimi: `docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build`. Kod o'zgarishida server qayta yuklanadi. `Makefile` dagi `make up`, `make dev`, `make test` va boshqa buyruqlar ham mavjud.

PostgreSQL ma'lumotlari `postgres_data` volume'ida saqlanadi. `docker compose down -v` uni o'chiradi. Volume yaratilgandan keyin `.env` dagi parolni almashtirish bazadagi parolni avtomatik yangilamaydi. Avvalgi Compose volume'i va parolidan foydalanilsa, shu loyiha nomi bilan volume saqlanadi. Compose mahalliy PostgreSQL bazasiga emas, o'z konteyneridagi bazaga ulanadi.

## Docker'siz

Python 3.11+, uv va PostgreSQL kerak. `.env` dagi `DATABASE_URL` mahalliy bazani ko'rsatishi kerak. Oldin yaratilmagan baza uchun migratsiya egasi rolini yarating va `backend` ichida `uv run python -m app.setup_database` ni bajaring. So'ng loyiha ildizidan:

```sh
cd backend
uv sync --locked
uv run alembic upgrade head
uv run python -m app.bootstrap
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

`uv run python -m app.seed` faqat bo'sh sintetik baza uchun. Takroran seed qilmang. Testlar: `cd backend && uv run pytest`; PostgreSQL integratsiya testi uchun alohida `course_crm_*` nomli disposable bazani yarating, `DATABASE_URL` va `TEST_DATABASE_URL` ga uning bir xil manzilini bering va avval `uv run alembic upgrade head` bajaring. Ilova bazasidan test uchun foydalanmang.

## Migratsiya va release

Avvalgi beshta revision ID o'zgarmagan; mavjud 3-nashr bazasida `alembic upgrade head` ishlaydi. Oldingi nashr bazalarining revision ID'lari boshqa: ularni saqlang va 3-nashr uchun yangi baza yarating; eski bazani `stamp` qilmang.

### `server-deploy` bilan VPS'ga tayyorgarlik

`docker-compose.prod.yml` faqat mavjud API va PostgreSQL uchun tayyorlangan. Ilova faqat VPS localhost'ida ishlaydi; frontend, domen va HTTPS alohida sozlanadi. Compose porti oldindan tanlanmagan: serverdagi bo'sh port `sudo sdp port-suggest` bilan aniqlanib, `sudo sdp env-set SDP_APP_PORT <PORT>` orqali belgilanadi. `docker-compose.yml` mahalliy ish uchun qoladi.

VPS manzili va kirish ma'lumotlari foydalanuvchi tomonidan taqdim etilgach, `$server-deploy` bilan avval SSH host kalitini tasdiqlang va read-only tekshiruvni bajaring. Ruxsat berilgan bootstrap'dan so'ng `sdp` orqali loyiha repozitoriysini va branch'ni ulang; private Git repozitoriy uchun read-only deploy key kerak. VPS'da `sudo sdp config set compose_file docker-compose.prod.yml` belgilang. Yangi bo'sh baza uchun `sudo sdp env-gen POSTGRES_PASSWORD` va `sudo sdp env-gen JWT_SECRET` bilan serverda alohida secretlar yarating; mavjud bazaning parolini qayta yaratishdan oldin uning ma'lumotlarini va parolini saqlang. Lokaldagi `.env`, `SERVER` va `PAROL` serverga yoki ilova konteynerlariga yuborilmaydi.

Brauzer frontendi hali yo'q: production CORS ro'yxati hozir `[]`. Frontend domeni aniq bo'lgach, serverdagi `CORS_ORIGINS` ni HTTPS manzillarining JSON ro'yxati qilib belgilang. Tanlangan port uchun `sudo sdp config set health_urls http://127.0.0.1:<PORT>/ready` sozlang. So'ng `sudo sdp env-status` va `sudo sdp validate` bilan tekshiring; schema o'zgarsa oldin loyiha bazasining zaxirasini oling. Deployda broker migration xizmatini bajaradi va tayyorlikni tekshiradi; rollback database migratsiyasini qaytarmaydi.

`.github/workflows/deploy.yml` testlarni va image build'ni bajaradi. Deploy job faqat `workflow_dispatch` da `deploy` tanlanganda ishlaydi; serverda aynan Git SHA'si `sdp` orqali build qilinadi. CI uchun broker yaratgan cheklangan kalitni va tekshirilgan host kalitlarini GitHub `production` environment'ining `SDP_SSH_KEY`, `SDP_KNOWN_HOSTS`, `SDP_HOST`, `SDP_USER` va kerak bo'lsa `SDP_PORT` secretlariga sozlang. Serverdagi broker, git kirishi va secretlar tayyor bo'lmaguncha bu jobni ishga tushirmang. Hozirgi o'zgarishlar commit qilinmagan: VPS ularga Git orqali kira olishi uchun tayyorgarlikdan keyin kerakli fayllarni commit va push qilish zarur.

`deploy/nginx.conf` mahalliy API uchun boshlang'ich reverse proxy namunasi; internetga ochishdan oldin domen va HTTPS sozlang. `deploy/roles.sql` alohida cheklangan runtime roli uchun ixtiyoriy SQL namunasi. Standart Compose sodda bitta PostgreSQL owner roli bilan ishlaydi; runtime rolini yoqish uchun uni yaratib, login/parolini xavfsiz belgilang va `.env` ichida `APP_DATABASE_URL` ni belgilang. Migratsiyalar owner rolida qoladi.
