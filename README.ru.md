# PC Balance Break Timer

**Лёгкий Windows-таймер перерывов с click-through overlay для более здоровой работы за компьютером.**

PC Balance Break Timer отслеживает активную работу за ПК, показывает небольшое информационное окно поверх экрана и выводит крупное предупреждение по центру, когда пора отдохнуть.

## Что делает программа

- Отслеживает активность мыши и клавиатуры.
- Если активности нет, считает это отдыхом.
- Накапливает рабочую нагрузку во время активности.
- Уменьшает нагрузку во время отдыха.
- Показывает информационное окно с режимом, нагрузкой, непрерывным временем работы и нужным отдыхом.
- Показывает крупное предупреждение по центру экрана.
- Окна сделаны click-through: можно кликать, прокручивать и выделять текст под ними.
- Воспроизводит звуковое предупреждение.
- Сохраняет состояние между запусками.
- Не требует сторонних Python-библиотек.

## Требования

- Windows 10 или Windows 11
- Python 3.10+
- Без внешних зависимостей

## Запуск

```bat
run_timer.bat
```

Для просмотра ошибок:

```bat
run_timer_console.bat
```

## Автозапуск Windows

Добавить в автозапуск:

```bat
install_autostart.bat
```

Удалить из автозапуска:

```bat
uninstall_autostart.bat
```

## Настройка

Все основные настройки находятся в начале файла:

```text
src/pc_balance_break_timer.py
```

Язык интерфейса:

```python
UI_LANGUAGE = "ru"  # "en", "uk", "ru"
```

Основные настройки времени:

```python
IDLE_AFTER_SECONDS = 60
WORK_LIMIT_SECONDS = 50 * 60
HARD_CONTINUOUS_LIMIT_SECONDS = 90 * 60
REST_COEFFICIENT = 3.5
ALERT_REPEAT_SECONDS = 90
```

## Максимальная оптимизация

```python
UPDATE_INTERVAL_MS = 1500
CENTER_WARNING_SHADOW_ENABLED = False
CENTER_WARNING_TEXT_ALPHA = 1.0
CENTER_WARNING_USE_SIMPLE_TEXT = True
USE_HITTEST_SUBCLASS_FALLBACK = False
CLICK_THROUGH_REAPPLY_EVERY_UPDATE = False
AUDIO_WARMUP_ENABLED = False
STATE_SAVE_INTERVAL_SECONDS = 60
```

## Быстрое тестирование

```python
IDLE_AFTER_SECONDS = 10
WORK_LIMIT_SECONDS = 0.5 * 60
HARD_CONTINUOUS_LIMIT_SECONDS = 1 * 60
ALERT_REPEAT_SECONDS = 5
```

## Лицензия

MIT License.
