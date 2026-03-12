# PosClientMonitor

POS (Point of Sale) müştəri ekranı monitorinq sistemi. 1C sistemindən gələn məlumatları real-vaxt rejimində müştəri ekranında göstərir.

## Arxitektura

```
1C  ──POST JSON──▶  pos_server.py  ──GET AJAX──▶  Chrome (Kiosk)
```

## Fayllar

| Fayl | Təsvir |
|------|--------|
| `pos_server.py` | HTTP API server (Python) |
| `index.html` | Müştəri ekranı UI |
| `START.bat` | Serveri başlatmaq üçün |
| `launch.vbs` | Gizli rejimdə başlatma |
| `cleanup.vbs` | Təmizləmə skripti |
| `1C_MODULE.txt` | 1C inteqrasiya modulu |

## API

| Endpoint | Method | Təsvir |
|----------|--------|--------|
| `/api/update` | POST | Ekranı yenilə (JSON body) |
| `/api/clear` | POST | Ekranı təmizlə |
| `/api/ping` | GET | Health check |
| `/api/shutdown` | POST | Server və Chrome-u bağla |
| `/data.json` | GET | Browser polling |

## Quraşdırma

1. Faylları `C:\POS\` qovluğuna kopyalayın
2. Python 3.x quraşdırın
3. `START.bat` ilə başladın və ya 1C-dən `ЗапуститьМонитор()` çağırın

## İstifadə

```bash
# Sadə başlatma
python pos_server.py --chrome --port=7700

# Manual monitor seçimi
python pos_server.py --chrome --monitor=1920
```

## Port

Default: `7700`
