# Дамп прошивки Xiaomi garnet (POCO F7 / Redmi Turbo 4?)

**Источник:** https://cdnorg.d.miui.com/OS3.0.302.0.WNRINXM/garnet_in_global_images_OS3.0.302.0.WNRINXM_20261028.0000.00_16.0_in_f2920e0e91.tgz


> **В репозитории:** только метаданные и инструменты разбора.
> Образы (`super.img`, `vendor.img`, `mi_ext.img`, ~9.4 ГБ) **не выгружены** —
> GitHub ограничивает файлы 100 МБ. Они остались локально в дампе;
> `super.img` можно получить по ссылке-источнику выше и проверить
> `verify_super_crc.py`.

## Метаданные

| Поле | Значение |
|---|---|
| device | garnet |
| build_number | OS3.0.302.0.WNRINXM |
| mi_os_build_version | OS3.0.302.0.WNRINXM |
| userdata_version | 20261028.0000.00 |
| custom_bulid_number | garnet.in.1.1.0172 |
| anti_version | 1 |

## Файлы

| Файл | Размер | MD5 |
|---|---|---|
| `super.img` | 7 425 324 796 (sparse, 9.00 GiB raw) | `0a02475b2264756b045093134085b1ab` |
| `vendor.img` | 1 415 864 320 | `5c3043f3df59646ae84c946adb08a3fa` |
| `mi_ext.img` | 611 557 376 | `fd85cb0e961c029a4682e9d8d016edfc` |
| `super_metadata.json` | 3 048 | — LP-метаданные super (JSON) |

## Проверка целостности

- `super.img` прошёл официальную проверку CRC32 по всем 10 частям из
  `images/sparsecrclist.txt` производителя — **PASS** (скрипт:
  `verify_super_crc.py`, порт `flash_gen_crc_list.py`).
- `vendor.img` / `mi_ext.img` извлечены из `super.img` по LP-метаданным;
  файловые системы **EROFS** (magic `0xE0F5E1E2`), корневые каталоги
  распарсены и валидны (`build.prop`, `app/`, `bin/`, `etc/`, `lib64/` …).

## super.img — состав (LP-разделы, слот A)

| Раздел | Размер |
|---|---|
| odm_a | 30.5 MiB |
| product_a | 3461.3 MiB |
| system_a | 871.4 MiB |
| system_ext_a | 800.4 MiB |
| vendor_a | 1350.3 MiB |
| vendor_dlkm_a | 33.4 MiB |
| mi_ext_a | 583.2 MiB |

Слот B пуст (A/B-разметка, активен слот A). Группы:
`qti_dynamic_partitions_a` / `_b`. Блок-устройство LP: `super`,
1 048 576 секторов × 512 = 512 MiB «начало» (first_sector=2048).

## Инструменты

- `lpdump.py` — парсер Android sparse + LP-метаданных, извлечение разделов:
  `python3 lpdump.py <super.img> <outdir> [имена разделов]`
- `verify_super_crc.py` — сверка sparse-CRC с `sparsecrclist.txt`:
  `python3 verify_super_crc.py super.img sparsecrclist.txt`
