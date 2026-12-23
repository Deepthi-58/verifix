from fizz import fizzbuzz


def test_other_inputs():
    words = [fizzbuzz(n) for n in range(1, 16)]
    assert words == ['1', '2', 'Fizz', '4', 'Buzz', 'Fizz', '7', '8', 'Fizz', 'Buzz',
                     '11', 'Fizz', '13', '14', 'FizzBuzz']
    assert fizzbuzz(45) == 'FizzBuzz'
