# Derail Valley Catenary DC · Складання та перевірка

## 0. Відтворення 0.3.3

У релізі збережено геометрію 57 сцен і моделі з 0.3.2. Ядро зібрано з вихідних файлів SideRails R1 з версією UMM 0.3.3 і версією файла 0.3.3.0. Ідентичність збірки `CatenaryDC, Version=0.1.0.0` та API 1 залишилися сумісними з Bridge 100.3.1. [Перевірка перемикачів](SIDE_RAILS_UK.md)

### Збирання з готовими ресурсами

Використай Python 3.10+, .NET SDK 8.0.408, бібліотеки гри та оригінальні ZIP ядра 0.3.2 і Bridge 100.3.1. Розмісти ZIP поруч із папкою проєкту. Для результату вибери нову папку поза грою. Команди виконуються з кореня проєкту.

```powershell
$managed = "D:\Games\Derail Valley\DerailValley_Data\Managed"
python tools/verify_network_release.py
python tools/package_033.py --core ../Derail-Valley-Catenary-DC-0.3.2.zip --bridge ../Derail-Valley-Catenary-DC-2WE3-Bridge-100.3.1.zip --managed "$managed" --output artifacts/release-0.3.3
```

Для складання без доступу до NuGet можна додати `--source` зі шляхом до локальної папки пакетів. Скрипт перевіряє обидва ZIP за SHA-256, звіряє мережу, збирає DLL у тимчасовій папці та перевіряє її контрольну суму. Для офіційної пари 0.3.3 і 100.3.1 перевірено всі 10 викликів Bridge до API ядра. Скрипт залишає незмінним оригінальний ZIP Bridge й окремо фіксує в `release.json` хеш ядра, проти якого збирався Bridge.

Контрольна сума DLL залежить від компілятора та версій бібліотек. Якщо отримав іншу DLL або змінив код, збери відповідний Bridge й запакуй нову пару за [інструкцією для розробників](../compat/Legacy2WE3/README_UK.md). Для змін у геометрії потрібен новий експорт Unity.

### Карта

Сценарій карти читає геометрію з 57 сцен. У `tools/maps/standard_tracks.json.gz` збережено контури колій із карти 0.3.1 для тла. Для побудови потрібні Python з ReportLab, шрифти Open Sans та DejaVu Sans Mono за системними шляхами Linux, а також `pdftocairo` з Poppler для PNG. Використовуй звичайний режим Python із перевірками `assert`.

```sh
python tools/maps/map032.py . artifacts/maps
pdftocairo -scale-to 3394 -x 17 -y 0 -W 3360 -H 2400 -png -singlefile artifacts/maps/Catenary-DC-Network-Map-0.3.3-EN.pdf artifacts/maps/Catenary-DC-Network-Map-0.3.3-EN
```

### Нова компіляція

Інструкції нижче стосуються повного складання з вихідних файлів. Після повторної компіляції ядра журнал бере номер з UMM. Для нової DLL збери відповідний bridge на основі `cb40e49`. [Команди складання bridge і пакування](../compat/Legacy2WE3/README_UK.md)

## 1. Не перезаписуй робочий мод

При закритій грі скопіюй всю поточну папку

`C:\Program Files (x86)\Steam\steamapps\common\Derail Valley\Mods\Catenary-DC`

до резервної папки **поза Mods**. Також збережи робочий Git-форк і звичне
збереження гри. Новий проєкт розпакуй окремо, наприклад:

`C:\DV-Work\Derail-Valley-Catenary-DC`

У корені повинні безпосередньо бути `BUILD.cmd`, `src`, `unity_project`, `tools`,
`info.json`. Не розпаковуй поверх попереднього форка. ZIP вихідного коду не
встановлюється через Unity Mod Manager.

## 2. Програми

