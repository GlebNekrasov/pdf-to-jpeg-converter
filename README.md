# PDF → JPEG (PDFium)

Конвертация PDF в JPEG через **pypdfium2** (PDFium, как CloudConvert `engine: pdfium`).

По умолчанию: `pixel_density=300`, `quality=90`.

## Установка

```powershell
cd c:\Users\gnekr\projects\pdf-to-jpeg-converter
py -3.14 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

## CLI

```powershell
python cli.py C:\path\to\file.pdf -o output
```

## API

```powershell
# без API_KEY в .env — /convert без авторизации (только локально)
uvicorn app:app --host 127.0.0.1 --port 8000

# с ключом (как на сервере)
# в .env: API_KEY=your-secret
uvicorn app:app --host 0.0.0.0 --port 8000
```

Документация: http://127.0.0.1:8000/docs

| Метод | Путь | Auth |
|-------|------|------|
| GET | `/health` | нет |
| GET | `/` | нет |
| POST | `/convert` | `X-API-Key` если задан `API_KEY` |

**POST /convert**

- Body: `multipart/form-data`, поле **`file`** (PDF)
- Query: `pixel_density` (300), `quality` (90), `as_zip` (false)
- 1 страница → `image/jpeg`
- 2+ страниц (или `as_zip=true`) → `application/zip`

Заголовки ответа: `X-Page-Count`, `X-Filename`, `X-Pixel-Density`, `X-Jpeg-Quality`.

### curl

```powershell
curl -X POST "http://127.0.0.1:8000/convert?pixel_density=300&quality=90" `
  -H "X-API-Key: your-secret" `
  -F "file=@C:\Users\gnekr\Downloads\rasp.pdf" `
  -o result.jpg
```

### n8n (HTTP Request)

1. **Method:** POST  
2. **URL:** `http://127.0.0.1:8000/convert?pixel_density=300&quality=90`  
   (на сервере — свой host; если n8n в Docker — не `127.0.0.1`, а IP хоста / имя сервиса)
3. **Authentication:** Generic Credential Type → Header Auth  
   - Name: `X-API-Key`  
   - Value: значение из `.env` `API_KEY`
4. **Body:** Form-Data Multipart  
   - Parameter type: **n8n Binary File** (или File)  
   - Name: `file`  
   - Input: binary из предыдущей ноды (PDF)
5. **Response:** Binary data → дальше как с CloudConvert

`GET /health` — для проверки, без ключа.

## Переменные окружения

| Переменная | По умолчанию | Описание |
|------------|--------------|----------|
| `API_KEY` | — | Ключ для `/convert`; если пусто — без auth |
| `MAX_UPLOAD_MB` | 50 | Лимит размера PDF |
| `HOST` / `PORT` | 0.0.0.0 / 8000 | Для скрипта запуска (Docker позже) |

Docker — следующий этап.
