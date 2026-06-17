# 📞 VoiceCall - Локальная звонилка с SSO

WebRTC-звонилка с интеграцией единого аккаунта (SSO).

## 🚀 Запуск

1. Установи зависимости:
```bash
cd VoiceCall
pip install -r requirements.txt
```

2. Запусти сервер:
```bash
uvicorn server:app --reload --port 8000
```

3. Открой в браузере: `http://localhost:8000`

## ⚙️ Настройка SSO

1. Зарегистрируй приложение в SSO (`http://localhost:8002/docs` -> `/admin/clients`):
```json
{
  "id": "voicecall_app",
  "name": "VoiceCall",
  "website_url": "http://localhost:8000",
  "redirect_url": "http://localhost:8000/callback",
  "icon_url": "http://localhost:8000/icon.png"
}
```
2. Скопируй `CLIENT_SECRET` и вставь его в `index.html` в переменную `CLIENT_SECRET` (для локальной разработки).
3. Убедись, что выдал scopes: `profile`, `contacts`, `call_history`.

## 🛠 Архитектура

- **Frontend**: HTML + JS (WebRTC для P2P голоса, WebSocket для сигнализации).
- **Backend**: FastAPI (проксирует SSO запросы, защищает `CLIENT_SECRET`, раздает статику, управляет WebRTC комнатами).