Використовуй ту саму **Unity 2019.4.41f2**, що й раніше. Для C# потрібен
**.NET SDK 8 або новіший** для ядра (C# 12) та **SDK 10 або новіший** для
окремого bridge (C# 14). Runtime-target обох — **net48**.
Reference assemblies Framework 4.8 підтягуються через NuGet, тому наявний
Developer Pack можна залишити, але скрипт не вимагає його ручного встановлення.
Для відновлення NuGet потрібен інтернет. Unity Mod Manager залишається у грі.
Python 3.10+ потрібен лише для Python-перевірок і необов'язкового адаптера 2WE3.

## 3. Новий Unity-експорт — обов'язково один раз

У Unity Hub додай **нову** папку

`C:\DV-Work\Derail-Valley-Catenary-DC\unity_project`

і відкрий її через 2019.4.41f2. Це не старий локомотивний проєкт. Дочекайся
імпорту, перевір Console. Виконай **Catenary → Export OCS**.

Очікувані результати в `unity_project\Assets\AssetBundles`:

```text
catenary
catenary_parts
catenary.manifest
catenary_parts.manifest
catenarydc-export.json
```

Збираються лише два бандли, без моделей 2WE3. Останній JSON — запис хешів
вихідних ресурсів і результатів. Він не є розстановкою. Не копіюй сюди старі
бандли або саморобний receipt, щоб пройти перевірку.

Якщо команда не з'явилася або Unity показує червоні помилки, DLL поки не
збирай: потрібні перша помилка Console та `Editor.log`. Зміна лише C#-коду
після успішного експорту не вимагає нового експорту. Зміна моделей/CSV/сценаріїв
або їхнього складу — вимагає.

## 4. Збирання ядра

Найпростіше — подвійний клік `BUILD.cmd`. На запит встав **корінь гри**:

```text
C:\Program Files (x86)\Steam\steamapps\common\Derail Valley
```

Не `Mods` і не папку проєкту. Альтернатива в PowerShell:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File 'C:\DV-Work\Derail-Valley-Catenary-DC\tools\Build.ps1' `
  -GameDirectory 'C:\Program Files (x86)\Steam\steamapps\common\Derail Valley' `
  -Configuration Release
```

Скрипт перевіряє експорт і бібліотеки гри, копіює код у робочу папку, виконує
restore/build і формує результат. **Нічого автоматично не встановлює.**

```text
artifacts\<дата-ідентифікатор>\
  work\CatenaryDC\...
  build.log
  ready-to-install\Derail-Valley-Catenary-DC\
    CatenaryDC.dll
    info.json
    catenary
    catenary_parts
    network.json
    Scenery\README.md
    build-info.json
    LICENSE_*.txt
    NOTICE.md
```

Успіх: `BUILD SUCCEEDED. Nothing was installed.` Поряд формується ZIP готового
мода. На відміну від старих збірок, файл ядра називається **CatenaryDC.dll**,
а не electric_sim.dll. Не підмінюй його і не перейменовуй під стару збірку.
За помилки збережи повний `build.log` і першу помилку, а не лише останній рядок.

## 5. Перший тест: лише контактна мережа

Повністю закрий гру. Перемісти попередній `Catenary-DC` **поза Mods**, а не в
`Mods\Catenary-DC-old`: UMM може завантажити його і звідти. Скопіюй нову папку
`ready-to-install\Derail-Valley-Catenary-DC` до `Mods`.

Для цього тесту **вимкни 2WE3CCL**, якщо не збираєш адаптер із наступного
розділу. Його пакет моделей у наданому джерелі вимагає `Catenary-DC`, а чисте
ядро свідомо має інший UMM ID `DerailValleyCatenaryDC`. CCL можна залишити
встановленим, але самі моделі без контролера не дадуть працездатної 2WE3.

Не перенось старі `scenery_fm.json`, `scenery_or.json`, `scenery.json`,
`settings.json` чи стару DLL. Почни з комплекту, створеного новим BUILD.cmd.

Завантаж окремий Sandbox на стандартній карті **без DoubleTrack**. Для огляду
підійде звичайний дизель. У Ctrl+F10 шукай **Derail Valley Catenary DC**.
У меню має бути `Network ready: ... objects`, без помилки ініціалізації.

Перевір HB–CS–CMS–SM, HB–GF–шахти, GF та виходи зі станції: моделі, проводи,
переміщення/телепортацію, повторний вихід у меню та завантаження світу. У Release
не повинно бути службової стрілки підстанції. Поточний профіль завантажує
прийняту перероблену мережу; старі тестові overrides потрібно прибрати.

**Цей огляд не перевіряє електричну тягу.** Дизель не споживає струм із мережі.

## 6. Тяговий тест 2WE3 та WE-4U

Підготуй `electric_sim.dll` з цього релізу разом із відповідним ядром. Bridge
містить контролер 2WE3 та надає CatenaryForCCL контакт для WE-4U. Оригінальний
мод Knsgf і попередню збірку bridge перенеси за межі `Mods` перед встановленням.

Для 2WE3 вибери один пакет моделей з релізу автора v2.9.1. Для WE-4U встанови обидві папки
локомотива та імпортер CatenaryForCCL. [Складання і тест](../compat/Legacy2WE3/README_UK.md) · [Залежності обох локомотивів](INSTALL_RELEASE_UK.md)

## 7. Debug та розстановки

`BUILD_DEBUG.cmd` збирає Debug DLL. Не змішуй без потреби різні вихідні папки.
Редактор лишається в налаштуваннях UMM, керування від штатного DM1U/Microshunter.
Початково Part placement = Disabled, Eraser = false. Наявність назви DM1U в
ядрі — це підключення інструмента розстановки, не включена симуляція локомотива.

Робочі результати редактора тепер пишуться в **UserData/** у папці нового мода.
Авторські/production файли не перезаписуються. При першому читанні геометрії
користуйся Release; у Debug короткі звичайні секції навмисно відображаються
авторським `ShortWireMarker`. Live-редактор не є валідатором нових вимог.
Після зміни електричних об'єктів потрібне збереження і Reload/перезапуск світу.

Для production-сценаріїв використовується **Scenery/**. Однаковий basename
замінює бандлову розстановку; інший додає. `network.json` може обмежити перелік.
Вибір профілю має включати всі необхідні джерела живлення. Старі root-level
scenery*.json ігноруються з попередженням, щоб не підхопити legacy override.

## 8. Додаткові перевірки

```powershell
cd C:\DV-Work\Derail-Valley-Catenary-DC
python .\tools\validate_project.py
dotnet run --project .\tests\CoreLogic\CoreLogic.csproj -c Release
```

Python перевіряє структуру, CSV, сцену, метадані та статичні інваріанти коду.
C#-runner перевіряє саме підключені production-файли математики/CSV/стану
підстанції, без Unity. Під час фінальної інтеграції IMW–MF 15.11.2026 пройшли
19 CoreLogic, 10 AuthoringData та 15 PlayerTracking тестів. Це не замінює
компіляцію net48 із DLL гри та проїзд. Деталі оновлення —
[IMW–MF](IMW_MF_RELEASE_UK.md).

## 9. Відкат

Закрий гру. Перемісти нове ядро і, якщо встановлено, adapter **поза Mods**.
Поверни всю попередню папку `Catenary-DC`, віднови 2WE3CCL, якщо вимикав його.
Старі ресурси й збереження будівельний скрипт не змінював. Не залишай разом
оригінальну DLL і адаптер із тим самим legacy UMM ID.
