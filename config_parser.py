import sys
from lark import Lark, Transformer, v_args, Token
from lark.exceptions import LarkError
from xml.etree import ElementTree as ET
from xml.dom import minidom

# Грамматика учебного конфигурационного языка
# Числа: 0[oO][0-7]+ (восьмеричные)
# Массивы: ({ значение, значение, ... })
# Имена: [a-z]+
# Значения: числа | массивы
# Объявление: (define имя значение);
# Вычисление (постфикс): ?(...)
# Операции: + - * / mod() min()

GRAMMAR = r"""
    start: statement*
    
    statement: define | expr_stmt | value_stmt
    
    define: "(" "define" NAME value ")" ";"
    expr_stmt: "?" "(" postfix_tokens ")"
    value_stmt: value
    
    value: OCTAL -> octal_value
         | array
    
    array: "({" [value ("," value)*] "})"
    
    postfix_tokens: postfix_token+
    postfix_token: OCTAL | NAME | OP | FUNC
    
    OP: "+" | "-" | "*" | "/"
    FUNC.2: "mod()" | "min()"
    
    OCTAL: /0[oO][0-7]+/
    NAME.1: /[a-z]+/
    
    COMMENT: /;;[^\n]*/
    
    %import common.WS
    %ignore WS
    %ignore COMMENT
"""

