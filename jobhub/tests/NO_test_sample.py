# https://docs.pytest.org/en/stable/getting-started.html

# content of test_sample.py
def func(x):
    return x + 1

#should always be false
def test_answer():
    assert func(3) == 5