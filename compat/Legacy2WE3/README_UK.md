# Складання bridge 100.3.1 для 2WE3 і WE-4U

Ядро 0.3.3 сумісне з готовим Bridge 100.3.1. Мінімальна версія ядра у вимогах Bridge залишається 0.3.1. [Відтворення релізу 0.3.3](../../docs/BUILD_UK.md) перевіряє конкретну пару DLL та зберігає оригінальний архів Bridge. Для власної зміненої DLL ядра збери відповідний Bridge за інструкцією нижче.

Генератор перевіряє 51 вхідний файл з коміту `cb40e493f78e310e468b4339853fb9817e16b825` (публічна гілка `game-licence`, контролер 2.9.2). Прилади, ослаблення поля, тягове коло та порядок викликів розрахунку взято з цього коміту. Два запити контакту 2WE3 і події життєвого циклу підключено до API ядра. [Джерело 2WE3](https://github.com/Knsgf/Derail_Valley_electric_concept/commit/cb40e493f78e310e468b4339853fb9817e16b825)

Для WE-4U bridge надає інтерфейс, через який штатний CatenaryForCCL отримує висоту проводу й напругу та передає струм пантографа. Обидва локомотиви використовують одну мережу. Схеми та прилади WE-4U обслуговує його власний мод `EU07Electrics`.

| Компонент | UMM ID | DLL |
|---|---|---|
| Ядро мережі | `DerailValleyCatenaryDC` | `CatenaryDC.dll` |
| Bridge | `Catenary-DC` | `electric_sim.dll` |
| Підтримка пантографів CCL (для WE-4U) | `CatenaryForCCL` | `catenary_for_CCL.importer.dll` |

## Збирання та пакування у PowerShell

Потрібні Python 3.10+, .NET SDK 10+, DLL установленої гри та експорт **Catenary → Export OCS** в Unity 2019.4.41f2. Обидві релізні DLL мають цільову платформу net48. Виконуй команди з кореня репозиторію. [Збирання ядра](../../docs/BUILD_UK.md)

```powershell
git clone --branch game-licence https://github.com/Knsgf/Derail_Valley_electric_concept.git ../2WE3-release
git -C ../2WE3-release checkout --detach cb40e493f78e310e468b4339853fb9817e16b825
$game = 'C:\Program Files (x86)\Steam\steamapps\common\Derail Valley'
.\tools\Build.ps1 -GameDirectory $game -Configuration Release
```

Присвой `$core` шлях із рядка **Ready folder** цієї збірки. Присвой `$bridge` шлях із рядка **OPTIONAL BRIDGE BUILT** наступної команди. Обидві змінні мають вказувати на папки з `info.json`.

```powershell
$core = Read-Host 'Ready folder'
.\tools\Build-Legacy2WE3.ps1 -OriginalSourceDirectory ../2WE3-release -CoreReadyDirectory $core -GameDirectory $game -Configuration Release
$bridge = Read-Host 'OPTIONAL BRIDGE BUILT'
python tools/package_release.py --core $core --bridge $bridge --output artifacts/release-0.3.3
```

Пакувальник звіряє версії, хеш DLL ядра, хеші ресурсів і ревізію контролера. Результат містить два ZIP для UMM, український PDF, опис релізу, `INSTALL_UK.md`, `SHA256SUMS.txt` і `release.json`. Для відтворення попередніх контролерів доступні параметри `-UpstreamRevision 03d9de6`, `e0b78cb` та `4d1a6a6` із відповідними джерелами. Релізний пакет 100.3.1 використовує `cb40e49`.

## Перевірка

Команда `python tools/test_legacy_bridge.py --source ../2WE3-release` звіряє контролер з авторськими файлами. Тести CatenaryForCCL запускають штатний код пантографа з трьома версіями імпортера. [Запуск тестів](../../tests/README.md#ccl-pantograph-contact)

Після складання перевір у грі обидві секції 2WE3, покази вольтметра й амперметра під тягою та їх повернення після зняття навантаження. На WE-4U перевір підняття пантографів, появу лінійної напруги, проїзд нейтральної вставки та повторне завантаження збереження. [Встановлення для гравців](../../docs/INSTALL_RELEASE_UK.md)
