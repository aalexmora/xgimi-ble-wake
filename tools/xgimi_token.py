#!/usr/bin/env python3
"""Считает BLE-пакет включения XGIMI по Bluetooth MAC проектора.

    python3 tools/xgimi_token.py 80:9F:9B:00:00:00
"""
import re, sys

if len(sys.argv) != 2:
    sys.exit(__doc__)
mac = re.sub(r'[^0-9A-Fa-f]', '', sys.argv[1])
if len(mac) != 12:
    sys.exit('Нужен MAC из 6 байт, например 80:9F:9B:12:34:56')
rev = [mac[i:i + 2].upper() for i in range(10, -2, -2)]
payload = ['2E'] + rev + ['FF', 'FF', 'FF', '30', '43', '52', '4B', '54', '4D']
print('mac_reversed для ESPHome:  "' + ', '.join('0x' + b for b in rev) + '"')
print('Manufacturer data (с Company ID 0x0046):  46 00 ' + ' '.join(payload))
print('Только полезная нагрузка (для HA-интеграции Xgimi-4-Home-Assistant):  ' + ''.join(payload).lower())
