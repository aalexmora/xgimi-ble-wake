# Встроить включение XGIMI в уже существующее устройство на ESP32

> Инструкция для разработчика или ИИ-агента. Все значения ниже — примеры: подставьте свой MAC и свои сущности.

## Зачем

Если у вас уже есть постоянно включённая плата ESP32 (с Bluetooth LE) недалеко от проектора, отдельная плата из этого репозитория не нужна — функцию включения можно добавить в существующую прошивку. Сначала проверьте, подходит ли устройство (раздел 2).

---

## 1. Как работает включение (проверено на XGIMI H3)

В режиме ожидания проектор **полностью отключает Wi‑Fi** (Wake-on-LAN не работает), но слушает Bluetooth LE. Разбудить его можно **рекламным пакетом BLE с особыми Manufacturer Specific Data**, как это делает родной пульт. Подключение и сопряжение не нужны, достаточно передать рекламу.

### Пакет

Manufacturer data (AD type 0xFF), 18 байт:

```
46 00  2E  M6 M5 M4 M3 M2 M1  FF FF FF  30 43 52 4B 54 4D
└┬──┘  └┬┘ └────────┬───────┘ └───┬──┘  └───────┬───────┘
 │      │           │             │              └─ ASCII "0CRKTM", постоянный суффикс
 │      │           │             └─ постоянные FF FF FF
 │      │           └─ Bluetooth MAC проектора M1:M2:M3:M4:M5:M6 в обратном порядке
 │      └─ постоянный префикс 0x2E
 └─ Company ID 0x0046 (little-endian)
```

