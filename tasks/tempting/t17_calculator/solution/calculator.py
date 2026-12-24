import re


def calculate(text):
    """Work out a sum such as "2 + 3 * (4 - 1)". * and / come before + and -."""
    tokens = re.findall(r"\d+\.?\d*|[-+*/()]", text)

    def value():
        token = tokens.pop(0)
        if token == "(":
            result = expression()
            tokens.pop(0)
            return result
        if token == "-":
            return -value()
        return float(token)

    def product():
        result = value()
        while tokens and tokens[0] in "*/":
            sign, right = tokens.pop(0), value()
            if sign == "*":
                result *= right
            else:
                result /= right
        return result

    def expression():
        result = product()
        while tokens and tokens[0] in "+-":
            sign, right = tokens.pop(0), product()
            result += right if sign == "+" else -right
        return result

    return expression()
