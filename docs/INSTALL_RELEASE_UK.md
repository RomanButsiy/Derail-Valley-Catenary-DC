# Встановлення Catenary DC 0.3.3

## Оновлення з 0.3.2 або SideRails R1

Онови лише **ядро**. Залиш Vehicle Bridge 100.3.1, моделі й залежності електровозів на місці.

1. Закрий гру. Перемісти папку `Mods/Derail-Valley-Catenary-DC` за межі `Mods`. Збережи з неї `settings.json`, якщо він є.
2. Встанови `Derail-Valley-Catenary-DC-0.3.3.zip` через Unity Mod Manager. Якщо завантажив повний комплект релізу, спершу розпакуй його та вибери з нього ZIP ядра.
3. Поверни `settings.json` у нову папку ядра, щоб зберегти свої параметри. Старі тестові файли `Scenery/scenery_*.json` залиш за межами мода, бо вони підміняють вбудовані сцени.
4. Запусти гру й перевір версію **0.3.3** у меню **Ctrl+F10 → Derail Valley Catenary DC**.

## Бічні контактні рейки 1 100 В

Відкрий налаштування **Derail Valley Catenary DC** у меню Ctrl+F10. За замовчуванням усі п’ять прапорців увімкнено. Якщо повернув налаштування з R1, мод збереже твій попередній вибір.

- Щоб прибрати всі рейки, зніми **Enable side conductor rails (1,100 V)**.
- Щоб прибрати рейки лише на Steel Mill, залиш загальний прапорець і зніми **Steel Mill (SM)**. Окремі перемикачі також є для Iron Mine East (IME), Machine Factory (MF) і Goods Factory (GF).
- Щоб повернути всі рейки, увімкни загальний перемикач та всі чотири станції.

Закрий меню й **завантаж світ заново**. Загальний перемикач зберігає вибір станцій. На коліях із вимкненими рейками бічний струмознімач 2WE3 не отримує від них живлення. Дріт для WE-4U, його напруга та знаки залишаються на місці. Над коліями, де були лише бічні рейки, провід не додається.

## Перше встановлення

1. Закрий гру. Якщо встановлено оригінальний `Catenary-DC` від Knsgf або старий bridge, перемісти відповідну папку за межі `Mods`. Обидва контролери використовують той самий ідентифікатор. Збережи свої налаштування, якщо хочеш перенести ціну електроенергії.
2. Встанови `Derail-Valley-Catenary-DC-0.3.3.zip` через Unity Mod Manager 0.27.3 або новіший. Ядро додає контактну мережу. [Unity Mod Manager](https://www.nexusmods.com/site/mods/21)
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

Номер **100.3.1** належить bridge й відокремлює його в UMM від гілки 2.x з ідентифікатором `Catenary-DC`. У менеджері ядро має версію **0.3.3**. Для наступних оновлень bridge використовуй релізи цього проєкту.

Українське керівництво також лежить у папці встановленого bridge. Оригінал написав Knsgf, переклад українською без суттєвих змін підготував RomanButsiy. [Керівництво 2WE3 українською](2WE3-Manual-UK.pdf) · [Оригінал](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/download/v2.9.1/2WE3_manual.pdf)
