import math


def round_down(val, base) -> float:
    """
    Rounds down a given value to the nearest multiple of a specified base.

    :param val:
        The value to be rounded down.
    :param base:
        The base to round down to.
    :return:
        The result of rounding down the value to the nearest multiple of
        the base.
    """

    return math.floor(val / base) * base


def round_up(val, base) -> float:
    """
    Rounds up a given value to the nearest multiple of a specified base.

    :param val:
        The value to be rounded down.
    :param base:
        The base to round down to.
    :return:
        The result of rounding down the value to the nearest multiple of
        the base.
    """

    return math.ceil(val / base) * base
