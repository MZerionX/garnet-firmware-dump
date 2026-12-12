# Дамп прошивки Xiaomi garnet (OS3.0.302.0.WNRINXM)

**Источник:** https://cdnorg.d.miui.com/OS3.0.302.0.WNRINXM/garnet_in_global_images_OS3.0.302.0.WNRINXM_20261028.0000.00_16.0_in_f2920e0e91.tgz

## Метаданные прошивки

| Поле | Значение |
|---|---|
| device | garnet |
| build_number | OS3.0.302.0.WNRINXM |
| mi_os_build_version | OS3.0.302.0.WNRINXM |
| userdata_version | 20261028.0000.00 |
| custom_bulid_number | garnet.in.1.1.0172 |
| anti_version | 1 |

## Состав репозитория

`super/` — распакованное содержимое **всех** LP-разделов `super.img`
(файловые системы EROFS, извлечены без образов):

| Папка | Раздел | Размер |
|---|---|---|
| `super/odm/` | odm_a | 21 МБ |
| `super/product/` | product_a | 5.0 ГБ |
| `super/system/` | system_a | 1.3 ГБ |
| `super/system_ext/` | system_ext_a | 1.4 ГБ |
| `super/vendor/` | vendor_a | 2.5 ГБ |
| `super/vendor_dlkm/` | vendor_dlkm_a | 91 МБ |
| `super/mi_ext/` | mi_ext_a | 780 МБ |

Также в корне: `super_metadata.json` (LP-метаданные super),
`lpdump.py` (парсер sparse + LP), `verify_super_crc.py` (проверка CRC),
`join_split_files.sh` (склейка разбитых файлов).

Слот B пуст (A/B-разметка, активен слот A). Группы:
`qti_dynamic_partitions_a` / `_b`.

### Разбитые файлы (лимит GitHub 100 МБ)

18 файлов превышают 100 МБ и разбиты на части `*.partNN` по 90 МБ.
Склейка: `./join_split_files.sh` (из корня репозитория).

| Файл | Оригинал, Б |
|---|---|
| super/product/priv-app/VelvetCtS/VelvetCtS.apk | 299 876 462 |
| super/product/priv-app/ExtraPhotoGlobal/ExtraPhotoGlobal.apk | 253 944 270 |
| super/product/data-app/MIMediaEditorGlobal/MIMediaEditorGlobal.apk | 249 654 699 |
| super/system_ext/priv-app/Settings/Settings.apk | 207 596 401 |
| super/product/priv-app/GmsCore/GmsCore.apk | 196 153 215 |
| super/product/app/TrichromeLibrary64/TrichromeLibrary64.apk | 188 829 529 |
| super/product/priv-app/MiuiCamera/MiuiCamera.apk | 187 096 012 |
| super/mi_ext/product/priv-app/Messages_arm64_xxhdpi/Messages_arm64_xxhdpi.apk | 159 722 038 |
| super/product/app/Photos/Photos.apk | 155 029 547 |
| super/product/app/Gmail2/Gmail2.apk | 144 943 554 |
| super/product/app/YouTube/YouTube.apk | 115 306 441 |
| super/system_ext/apex/com.android.vndk.v30.apex | 114 769 920 |
| super/product/app/Maps/Maps.apk | 114 334 051 |
| super/product/app/Biometric/Biometric.apk | 113 979 726 |
| super/product/priv-app/MIUIGalleryGlobal/MIUIGalleryGlobal.apk | 108 831 029 |
| super/product/app/Meet/Meet.apk | 106 890 702 |
| super/product/priv-app/MIUIAICR/MIUIAICR.apk | 103 610 790 |
| super/product/priv-app/MIUIMusicGlobal/MIUIMusicGlobal.apk | 102 096 166 |

## Образы (только локально, в git не входят)

| Файл | Размер | MD5 |
|---|---|---|
| `super.img` (sparse, 9.00 GiB raw) | 7 425 324 796 | `0a02475b2264756b045093134085b1ab` |
| `vendor.img` | 1 415 864 320 | `5c3043f3df59646ae84c946adb08a3fa` |
| `mi_ext.img` | 611 557 376 | `fd85cb0e961c029a4682e9d8d016edfc` |

## Проверка целостности

- `super.img` прошёл официальную проверку CRC32 по всем 10 частям из
  `images/sparsecrclist.txt` производителя — **PASS**
  (`verify_super_crc.py super.img sparsecrclist.txt`).
- `super/` — валидные EROFS (magic `0xE0F5E1E2`), корневые каталоги
  распарсены и проверены (`build.prop`, `app/`, `bin/`, `etc/`, `lib64/` …).

## Инструменты

```bash
# извлечь разделы из super.img
python3 lpdump.py super.img <outdir> [имена разделов]
# сверить sparse-CROCRC32 с эталоном производителя
python3 verify_super_crc.py super.img sparsecrclist.txt
# склеить файлы, разбитые для GitHub
./join_split_files.sh
```
