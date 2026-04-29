# PC Balance Break Timer

**Легкий Windows-таймер перерв із click-through overlay для здоровішої роботи за комп’ютером.**

PC Balance Break Timer відстежує активну роботу за ПК, показує невелике інформаційне вікно поверх екрана та виводить велике попередження по центру, коли настав час зробити перерву.

## Що робить програма

- Відстежує активність клавіатури та миші.
- Якщо немає активності, вважає цей час відпочинком.
- Накопичує робоче навантаження під час активної роботи.
- Зменшує навантаження під час відпочинку.
- Показує інформаційне вікно з режимом, навантаженням, безперервним часом роботи та потрібним відпочинком.
- Показує велике попередження по центру екрана.
- Оверлеї не повинні забирати мишу: можна клікати, прокручувати й виділяти текст під ними.
- Відтворює звукове попередження.
- Зберігає стан між запусками.
- Не потребує сторонніх бібліотек Python.

## Вимоги

- Windows 10 або Windows 11
- Python 3.10+
- Без зовнішніх залежностей

## Запуск

```bat
run_timer.bat
```

Для перевірки помилок:

```bat
run_timer_console.bat
```

## Автозапуск Windows

Додати в автозапуск:

```bat
install_autostart.bat
```

Прибрати з автозапуску:

```bat
uninstall_autostart.bat
```

## Налаштування

Усі основні налаштування знаходяться на початку файлу:

```text
src/pc_balance_break_timer.py
```

Мова інтерфейсу:

```python
UI_LANGUAGE = "uk"  # "en", "uk", "ru"
```

Основні часові налаштування:

```python
IDLE_AFTER_SECONDS = 60
WORK_LIMIT_SECONDS = 50 * 60
HARD_CONTINUOUS_LIMIT_SECONDS = 90 * 60
REST_COEFFICIENT = 3.5
ALERT_REPEAT_SECONDS = 90
```

## Максимальна оптимізація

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

## Швидке тестування

```python
IDLE_AFTER_SECONDS = 10
WORK_LIMIT_SECONDS = 0.5 * 60
HARD_CONTINUOUS_LIMIT_SECONDS = 1 * 60
ALERT_REPEAT_SECONDS = 5
```

## Ліцензія

MIT License.
