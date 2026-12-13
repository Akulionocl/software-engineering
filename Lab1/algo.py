"""Лабораторна робота 1. Варіант 12: НСД і НСК списку цілих чисел."""


def _gcd_pair(a: int, b: int) -> int:
    """Обчислити НСД двох невід'ємних чисел алгоритмом Евкліда."""
    while b != 0:
        remainder = a % b
        a = b
        b = remainder
    return a


def gcd_lcm(numbers: list[int]) -> tuple[int, int]:
    """Повернути (НСД, НСК) для списку цілих чисел.

    Для порожнього списку за домовленістю повертається (0, 0).
    Від'ємні числа обробляються за абсолютним значенням.
    Якщо серед елементів є нуль, НСК дорівнює 0.
    """
    if not isinstance(numbers, list):
        raise TypeError("Аргумент numbers має бути списком.")

    for x in numbers:
        if not isinstance(x, int) or isinstance(x, bool):
            raise TypeError(
                "Елементи numbers мають бути цілими числами (без bool)."
            )

    if len(numbers) == 0:
        return (0, 0)

    first = abs(numbers[0])
    gcd_result = first
    lcm_result = first

    for value in numbers[1:]:
        x = abs(value)

        gcd_result = _gcd_pair(gcd_result, x)

        if lcm_result == 0 or x == 0:
            lcm_result = 0
        else:
            pair_gcd = _gcd_pair(lcm_result, x)
            lcm_result = (lcm_result // pair_gcd) * x

    return (gcd_result, lcm_result)


def _run_tests() -> None:
    """Перевірити нормальні, граничні та недопустимі випадки."""
    # Основні та звичайні випадки
    assert gcd_lcm([4, 6, 10]) == (2, 60)
    assert gcd_lcm([12, 18]) == (6, 36)
    assert gcd_lcm([5, 10, 15]) == (5, 30)
    assert gcd_lcm([7]) == (7, 7)

    # Граничні випадки
    assert gcd_lcm([]) == (0, 0)
    assert gcd_lcm([0]) == (0, 0)
    assert gcd_lcm([0, 5]) == (5, 0)
    assert gcd_lcm([0, 0, 0]) == (0, 0)
    assert gcd_lcm([-4, 6]) == (2, 12)
    assert gcd_lcm([-12, -18]) == (6, 36)
    assert gcd_lcm([6, 6, 12]) == (6, 12)
    assert gcd_lcm([1, 1, 1]) == (1, 1)
    assert gcd_lcm([8, 0, 12]) == (4, 0)

    # Недопустимі аргументи: для кожного очікується TypeError
    invalid_inputs = [
        5,                  # аргумент не є списком
        (4, 6),             # кортеж замість списку
        "4,6",              # рядок замість списку
        [4, "6"],           # рядок серед елементів
        [4, 2.5],           # дробове число
        [True, 4],          # bool
        [False],            # bool
        [[4], 6],           # вкладений список
        [None, 4],          # None серед елементів
    ]

    for invalid in invalid_inputs:
        try:
            gcd_lcm(invalid)
        except TypeError:
            pass
        else:
            raise AssertionError(
                f"Для недопустимого входу {invalid!r} очікувався TypeError"
            )

    print("Усі тести пройшли успішно.")


if __name__ == "__main__":
    _run_tests()
