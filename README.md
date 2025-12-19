# Транслятор учебного конфигурационного языка

Инструмент командной строки для преобразования текста на учебном конфигурационном языке в формат XML.

## Общее описание

Данный инструмент реализует транслятор для учебного конфигурационного языка со следующими возможностями:

- **Ввод**: текст на учебном конфигурационном языке через стандартный ввод (stdin)
- **Вывод**: XML-документ в стандартный вывод (stdout)
- **Ошибки**: синтаксические и семантические ошибки выводятся в stderr с кодом выхода `2`

### Синтаксис учебного конфигурационного языка

#### Числа (восьмеричные)

```
0[oO][0-7]+
```

Примеры: `0o7`, `0O77`, `0o123`

#### Имена

```
[a-z]+
```

Примеры: `x`, `base`, `myvar`

#### Массивы

```
({ значение, значение, значение, ... })
```

Примеры:
```
({ 0o1, 0o2, 0o3 })
({ 0o1, ({ 0o2, 0o3 }), 0o4 })  ;; вложенный массив
```

#### Значения

Значениями могут быть:
- Числа (восьмеричные)
- Массивы

#### Объявление константы

```
(define имя значение);
```

Примеры:
```
(define x 0o77);
(define arr ({ 0o1, 0o2, 0o3 }));
```

#### Вычисление константного выражения (постфиксная форма)

```
?(операнды и операции)
```

Пример: `?(x 0o1 +)` — вычисляет `x + 1`

#### Комментарии

Комментарии начинаются с `;;` и продолжаются до конца строки:

```
(define x 0o10);  ;; это комментарий
```

---

## Описание функций и настроек

### Операции в константных выражениях

| Операция | Синтаксис | Описание | Пример |
|----------|-----------|----------|--------|
| Сложение | `+` | Сумма двух чисел | `?(0o5 0o3 +)` → 8 |
| Вычитание | `-` | Разность двух чисел | `?(0o10 0o3 -)` → 5 |
| Умножение | `*` | Произведение двух чисел | `?(0o4 0o3 *)` → 12 |
| Деление | `/` | Целочисленное деление | `?(0o14 0o3 /)` → 4 |
| Остаток | `mod()` | Остаток от деления | `?(0o21 0o5 mod())` → 2 |
| Минимум | `min()` | Минимальное из двух чисел | `?(0o15 0o7 min())` → 7 |

### Постфиксная нотация

Выражения записываются в постфиксной (обратной польской) нотации:

- `?(a b +)` эквивалентно `a + b`
- `?(a b * c +)` эквивалентно `(a * b) + c`
- `?(a b c + *)` эквивалентно `a * (b + c)`

### Формат XML-вывода

Корневой элемент: `<config>`

| Конструкция | XML-представление |
|-------------|-------------------|
| `(define name value);` | `<define name="name"><number>...</number></define>` |
| Значение на верхнем уровне | `<value>...</value>` |
| `?(...)` | `<computed><number>...</number></computed>` |
| Число | `<number literal="0o77">63</number>` |
| Массив | `<array><item>...</item>...</array>` |

### Обработка ошибок

| Тип ошибки | Описание |
|------------|----------|
| Синтаксическая | Неожиданный токен, незакрытая скобка, неверное число |
| Неизвестная константа | Использование необъявленной переменной |
| Деление на ноль | Деление или `mod()` с нулевым делителем |
| Недостаточно операндов | Мало аргументов для операции |
| Некорректное выражение | Лишние элементы в стеке после вычисления |

При ошибке программа выводит сообщение в stderr и завершается с кодом `2`.

---

## Команды для сборки и запуска

### Требования

- Python 3.10+
- Библиотека `lark` (парсер)

### Установка зависимостей

```bash
pip install lark
```

### Запуск программы

```bash
# Из файла
python3 config_parser.py < input.cfg

# Из строки
echo '(define x 0o77);
?(x 0o1 +)' | python3 config_parser.py

# С опцией компактного вывода (без форматирования)
python3 config_parser.py --compact < input.cfg
```

### Запуск тестов

```bash
# Встроенные тесты
python3 config_parser.py --test
```

### Опции командной строки

| Опция | Описание |
|-------|----------|
| `--test` | Запустить встроенные тесты |
| `--compact` | Вывод XML без форматирования (в одну строку) |
| `-h`, `--help` | Показать справку |

---

## Примеры использования

### Пример 1: Сетевые настройки

**Входной файл** `network.cfg`:

```
;; Конфигурация сетевых параметров

(define maxoctet 0o377);           ;; 255 в десятичной
(define defaultport 0o1750);       ;; 1000 в десятичной

;; IP-адрес как массив октетов
(define ipaddr ({ 0o300, 0o250, 0o1, 0o12 }));  ;; 192.168.1.10

;; Маска подсети
(define netmask ({ 0o377, 0o377, 0o377, 0o0 }));

;; Вычисление: максимальный октет минус 1
?(maxoctet 0o1 -)

;; Порт + смещение
?(defaultport 0o144 +)  ;; 1000 + 100 = 1100
```

