# Встановлення Catenary DC 0.3.2

**Оновлення з 0.3.1 або тестових версій OWC.** Достатньо замінити ядро. Закрий гру, збережи налаштування й перемісти папку `Mods/Derail-Valley-Catenary-DC` за межі `Mods`. Встанови архів ядра з пункту 2. Старі файли `Scenery/scenery_*.json` підміняють вбудовані сцени, тому не повертай їх у нову папку. Залиш Bridge 100.3.1 та моделі електровозів на місці.

Версію **0.3.2** перевіряй в UMM або `build-info.json`. У цьому пакеті залишено перевірену DLL від 0.3.1. Під час запуску вона виводить старий напис `0.3.0`.

## Перше встановлення

1. Закрий гру. Якщо встановлено оригінальний `Catenary-DC` від Knsgf або старий bridge, перемісти відповідну папку за межі `Mods`. Обидва контролери використовують той самий ідентифікатор. Збережи свої налаштування, якщо хочеш перенести ціну електроенергії.
2. Встанови `Derail-Valley-Catenary-DC-0.3.2.zip` через Unity Mod Manager 0.27.3 або новіший. Ядро додає контактну мережу. [Unity Mod Manager](https://www.nexusmods.com/site/mods/21)
3. Якщо Bridge 100.3.1 уже встановлено, залиш його. Для першого встановлення електровозів додай `Derail-Valley-Catenary-DC-2WE3-Bridge-100.3.1.zip` із цього ж релізу. Для завантаження моделей потрібні Language Helper і Custom Car Loader. [Language Helper 1.2.1](https://www.nexusmods.com/derailvalley/mods/823?tab=files) · [Custom Car Loader 3.1.12](https://github.com/derail-valley-modding/custom-car-loader/releases/download/v3.1.12/DVCustomCarLoader.zip)
4. Вибери моделі в таблиці. Для 2WE3 встанови один варіант. WE‑4U можна використовувати окремо від 2WE3. Оригінальний `Catenary-DC.zip` з релізу локомотива замінює bridge, тому для цієї збірки бери звідти лише модель.

| Модель | Що встановити |
| --- | --- |
| 2WE3 для пісочниці | [2WE3CCL.zip, пакет 2.3.11](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/download/v2.9.1/2WE3CCL.zip) |
| 2WE3 з ліцензією для кар’єри | [2WE3CCL-licence.zip, пакет 2.4.2](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/download/v2.9.1/2WE3CCL-licence.zip) та [DV Custom Licenses 1.1.3](https://github.com/WhistleWiz/dv-custom-licenses/releases/download/v1.1.3/DVCustomLicenses.zip) |
| WE‑4U (EU07) | Обидві папки `EU07` і `EU07Electrics` з [рекомендованої автором 0.2.3](https://github.com/Comrad501/Dv-WE-4U/releases/download/InDev-0.2.3/WE-4U-0.2.3-indev.zip), [CCL-OCS 1.2.1](https://github.com/Knsgf/CCL-OCS/releases/download/v1.2.0/CatenaryForCCL.zip) та [DV Custom Licenses](https://github.com/WhistleWiz/dv-custom-licenses/releases/tag/v1.1.3) |
| WE‑4U у VR | Для тестування візьми обидві папки з [VR-збірки 0.3.2](https://github.com/Comrad501/Dv-WE-4U/releases/tag/InDev-0.3.2). Залежності ті самі, що й для звичайної збірки WE‑4U. |

CCL-OCS показує **1.2.1** у менеджері. Автор виклав цей пакет на сторінці з тегом **v1.2.0**. Завантажуй `CatenaryForCCL.zip`.

## Режими живлення

Відкрий **Ctrl+F10 → Catenary DC — 2WE3 and CCL vehicle bridge**. Початково обидві опції вимкнені.

| Опція | Як працює |
| --- | --- |
| **Omnipresent electricity** | Електровоз отримує живлення будь-де на мапі, навіть за відсутності дроту. |
| **Supply voltage override** | За фізичного контакту струмоприймача з провідником електровоз отримує свою номінальну напругу. У проміжку без проводу живлення зникає. |

Якщо ввімкнути обидві опції, живлення доступне будь-де. Облік спожитої електроенергії та нарахування плати в кар’єрі діють в обох режимах. Поле ціни в bridge стосується 2WE3. Моделі CCL використовують власні налаштування лічильника.

Номер **100.3.1** належить bridge й відокремлює його в UMM від гілки 2.x з ідентифікатором `Catenary-DC`. У менеджері ядро має версію **0.3.2**. Для наступних оновлень bridge використовуй релізи цього проєкту.

Українське керівництво також лежить у папці встановленого bridge. Оригінал написав Knsgf, переклад українською без суттєвих змін підготував RomanButsiy. [Керівництво 2WE3 українською](2WE3-Manual-UK.pdf) · [Оригінал](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/download/v2.9.1/2WE3_manual.pdf)
