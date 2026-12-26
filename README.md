# XGIMI BLE Wake — включение проектора XGIMI из Home Assistant

В режиме ожидания проектор XGIMI **отключает Wi‑Fi**, поэтому по сети его не включить. Зато он слушает Bluetooth: родной пульт будит его коротким BLE-сигналом. Здесь плата ESP32 повторяет этот сигнал по кнопке из Home Assistant.

Проверено на **XGIMI H3** (Android 8, GMUI) и **ESP32-C3 SuperMini**. Проектор включается за 5–15 секунд.

## Что нужно

- Любая плата ESP32 **с Bluetooth** (ESP32, C3, S3, C6; S2 не подходит).
- Home Assistant с дополнением ESPHome (или ESPHome на компьютере).
- Bluetooth MAC проектора. На H3: Настройки → «Свойства системы» → зажать «влево» → сервисное меню → «Bluetooth и MAC-адрес».

## Как поставить

1. **Посчитайте код для своего проектора:**
   ```bash
   python3 tools/xgimi_token.py 80:9F:9B:12:34:56
   ```
   Скопируйте строку `mac_reversed`.

2. **Подготовьте прошивку.** Откройте [`esphome/xgimi-wake.yaml`](esphome/xgimi-wake.yaml), вставьте `mac_reversed` и при необходимости поменяйте `board` под свою плату. Рядом создайте `secrets.yaml` по образцу [`secrets.example.yaml`](esphome/secrets.example.yaml).

3. **Прошейте плату.** В ESPHome: «Install» → по USB. Можно и без ESPHome: собрать `.bin` и залить через [web.esphome.io](https://web.esphome.io) в Chrome.

4. **Подключите Wi‑Fi.** На той же странице web.esphome.io нажмите «Configure Wi‑Fi». Или подключитесь с телефона к сети `XGIMI-Wake Setup` и выберите свою сеть.

5. **Добавьте в Home Assistant.** Плата появится сама (Настройки → Устройства → ESPHome). Ключ шифрования возьмите из `secrets.yaml`. Появится кнопка **Projector Wake**.

6. **Проверьте.** Выключите проектор, подождите 30 секунд и нажмите кнопку. Проектор должен включиться.

Ставьте плату недалеко от проектора, в пределах 5–8 м, и держите её всегда под питанием.

## Дополнительно: проектор как колонка

В папке [`homeassistant/`](homeassistant) лежат готовые скрипты (нужна интеграция «Android Debug Bridge», а для музыки — Music Assistant и Snapclient на проекторе):

| Скрипт | Что делает |
|---|---|
| `xgimi_on` | включает проектор (до 3 попыток) |
| `xgimi_off` | выключает |
| `xgimi_screen_off` / `xgimi_screen_on` | гасит / возвращает экран (звук остаётся) |
| `xgimi_speaker_mode` | режим колонки: включить, запустить Snapclient, погасить экран |
| `xgimi_play_music` | режим колонки + радио в Music Assistant |

Ещё там есть [пример автоматизаций](homeassistant/automations.yaml) «приехал → колонка, уехал → выключить» и [карточка для дашборда](homeassistant/dashboard-card.yaml) со статусом ESP.

Как включить ADB на проекторе и какие команды работают: [`docs/projector-adb.md`](docs/projector-adb.md).

## Если ESP32 уже есть

Функцию можно встроить в уже работающую плату ESP32, чтобы не держать отдельную. Инструкция (подходит и для ИИ-агента): [`docs/integrate-into-existing-esp32.md`](docs/integrate-into-existing-esp32.md).

## Не включается?

- Нужен именно **Bluetooth** MAC проектора, а не Wi‑Fi.
- Поднесите плату ближе к проектору.
- Проверьте, что плата в сети: кнопка в HA не должна быть «Недоступно».

## Спасибо

Формат BLE-пакета взят из проекта [manymuch/Xgimi-4-Home-Assistant](https://github.com/manymuch/Xgimi-4-Home-Assistant).

Лицензия MIT.
