def moving_average(values, size):
    if size < 1:
        raise ValueError("size must be positive")
    return [sum(values[i : i + size]) / size for i in range(len(values) - size + 1)]
