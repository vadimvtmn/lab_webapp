import numpy as np
import functools

def matrix_validator(func):
    """
    Декоратор для перевірки та конвертації матриці введеної користувачем
    - перевірка що всі значення числові
    - конвертація списку в numpy.ndarray
    - генерація виключень та помилок
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        processed_args = []
        #перевірка аргументів
        for arg in args:
            if not isinstance(arg, list):

                #перевірка скалярного значення
                if not isinstance(arg, (float,int)):
                    raise ValueError('Scalar must be numeric.')
                processed_args.append(arg)
                continue

            try:
                if not arg:
                    processed_args.append(np.array([]))
                    continue

                # занесення значеннь аргумента в плоский список для перевірки типів даних
                if isinstance(arg[0], list): # якщо 2D матриця
                    flat_list = [item for sublist in arg for item in sublist]
                else: # якщо вектор
                    flat_list = arg

                # перевірка даних з плоского списку
                if any(not isinstance(x, (int, float)) for x in flat_list):
                    raise TypeError('Matrix contains non numeric values.')

                # вхідних список конвертується в масив numpy
                arr = np.array(arg, dtype=float)
                processed_args.append(arr)

            # обробка помилок (генерація винятків)
            except TypeError as e:
                raise TypeError(str(e))

            except Exception:
                raise ValueError('Incorrect matrix structure.')

        return func(*processed_args, **kwargs)
    return wrapper


@matrix_validator
def multiply_by_num(matrix: np.ndarray, num: (int,float)):
    """Множення матриці на число"""
    return (matrix*num).tolist()

@matrix_validator
def transpose(matrix: np.ndarray):
    """Транспонування матриці"""
    return (matrix.T).tolist()

@matrix_validator
def add(matrix_1: np.ndarray, matrix_2: np.ndarray):
    """Додавання 2-х матриць"""
    # перевірка розмірності матриць для додавання
    if matrix_1.shape != matrix_2.shape:
        raise ValueError('Matrices have different shapes.')
    return (matrix_1+matrix_2).tolist()

@matrix_validator
def multiply(matrix_1: np.ndarray, matrix_2: np.ndarray):
    """Множення 2-х матриць"""
    # перевірка розмірності матриць для множення
    if matrix_1.shape[1] != matrix_2.shape[0]:
        raise ValueError('Matrix sizes are incompatible for multiplication.')
    return (matrix_1 @ matrix_2).tolist()

@matrix_validator
def determinant(matrix: np.ndarray):
    """Знаходження детермінанту матриці"""
    # перевірка на квадратність
    if matrix.shape[0] != matrix.shape[1]:
        raise ValueError('Determinant defined only for square matrices.')
    return np.linalg.det(matrix)