class ConfigTransformer(Transformer):
    def __init__(self):
        super().__init__()
        self.constants = {}
        self.xml_root = ET.Element('config')
    
    def start(self, items):
        return self.xml_root
    
    def statement(self, items):
        return items[0]
    
    def define(self, items):
        name = str(items[0])
        value = items[1]
        self.constants[name] = value
        
        # Добавляем в XML
        const_elem = ET.SubElement(self.xml_root, 'define')
        const_elem.set('name', name)
        const_elem.append(self._value_to_xml(value))
        
        return const_elem
    
    def _value_to_xml(self, value):
        """Преобразует значение в XML-элемент"""
        if isinstance(value, dict) and 'type' == 'number':
            # Число с литералом
            elem = ET.Element('number')
            elem.set('literal', value.get('literal', str(value['value'])))
            elem.text = str(value['value'])
            return elem
        elif isinstance(value, int):
            elem = ET.Element('number')
            elem.text = str(value)
            return elem
        elif isinstance(value, list):
            elem = ET.Element('array')
            for item in value:
                item_elem = ET.SubElement(elem, 'item')
                item_elem.append(self._value_to_xml(item))
            return elem
        elif isinstance(value, dict):
            # Число с литералом
            elem = ET.Element('number')
            elem.set('literal', value.get('literal', str(value['value'])))
            elem.text = str(value['value'])
            return elem
        else:
            elem = ET.Element('number')
            elem.text = str(value)
            return elem
    
    def expr_stmt(self, items):
        result = items[0]  # postfix_tokens уже вычислено
        
        # Добавляем в XML
        expr_elem = ET.SubElement(self.xml_root, 'computed')
        expr_elem.append(self._value_to_xml(result))
        
        return expr_elem
    
    def value_stmt(self, items):
        value = items[0]
        elem = ET.SubElement(self.xml_root, 'value')
        elem.append(self._value_to_xml(value))
        return value
    
    def postfix_tokens(self, items):
        """Вычисление постфиксного выражения"""
        stack = []
        
        for item in items:
            if isinstance(item, Token):
                if item.type == 'OP':
                    op = item.value
                    if len(stack) < 2:
                        raise SyntaxError(f"Недостаточно операндов для '{op}'")
                    b = self._get_num(stack.pop())
                    a = self._get_num(stack.pop())
                    
                    if op == '+':
                        stack.append(a + b)
                    elif op == '-':
                        stack.append(a - b)
                    elif op == '*':
                        stack.append(a * b)
                    elif op == '/':
                        if b == 0:
                            raise ZeroDivisionError("Деление на ноль")
                        stack.append(a // b)
                        
                elif item.type == 'FUNC':
                    func = item.value
                    if len(stack) < 2:
                        raise SyntaxError(f"Недостаточно операндов для '{func}'")
                    b = self._get_num(stack.pop())
                    a = self._get_num(stack.pop())
                    
                    if func == 'mod()':
                        if b == 0:
                            raise ZeroDivisionError("mod(): деление на ноль")
                        stack.append(a % b)
                    elif func == 'min()':
                        stack.append(min(a, b))
                        
                elif item.type == 'NAME':
                    name = item.value
                    if name not in self.constants:
                        raise NameError(f"Неопределённая константа: '{name}'")
                    stack.append(self.constants[name])
                    
                elif item.type == 'OCTAL':
                    val = int(item.value[2:], 8)
                    stack.append({'literal': item.value, 'value': val})
            else:
                # Уже преобразованное значение
                stack.append(item)
        
        if len(stack) != 1:
            raise SyntaxError(f"Некорректное постфиксное выражение: в стеке {len(stack)} элементов")
        
        result = stack[0]
        return self._get_num(result)
    
    def _get_num(self, val):
        """Извлекает числовое значение"""
        if isinstance(val, dict):
            return val['value']
        if isinstance(val, list):
            raise TypeError("Массив нельзя использовать как число в выражении")
        return val
    
    def postfix_token(self, items):
        return items[0]
    
    def array(self, items):
        return list(items)
    
    def value(self, items):
        return items[0]
    
    def octal_value(self, items):
        token = items[0]
        val = int(token.value[2:], 8)
        return {'literal': token.value, 'value': val}

def parse_config(text):
    """Парсит текст на учебном конфигурационном языке и возвращает XML."""
    parser = Lark(GRAMMAR, parser='lalr')
    tree = parser.parse(text)
    transformer = ConfigTransformer()
    result = transformer.transform(tree)
    return result


def to_pretty_xml(root):
    """Преобразует ElementTree в красивый XML-текст."""
    xml_str = ET.tostring(root, encoding='unicode')
    return minidom.parseString(xml_str).toprettyxml(indent="  ")


def main():
    """CLI: читает stdin, выводит XML в stdout."""
    import argparse
    
    arg_parser = argparse.ArgumentParser(
        description='Транслятор учебного конфигурационного языка в XML'
    )
    arg_parser.add_argument('--compact', action='store_true', 
                           help='Вывод без форматирования')
    arg_parser.add_argument('--test', action='store_true',
                           help='Запустить встроенные тесты')
    args = arg_parser.parse_args()
    
    if args.test:
        run_tests()
        return 0
    
    try:
        text = sys.stdin.read()
        root = parse_config(text)
        
        if args.compact:
            xml_out = ET.tostring(root, encoding='unicode')
        else:
            xml_out = to_pretty_xml(root)
        
        print(xml_out)
        return 0
        
    except LarkError as e:
        print(f"Синтаксическая ошибка: {e}", file=sys.stderr)
        return 2
    except (NameError, TypeError, ZeroDivisionError) as e:
        print(f"Ошибка вычисления: {e}", file=sys.stderr)
        return 2
    except Exception as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 2


def run_tests():
    """Запускает встроенные тесты."""
    print("=" * 80)
    print("ТЕСТИРОВАНИЕ ПАРСЕРА (постфиксная нотация)")
    print("=" * 80)
    
    tests = [
        ("Тест 1: Восьмеричные числа",
         "(define x 0o77);\n?(x 0o1 +)"),
        
        ("Тест 2: Простое сложение",
         "?(0o5 0o3 +)"),
        
        ("Тест 3: Арифметика с константами",
         "(define a 0o12);\n(define b 0o3);\n?(a b +)"),
        
        ("Тест 4: Умножение и вычитание",
         "(define x 0o10);\n?(x 0o2 * 0o3 -)"),
        
        ("Тест 5: Операция mod()",
         "(define val 0o21);\n?(val 0o5 mod())"),
        
        ("Тест 6: Операция min()",
         "(define a 0o15);\n(define b 0o7);\n?(a b min())"),
        
        ("Тест 7: Массивы",
         "(define arr ({ 0o1, 0o2, 0o3 }));"),
        
        ("Тест 8: Вложенные массивы",
         "(define nested ({ 0o1, ({ 0o2, 0o3 }), 0o4 }));"),
        
        ("Тест 9: Сложное выражение",
         "(define base 0o10);\n(define factor 0o3);\n?(base factor * 0o2 +)"),
        
        ("Тест 10: Деление",
         "(define x 0o24);\n(define y 0o4);\n?(x y /)"),
        
        ("Тест 11: Комбинация mod и min",
         "(define a 0o17);\n(define b 0o5);\n?(a b mod() a b min() +)"),
        
        ("Тест 12: Несколько выражений",
         "(define x 0o10);\n?(x 0o1 +)\n?(x 0o2 *)"),
        
        ("Тест 13: Значение на верхнем уровне",
         "0o77\n({ 0o1, 0o2 })"),
    ]
    
    passed = 0
    failed = 0
    
    for name, code in tests:
        print(f"\n{name}")
        print("-" * 40)
        print(f"Вход:\n{code}\n")
        
        try:
            root = parse_config(code)
            xml_out = to_pretty_xml(root)
            print(f"Результат:\n{xml_out}")
            passed += 1
        except Exception as e:
            print(f"ОШИБКА: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("\n" + "=" * 80)
    print(f"ИТОГО: {passed} пройдено, {failed} ошибок")
    print("=" * 80)
    
    # Тесты на ошибки
    print("\n\nТЕСТЫ НА ОБРАБОТКУ ОШИБОК:")
    print("-" * 40)
    
    error_tests = [
        ("Неизвестная константа", "?(unknown 0o1 +)"),
        ("Деление на ноль", "?(0o10 0o0 /)"),
        ("Недостаточно операндов", "?(0o1 +)"),
        ("Неверное восьмеричное число", "(define x 0o99);"),
    ]
    
    for name, code in error_tests:
        print(f"\n{name}: {code}")
        try:
            root = parse_config(code)
            print("  Неожиданно: ошибка не обнаружена!")
        except Exception as e:
            print(f"  Ожидаемая ошибка: {e}")


if __name__ == '__main__':
    sys.exit(main())