**Команда:**

```bash
python3 config_parser.py < network.cfg
```

**Результат:**

```xml
<?xml version="1.0" ?>
<config>
  <define name="maxoctet">
    <number literal="0o377">255</number>
  </define>
  <define name="defaultport">
    <number literal="0o1750">1000</number>
  </define>
  <define name="ipaddr">
    <array>
      <item><number literal="0o300">192</number></item>
      <item><number literal="0o250">168</number></item>
      <item><number literal="0o1">1</number></item>
      <item><number literal="0o12">10</number></item>
    </array>
  </define>
  <define name="netmask">
    <array>
      <item><number literal="0o377">255</number></item>
      <item><number literal="0o377">255</number></item>
      <item><number literal="0o377">255</number></item>
      <item><number literal="0o0">0</number></item>
    </array>
  </define>
  <computed>
    <number>254</number>
  </computed>
  <computed>
    <number>1100</number>
  </computed>
</config>
```

---

### Пример 2: Учебное расписание

**Входной файл** `education.cfg`:

```
;; Конфигурация учебного расписания

(define lectureminutes 0o110);     ;; 72 минуты (1 пара)
(define breakminutes 0o12);        ;; 10 минут перерыв
(define pairsperday 0o4);          ;; 4 пары в день

;; Номера аудиторий по этажам
(define floor1 ({ 0o145, 0o146, 0o147 }));  ;; 101, 102, 103
(define floor2 ({ 0o311, 0o312, 0o313 }));  ;; 201, 202, 203

;; Все аудитории как вложенный массив
(define allrooms ({ 
    ({ 0o145, 0o146 }), 
    ({ 0o311, 0o312 }) 
}));

;; Длительность двух пар с перерывом: 72 + 72 + 10 = 154 минуты
?(lectureminutes lectureminutes + breakminutes +)

;; Общее время занятий в день: 4 * 72 = 288 минут
?(pairsperday lectureminutes *)

;; Остаток от деления минут на час: 288 mod 60 = 48
?(pairsperday lectureminutes * 0o74 mod())

;; Минимум между длительностью пары и часом
?(lectureminutes 0o74 min())  ;; min(72, 60) = 60
```

**Команда:**

```bash
python3 config_parser.py < education.cfg
```

**Результат:**

```xml
<?xml version="1.0" ?>
<config>
  <define name="lectureminutes">
    <number literal="0o110">72</number>
  </define>
  <define name="breakminutes">
    <number literal="0o12">10</number>
  </define>
  <define name="pairsperday">
    <number literal="0o4">4</number>
  </define>
  <define name="floor1">
    <array>
      <item><number literal="0o145">101</number></item>
      <item><number literal="0o146">102</number></item>
      <item><number literal="0o147">103</number></item>
    </array>
  </define>
  <define name="floor2">
    <array>
      <item><number literal="0o311">201</number></item>
      <item><number literal="0o312">202</number></item>
      <item><number literal="0o313">203</number></item>
    </array>
  </define>
  <define name="allrooms">
    <array>
      <item>
        <array>
          <item><number literal="0o145">101</number></item>
          <item><number literal="0o146">102</number></item>
        </array>
      </item>
      <item>
        <array>
          <item><number literal="0o311">201</number></item>
          <item><number literal="0o312">202</number></item>
        </array>
      </item>
    </array>
  </define>
  <computed>
    <number>154</number>
  </computed>
  <computed>
    <number>288</number>
  </computed>
  <computed>
    <number>48</number>
  </computed>
  <computed>
    <number>60</number>
  </computed>
</config>
```

---

### Пример 3: Обработка ошибок

**Неизвестная константа:**

```bash
echo '?(unknown 0o1 +)' | python3 config_parser.py
```

```
Ошибка вычисления: Неопределённая константа: 'unknown'
```

**Деление на ноль:**

```bash
echo '?(0o10 0o0 /)' | python3 config_parser.py
```

```
Ошибка вычисления: Деление на ноль
```

**Неверное восьмеричное число:**

```bash
echo '(define x 0o99);' | python3 config_parser.py
```

```
Синтаксическая ошибка: No terminal matches '0' in the current parser context
```

---

## Структура проекта

```
sdo/
├── config_parser.py    # Основной модуль транслятора
├── README.md           # Документация
└── examples/           # Примеры конфигураций (опционально)
    ├── network.cfg
    └── education.cfg
```

---

## Автор

Студент ИКБО-15-24 Родионов Максим Николаевич, Домашняя работа по дисциплине «Конфигурационное управление». Вариант 23.