Формат взят из проекта [manymuch/Xgimi-4-Home-Assistant](https://github.com/manymuch/Xgimi-4-Home-Assistant) (раздел «Projector Bluetooth MAC address», issue #38). На этом проекторе проверен вживую: просыпается за 5–15 с.

### Последовательность (как в рабочей прошивке C3)

1. Начать рекламу.
2. Повторить 3 раза: 1 с рекламировать manufacturer data с пакетом выше, затем 1 с рекламировать только `46 00` (без полезной нагрузки).
3. Остановить рекламу.

Итого около 6 с. Повторный запуск во время уже идущей последовательности игнорировать.

### Рабочая прошивка C3 (ESPHome, ESP-IDF) для справки

```yaml
esp32_ble:
  id: ble
esp32_ble_server:

script:
  - id: xgimi_wake
    mode: single
    then:
      - lambda: id(ble).advertising_start();
      - repeat:
          count: 3
          then:
            - lambda: |-
                std::vector<uint8_t> data = {0x46, 0x00,
                  0x2E, ${mac_reversed},
                  0xFF, 0xFF, 0xFF, 0x30, 0x43, 0x52, 0x4B, 0x54, 0x4D};
                id(ble).advertising_set_manufacturer_data(data);
            - delay: 1s
            - lambda: |-
                std::vector<uint8_t> data = {0x46, 0x00};
                id(ble).advertising_set_manufacturer_data(data);
            - delay: 1s
      - lambda: esp_ble_gap_stop_advertising();   # в ESPHome 2025.5 нет advertising_stop()

button:
  - platform: template
    name: "Projector Wake"
    icon: mdi:projector
    on_press:
      - script.execute: xgimi_wake
```

Полный файл: [`esphome/xgimi-wake.yaml`](../esphome/xgimi-wake.yaml). Пакет для своего MAC считает `python3 tools/xgimi_token.py <MAC>`.

---

## 2. Проверка, есть ли смысл переноса (сделать первым делом)

Посмотрите в проекте `esp32` и ответьте на вопросы:

| Вопрос | Нужно |
|---|---|
| Какой чип? | С Bluetooth LE: ESP32, ESP32-C3, C6, S3, H2. **ESP32-S2 не подходит** (у него нет Bluetooth) |
| Где стоит плата? | В той же комнате, что и проектор, желательно в пределах 5–8 м без толстых стен. Пульт и проектор связаны по BLE, у ESP мощность примерно такая же |
| Плата всегда включена? | Да: проектор нужно будить, когда он выключен. Если плата питается от того же, что выключается вместе с проектором, перенос не имеет смысла |
| Фреймворк? | ESPHome, Arduino или чистый ESP-IDF. Примеры ниже для всех трёх |
| Уже используется Bluetooth? | `esp32_ble_tracker`, `bluetooth_proxy`, BLE-датчики, NimBLE… Реклама обычно уживается со сканированием, но проверьте, что прокси и датчики после изменения работают |
| Свободная память (flash / RAM) | BLE-стек добавляет примерно 300–500 КБ flash и 30–60 КБ RAM. На плате с 4 МБ flash и OTA проверьте, что прошивка влезает в OTA-раздел |
| Есть ли там тяжёлые задачи на Wi‑Fi (камера, аудиопоток, LVGL)? | Wi‑Fi и BLE делят одно радио. Короткая реклама раз в несколько часов почти не мешает, но включённый BLE-стек немного снижает пропускную способность Wi‑Fi. Если там аудио или камера, это надо проверить |

**Вывод:** если чип с BLE, плата постоянно под питанием, стоит рядом с проектором и память есть, перенос имеет смысл. Иначе C3 лучше оставить: это самый надёжный вариант, а плата стоит копейки.

---

## 3. Реализация

### Вариант A: проект на ESPHome

Добавить блоки `esp32_ble`, `esp32_ble_server`, `script` и `button` из раздела 1. Учтите:

- Если в проекте уже есть `esp32_ble_tracker` / `bluetooth_proxy`, их не убирать: `esp32_ble` у них общий, `id: ble` поставьте на существующий `esp32_ble`, если он уже объявлен.
- В новых версиях ESPHome может быть `id(ble).advertising_stop();`. Если его нет, используйте `esp_ble_gap_stop_advertising();` (только ESP-IDF; для Arduino-фреймворка он тоже доступен через `#include <esp_gap_ble_api.h>`).
- Имя кнопки: чтобы в HA ничего не переделывать, удобно назвать её так же, `"Projector Wake"`. Но entity_id всё равно будет другим, потому что он зависит от имени устройства (см. раздел 4).

### Вариант B: Arduino (NimBLE-Arduino)

```cpp
#include <NimBLEDevice.h>

static const uint8_t XGIMI_WAKE[] = {0x46,0x00, 0x2E, /* MAC задом наперёд: */ 0x00,0x00,0x00,0x00,0x00,0x00,
                                     0xFF,0xFF,0xFF, 0x30,0x43,0x52,0x4B,0x54,0x4D};
static const uint8_t XGIMI_IDLE[] = {0x46,0x00};
static volatile bool wakeBusy = false;

static void setMfg(const uint8_t* d, size_t n) {
  NimBLEAdvertising* adv = NimBLEDevice::getAdvertising();
  NimBLEAdvertisementData ad;
  ad.setFlags(0x06);
  ad.setManufacturerData(std::string((const char*)d, n));
  adv->stop();
  adv->setAdvertisementData(ad);
  adv->start();
}

void xgimiWakeTask(void*) {
  for (int i = 0; i < 3; i++) {
    setMfg(XGIMI_WAKE, sizeof(XGIMI_WAKE)); vTaskDelay(pdMS_TO_TICKS(1000));
    setMfg(XGIMI_IDLE, sizeof(XGIMI_IDLE)); vTaskDelay(pdMS_TO_TICKS(1000));
  }
  NimBLEDevice::getAdvertising()->stop();
  wakeBusy = false;
  vTaskDelete(nullptr);
}

void xgimiWake() {             // вызывать из обработчика MQTT / HTTP / кнопки HA
  if (wakeBusy) return;
  wakeBusy = true;
  xTaskCreate(xgimiWakeTask, "xgimi_wake", 4096, nullptr, 1, nullptr);
}

// в setup(): NimBLEDevice::init("");
```

API `setManufacturerData` отличается между мажорными версиями NimBLE-Arduino (1.x принимает `std::string`, 2.x принимает ещё и `const uint8_t*, size_t`). Сверьтесь с версией в проекте.

### Вариант C: чистый ESP-IDF (Bluedroid)

Через `esp_ble_gap_config_adv_data_raw()` соберите сырой рекламный пакет: `02 01 06` (flags) + `13 FF` + 18 байт полезной нагрузки (длина AD-структуры 0x13 = 19 = 1 байт типа + 18 байт данных). Затем `esp_ble_gap_start_advertising()` с `ADV_TYPE_NONCONN_IND`, интервал 20–40 мс. Ту же схему 3 × (1 с пакет, 1 с только `46 00`) реализуйте таймером или задачей, в конце вызовите `esp_ble_gap_stop_advertising()`.

### Как управлять из Home Assistant

- **ESPHome:** template-кнопка, она появится в HA автоматически.
- **Arduino / ESP-IDF:** через то, что в проекте уже используется для связи с HA (MQTT-кнопка с discovery, REST, ESPHome-совместимый API). Нужна одна команда «wake», которая вызывает `xgimiWake()`.
- Нужно, чтобы HA видел **доступность** устройства (у ESPHome это есть сразу, у MQTT через LWT / `availability_topic`). На неё опирается карточка «Проектор-колонка», где показано, можно ли сейчас включить проектор.

---

## 4. Что поменять в Home Assistant после переноса

Сейчас в HA везде используется `button.xgimi_wake_projector_wake` (кнопка C3). Её упоминают:

- скрипт `script.xgimi_on`: нажимает её до 3 раз и ждёт, пока `media_player.xgimi_adb` станет доступен;
- скрипт `script.xgimi_speaker_button` и карточка «Проектор-колонка» на вкладке Music, если к тому моменту они уже сделаны ([`homeassistant/dashboard-card.yaml`](../homeassistant/dashboard-card.yaml)): показывают статус ESP.

Порядок:
1. Прошить новое устройство и проверить (раздел 5), **не отключая C3**.
2. Заменить в `scripts.yaml` и в карточке дашборда `button.xgimi_wake_projector_wake` на новую сущность. Есть и другой вариант: отключить C3 и в настройках сущностей HA переименовать новую кнопку в `button.xgimi_wake_projector_wake`. Тогда ничего править не нужно.
3. Отключить C3 и удалить её из интеграции ESPHome в HA.


---

## 5. Проверка

1. Выключить проектор (из HA: `script.xgimi_off`, или долгим нажатием питания на пульте) и подождать 30 с: он должен пропасть из сети.
2. Нажать новую кнопку wake. За 5–15 с проектор должен включиться, а `media_player.xgimi_adb` в HA стать доступным.
3. Повторить 3 раза подряд с интервалом пару минут: должно работать стабильно.
4. Проверить, что основная функция устройства из проекта `esp32` не пострадала (Wi‑Fi, датчики, BLE-прокси, если он есть).
5. Проверить, что устройство после этого не перезагружается (uptime растёт) и нет нехватки heap.
6. Только после этого отключать C3.

### Если не включается

- Проверьте MAC: нужен именно **Bluetooth** MAC проектора (на H3 он виден в сервисном меню «Bluetooth и MAC-адрес»; Wi‑Fi MAC отличается на единицу), в обратном порядке байт.
- Проверьте, что Company ID стоит первыми двумя байтами (`46 00`), а не добавлен второй раз библиотекой. Некоторые API принимают только полезную нагрузку и сами подставляют Company ID.
- Сравните пакет с эталонным: в HA можно открыть «Настройки → Bluetooth → Advertisement Monitor» (если у HA есть Bluetooth или BLE-прокси) и посмотреть ключ `70` (0x46).
- Плата далеко: проверьте, поднеся её к проектору.
